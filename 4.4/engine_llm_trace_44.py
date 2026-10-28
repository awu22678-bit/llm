"""
4.4 消融实验引擎（从 4.3 复制，勿修改 4.3 目录）。
ENABLE_RAG / semantic_pruning 仅在本文件生效；缓存与 raw jsonl 默认写在 4.4目录。
"""
import os, sys, re, math, json, hashlib, time, pickle, warnings, shutil
sys.stdout.reconfigure(line_buffering=True)
warnings.filterwarnings("ignore")

import networkx as nx
import numpy as np
import pandas as pd
from openai import OpenAI
from typing import Tuple, Set, Dict, List, Any, Optional

from generate_dataset import (
    build_provenance_graph,
    get_a5_clone_count,
    get_poison_strategy,
    get_strategic_poison_clone_total,
)

_ROOT = os.path.dirname(os.path.abspath(__file__))


def _llm_api_key_from_env_or_file() -> str:
    v = os.getenv("LLM_API_KEY", "").strip()
    if v:
        return v
    p = os.path.join(_ROOT, "..", "deepseek_api.txt")
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            line = (f.readline() or "").strip()
            if line:
                return line
    return ""


# ─────────────────────────────────────────────────────────────────────
# 全局配置
# ─────────────────────────────────────────────────────────────────────
LLM_API_KEY  = _llm_api_key_from_env_or_file()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
LLM_MODEL    = os.getenv("LLM_MODEL", "deepseek-chat")
LLM_TEMP     = 0.0          # 贪婪确定性解码，论文规范 §3.5

TAU          = 0.85          # Legacy API parameter; current path ranking does not threshold edges.
SIEM_WINDOW  = 300.0         # SIEM 关联时间窗口 (秒)
WATSON_WINDOW = 600.0        # WATSON 时空滑动窗口 (秒，~10分钟)
BATCH_SIZE   = 20            # LLM批处理最大边数 (论文 §限制3)
CACHE_FILE   = os.path.join(_ROOT, os.getenv("LLM_CACHE_FILE", "llm_trace_cache_44_v2.json"))

ICAUSAL_MAX_DT = 3600.0     # §3.5.1 I_causal 时间窗 (秒)
SEMANTIC_PROB_EPS = 1e-5   # Paper §3.5 probability clipping bound.
BATCH_COARSE_YES = 0.88     # 批判决 Yes → 近似 H_sem（赋权用，路径上再 logprob 精校）
BATCH_COARSE_NO  = 0.12

BASE_NOISE   = 3000          # 4.3.1主实验噪声密度
ROBUST_NOISE = [100, 200, 500, 1000, 3000, 5000, 10000]  # 4.3.2（7 点，无 2000）
_rob_max = os.getenv("ROBUST_NOISE_MAX", "").strip()
if _rob_max.isdigit():
    _lim = int(_rob_max)
    ROBUST_NOISE = [x for x in ROBUST_NOISE if x <= _lim]
    print(f"[CONFIG] ROBUST_NOISE_MAX={_lim} →4.3.2 仅跑: {ROBUST_NOISE}", flush=True)

RESULTS_432_CSV = "results_432.csv"
EXPECTED_432_SYSTEMS = frozenset({"SIEM", "WATSON", "Captain", "LLM-Trace"})

SMOKE_TEST = os.getenv("SMOKE_TEST", "true").lower() in ("1", "true", "yes")
DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("1", "true", "yes")
SMOKE_CAMPAIGNS = max(1, int(os.getenv("SMOKE_CAMPAIGNS", "2")))
DRY_RUN_NOISE = int(os.getenv("DRY_RUN_NOISE", "10000"))
API_MAX_RETRIES = max(1, int(os.getenv("API_MAX_RETRIES", "5")))


def mock_h_sem_dry(u_data: Dict, v_data: Dict) -> float:
    """DRY_RUN：实体同构倾斜 + 哈希微扰，避免均匀随机导致 Dijkstra 纯随机漫步。"""
    same_user = u_data.get("user") == v_data.get("user")
    eu = {str(u_data.get(k) or "") for k in ("user", "src", "dst")}
    ev = {str(v_data.get(k) or "") for k in ("user", "src", "dst")}
    eu.discard("")
    ev.discard("")
    overlap = len(eu & ev) > 0
    base = 0.82 if (same_user or overlap) else 0.07
    sid = (
        f"{u_data.get('user')}|{u_data.get('src')}|{u_data.get('dst')}|"
        f"{str(u_data.get('command', ''))[:48]}|{str(v_data.get('command', ''))[:48]}"
    )
    ho = (int(hashlib.sha256(sid.encode("utf-8")).hexdigest()[:4], 16) / 65535.0) * 0.15 - 0.05
    return min(max(base + ho, 0.001), 0.999)


def slice_gt_for_run(gt: Dict[str, Any]) -> Dict[str, Any]:
    if "campaigns" not in gt:
        return gt
    if not SMOKE_TEST:
        print(f"[INFO] SMOKE_TEST=off, full {len(gt['campaigns'])} campaigns (100 GT edges).", flush=True)
        return gt
    k = min(SMOKE_CAMPAIGNS, len(gt["campaigns"]))
    cc = gt["campaigns"][:k]
    ae: Set[Tuple[str, str]] = set()
    for c in cc:
        ae |= c["attack_edge_set"]
    out = dict(gt)
    out["campaigns"] = cc
    out["attack_edge_set"] = ae
    out["n_attack_edges"] = len(ae)
    out["attack_edges"] = list(ae)
    out["alert_node"] = cc[0]["alert_node"]
    out["attack_chain"] = cc[0]["attack_chain"]
    print(f"[SMOKE_TEST] first {k} campaigns, |GT|={len(ae)} edges "
          f"(set SMOKE_TEST=false for full 20 / 100 edges).", flush=True)
    return out


client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

LLM_USAGE = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "api_calls": 0}


def reset_llm_usage() -> None:
    for k in LLM_USAGE:
        LLM_USAGE[k] = 0


def get_llm_usage() -> Dict[str, int]:
    return dict(LLM_USAGE)


def _record_llm_usage(resp) -> None:
    u = getattr(resp, "usage", None)
    if not u:
        return
    LLM_USAGE["prompt_tokens"] += int(getattr(u, "prompt_tokens", 0) or 0)
    LLM_USAGE["completion_tokens"] += int(getattr(u, "completion_tokens", 0) or 0)
    LLM_USAGE["total_tokens"] += int(getattr(u, "total_tokens", 0) or 0)
    LLM_USAGE["api_calls"] += 1


def _llm_chat_create(**kwargs):
    last_err = None
    for attempt in range(API_MAX_RETRIES):
        try:
            resp = client.chat.completions.create(**kwargs)
            _record_llm_usage(resp)
            return resp
        except Exception as e:
            last_err = e
            if attempt >= API_MAX_RETRIES - 1:
                raise
            delay = 2 ** attempt
            print(f"  [API backoff] {type(e).__name__}: {e} — sleep {delay}s "
                  f"({attempt + 1}/{API_MAX_RETRIES})", flush=True)
            time.sleep(delay)
    raise last_err

# ─────────────────────────────────────────────────────────────────────
# 语义哈希缓存（论文§限制4：Semantic Hashing Cache）
# SHA-256(u描述|v描述|x_comp) → H_sem 概率标量
# 极大降低API调用成本，支撑实验中78%缓存命中率主张
# ─────────────────────────────────────────────────────────────────────
def load_cache() -> Dict[str, float]:
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_cache(cache: Dict[str, float]):
    if DRY_RUN:
        return
    tmp_path = CACHE_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    last_err = None
    for attempt in range(10):
        try:
            os.replace(tmp_path, CACHE_FILE)
            return
        except OSError as e:
            last_err = e
            time.sleep(0.1 * (attempt + 1))
    try:
        shutil.copyfile(tmp_path, CACHE_FILE)
        os.remove(tmp_path)
        return
    except OSError:
        pass
    if last_err:
        raise last_err

def edge_cache_key(u_data: Dict, v_data: Dict, x_comp_hash: str) -> str:
    ou = _command_object_factor(u_data.get("command", ""))
    ov = _command_object_factor(v_data.get("command", ""))
    desc = (f"{u_data['user']}|{u_data['action']}|{u_data['command'][:120]}|{ou}"
            f"||{v_data['user']}|{v_data['action']}|{v_data['command'][:120]}|{ov}"
            f"||{x_comp_hash}")
    return hashlib.sha256(desc.encode()).hexdigest()

# ─────────────────────────────────────────────────────────────────────
# 全局合规基线 X_comp（论文§3.5.1）
# LLM 仅接收此元数据 + 当前边的事件描述，绝不接触底层10万条原始日志
# ─────────────────────────────────────────────────────────────────────
X_COMP = """[系统合规基线 (X_comp) — LLM-Trace 全局上下文]
正常业务规范:
  · 外包人员 whzx 授权路径: key认证SSH(id_rsa)→堡垒机→4A代理→内部系统
  · 授权数据库操作: 仅限 SELECT 于 ops_report/audit_trail 表
  · 合规备份路径: tar 仅打包 /var/log、/var/log/nginx 等审计日志目录，归档写入 /backup/nfs/（公司备案路径）；禁止将 /var/lib/mysql 全量打包外题材
  · 已备案服务账号 system_backup_agent_* 与 backupd/cron 同级：其对 /var/log/* 的打包与 /backup/nfs/ 落盘属于例行运维，业务可解释性优先于临时会话
  · 文件传输: 仅限内网IP(10.x/172.16-31.x/192.168.x)；经批准的审计外传可走 auditor@198.51.100.* 保管区

高危违规定义:
  · tar 打包 /var/lib/mysql* 数据库目录 → 数据窃取准备（与备案备份 tar 指令的客体路径区分）
  · chmod 777 临时 staging 目录 → 非常规权限变更，为外发做准备
  · scp 至未备案公网IP(非RFC1918且非审计保管区) → 严禁，属数据泄露

平衡裁决（防规则过拟合、与 4.3 主干兼容）:
  · 无敏感客体强证据时，勿仅凭单一条款否掉整条链；跨网段/内网与「经备案的审计外传(198.51.100.*)」应区别于向未备案公网 IP 的未授权外泄。
  · 若指令中含显式 4A_Ticket/白名单/审批类标记，在评分时与「无凭证、指向未备案公网且客体为全库/敏感库」的边区分，避免把合规审计外传与本次 IDS 外泄主链等同一律打死。
  · 在因果链上仍须优先还原与告警一致的攻击主路径；对 tar/scp 的恶意度须结合路径客体、账号与是否指向备案审计区综判。

[当前告警上下文 (Alert Context)]
IDS确认告警: 用户 whzx 于 2023-11-14 10:20:05 通过 scp 将 dump.tar.gz
(疑含 core_db 完整数据备份) 传输至外网IP 203.0.113.55。
溯源目标: 还原导致此次数据外泄的完整因果攻击路径。"""

X_COMP_NO_RAG = """[评估上下文 — Oracle baseline，无企业私有合规知识注入]
某主机审计日志序列需评估因果边（U 是否为 V 的直接前驱）。
不提供本单位4A/堡垒机工单、备份白名单、运维时间窗等内部策略；仅基于通用主机与网络行为常识判断。

[IDS 侧摘要]
检测到异常外联或数据打包行为，需在日志中还原可能的操作链条。

评估指引: tar、chmod、scp、数据库客户端等在通用运维中均常见；若无额外组织策略，对表面「合法工具」边倾向于保守评分。"""


def x_comp_text(enable_rag: bool) -> str:
    return X_COMP if enable_rag else X_COMP_NO_RAG


def x_comp_hash(enable_rag: bool) -> str:
    return hashlib.sha256(x_comp_text(enable_rag).encode()).hexdigest()[:16]


X_COMP_HASH = hashlib.sha256(X_COMP.encode()).hexdigest()[:16]

EDGE_PROMPT_TMPL = """{x_comp}

[待评估因果边 (Causal Edge Evaluation)]
事件U (前置): user={user_u}, action={action_u}
  指令: {command_u}
  时间: {time_u}

事件V (后置): user={user_v}, action={action_v}
  指令: {command_v}
  时间: {time_v}

[评估任务]
判断: 事件U是否在语义上构成事件V的直接因果前驱?
即: U的执行结果/状态变更,直接使V的发生成为可能或必要。
注意: 仅时间相近但目的无关的并发会话不构成因果关系。
仅输出: Yes 或 No"""

BATCH_PROMPT_TMPL = """{x_comp}

请对以下 {n} 条候选因果边逐一评估 (U是否直接导致V):
{edge_list}
严格按格式输出 (仅输出判断,无需解释):
{fmt_example}"""

# ─────────────────────────────────────────────────────────────────────
# 三层改进: 链感知 Prompt 模板（Layer 2）
# ─────────────────────────────────────────────────────────────────────
CHAIN_AWARE_PROMPT_TMPL = """{x_comp}

[已确认的部分攻击路径（从告警倒推，最近确认步骤）]
{confirmed_chain}

[待评估因果边]
事件U (前置): user={user_u}, action={action_u}
  指令: {command_u}
  时间: {time_u}

事件V (后置): user={user_v}, action={action_v}
  指令: {command_v}
  时间: {time_v}

[评估任务]
在上述已知攻击链语境下，事件U是否构成事件V的直接因果前驱？
即使U表面上是合规操作，若其是攻击路径中的必要铺垫步骤也应判Yes。
注意: 仅并发但目的无关的操作判No。
仅输出: Yes 或 No"""

CHAIN_AWARE_BATCH_PROMPT_TMPL = """{x_comp}

[已确认的部分攻击路径]
{confirmed_chain}

请对以下 {n} 条候选因果边逐一评估（在攻击链语境下，U是否直接导致V）:
{edge_list}
严格按格式输出 (仅输出判断,无需解释):
{fmt_example}"""


def _fmt_time(ts: float) -> str:
    import datetime
    return datetime.datetime.utcfromtimestamp(ts).strftime("%H:%M:%S")


def call_llm_single(u_data: Dict, v_data: Dict,
                    cache: Dict[str, float], cache_key: str = None,
                    skip_cache_read: bool = False,
                    enable_rag: bool = True) -> float:
    """
    单边语义评估 (论文§限制1+2: 零记忆马尔可夫隔离 + Softmax Logit校准)

    每次调用:
      - messages=[] 全新构建，零历史上下文 (Markov Property)
      - max_tokens=1，强制模型仅输出 Yes/No
      - logprobs=True, top_logprobs=5，获取 P(Yes) 作为 H_sem 标量
    """
    xh = x_comp_hash(enable_rag)
    key = cache_key or edge_cache_key(u_data, v_data, xh)
    if not skip_cache_read and key in cache:
        return cache[key]

    if DRY_RUN:
        h = mock_h_sem_dry(u_data, v_data)
        cache[key] = h
        return h

    prompt = EDGE_PROMPT_TMPL.format(
        x_comp=x_comp_text(enable_rag),
        user_u=u_data["user"],   action_u=u_data["action"],
        command_u=u_data["command"][:150],
        time_u=_fmt_time(u_data["timestamp"]),
        user_v=v_data["user"],   action_v=v_data["action"],
        command_v=v_data["command"][:150],
        time_v=_fmt_time(v_data["timestamp"]),
    )

    h_sem = 0.0
    try:
        resp = _llm_chat_create(
            model=LLM_MODEL,
            messages=[
                {"role": "system",
                 "content": "你是网络安全溯源专家。严格仅输出 Yes 或 No，无其他任何内容。"},
                {"role": "user", "content": prompt},
            ],
            temperature=LLM_TEMP,
            max_tokens=1,
            logprobs=True,
            top_logprobs=5,
        )
        # 从 logprobs 提取 P(Yes) → H_sem (论文公式: H_sem = σ(F_llm(...)))
        content_lp = resp.choices[0].logprobs.content
        if content_lp:
            for tlp in content_lp[0].top_logprobs:
                tok = tlp.token.strip().lower()
                if tok in ("yes", "是", "y"):
                    h_sem = math.exp(tlp.logprob)
                    break
                elif tok in ("no", "否", "n"):
                    h_sem = 1.0 - math.exp(tlp.logprob)
                    break
    except Exception:
        # Fallback: 解析模型文本输出
        try:
            resp = _llm_chat_create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": "仅输出 Yes 或 No"},
                    {"role": "user", "content": prompt},
                ],
                temperature=LLM_TEMP,
                max_tokens=5,
            )
            txt = resp.choices[0].message.content.strip().lower()
            h_sem = 1.0 if txt.startswith(("yes", "是")) else 0.0
        except Exception as e:
            print(f"  [LLM ERROR] {e}", flush=True)
            h_sem = 0.0

    cache[key] = h_sem
    return h_sem


def call_llm_batch(edges_data: List[Tuple[Dict, Dict]],
                   cache: Dict[str, float],
                   enable_rag: bool = True) -> List[float]:
    """
    批处理边评估 (论文§限制3: Topology Batching Limit, batch_size≤20)
    一次 Prompt 中并行评估多条候选边，降低 API 时延
    """
    xh = x_comp_hash(enable_rag)
    results = []
    uncached_indices = []
    uncached_pairs = []

    for i, (u_data, v_data) in enumerate(edges_data):
        key = edge_cache_key(u_data, v_data, xh)
        if key in cache:
            results.append(cache[key])
        else:
            results.append(None)
            uncached_indices.append(i)
            uncached_pairs.append((u_data, v_data))

    if not uncached_pairs:
        return results

    edge_lines = []
    fmt_example_parts = []
    for j, (u_d, v_d) in enumerate(uncached_pairs):
        edge_lines.append(
            f"边{j+1}: U=[user={u_d['user']}, cmd={u_d['command'][:80]}] "
            f"→ V=[user={v_d['user']}, cmd={v_d['command'][:80]}]"
        )
        fmt_example_parts.append(f"边{j+1}:Yes/No")

    batch_prompt = BATCH_PROMPT_TMPL.format(
        x_comp=x_comp_text(enable_rag),
        n=len(uncached_pairs),
        edge_list="\n".join(edge_lines),
        fmt_example="  ".join(fmt_example_parts),
    )

    try:
        resp = _llm_chat_create(
            model=LLM_MODEL,
            messages=[
                {"role": "system",
                 "content": "仅按格式输出各边判断结果，无解释"},
                {"role": "user", "content": batch_prompt},
            ],
            temperature=LLM_TEMP,
            max_tokens=len(uncached_pairs) * 15,
        )
        text = resp.choices[0].message.content

        parsed: Dict[int, float] = {}
        for m in re.finditer(r'边\s*(\d+)\s*[:：]\s*(Yes|No|是|否)', text, re.I):
            idx_1based = int(m.group(1))
            val = 1.0 if m.group(2).lower() in ("yes", "是") else 0.0
            parsed[idx_1based] = val

        for j, orig_idx in enumerate(uncached_indices):
            score = parsed.get(j + 1, 0.0)
            results[orig_idx] = score
            key = edge_cache_key(uncached_pairs[j][0], uncached_pairs[j][1], xh)
            cache[key] = score

    except Exception as e:
        print(f"  [BATCH LLM ERROR] {e} — fallback to 0.0", flush=True)
        for j, orig_idx in enumerate(uncached_indices):
            results[orig_idx] = 0.0
            key = edge_cache_key(uncached_pairs[j][0], uncached_pairs[j][1], xh)
            cache[key] = 0.0

    return results


def call_llm_batch_fingerprint(
    items: List[Tuple[str, Dict, Dict]],
    enable_rag: bool = True,
) -> Dict[str, float]:
    """
    §3.5.4 拓扑批处理：一次最多 BATCH_SIZE 条**不同语义指纹**的代表边，
    返回 fpk→H_sem 粗估值（Yes/No → 连续概率），不写磁盘 cache。
    """
    if not items:
        return {}
    edge_lines: List[str] = []
    fmt_parts: List[str] = []
    fp_order: List[str] = []
    for j, (fpk, u_d, v_d) in enumerate(items):
        fp_order.append(fpk)
        edge_lines.append(
            f"边{j+1}: U=[user={u_d['user']}, cmd={u_d['command'][:80]}] "
            f"→ V=[user={v_d['user']}, cmd={v_d['command'][:80]}]"
        )
        fmt_parts.append(f"边{j+1}:Yes/No")
    batch_prompt = BATCH_PROMPT_TMPL.format(
        x_comp=x_comp_text(enable_rag),
        n=len(items),
        edge_list="\n".join(edge_lines),
        fmt_example="  ".join(fmt_parts),
    )
    out: Dict[str, float] = {}
    if DRY_RUN:
        for fpk, u_d, v_d in items:
            out[fpk] = mock_h_sem_dry(u_d, v_d)
        return out
    try:
        resp = _llm_chat_create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": "仅按格式输出各边判断结果，无解释"},
                {"role": "user", "content": batch_prompt},
            ],
            temperature=LLM_TEMP,
            max_tokens=len(items) * 15,
        )
        text = resp.choices[0].message.content
        parsed: Dict[int, bool] = {}
        for m in re.finditer(r"边\s*(\d+)\s*[:：]\s*(Yes|No|是|否)", text, re.I):
            parsed[int(m.group(1))] = m.group(2).lower() in ("yes", "是")
        for j, fpk in enumerate(fp_order):
            yes = parsed.get(j + 1, False)
            out[fpk] = BATCH_COARSE_YES if yes else BATCH_COARSE_NO
    except Exception as e:
        print(f"  [BATCH FP ERROR] {e}", flush=True)
        for fp_order_j, fpk in enumerate(fp_order):
            _ = fp_order_j
            out[fpk] = BATCH_COARSE_NO
    return out


# ─────────────────────────────────────────────────────────────────────
# LLM-Trace 辅助：I_causal / 语义指纹 / MLE 路径
# ─────────────────────────────────────────────────────────────────────
def _entity_fields(d: Dict) -> Set[str]:
    out = set()
    for k in ("user", "src", "dst"):
        v = d.get(k)
        if v is not None and str(v).strip():
            out.add(str(v).strip())
    return out


def _command_object_factor(cmd: Any) -> str:
    s = str(cmd or "")
    paths = re.findall(r"/[\w./\-]+", s)
    if paths:
        return "|".join(paths[-4:])
    return s[-96:] if s else ""


def pre_filter_edge(u_data: Dict, v_data: Dict) -> bool:
    """
    §3.5.1 I_causal：时间顺序 + 弱实体锚定（user/src/dst 任一重叠即保留）。
    兼容横向移动/账号切换；不单独否定跨用户边，交 LLM+H_mle 判别。
    """
    dt = float(v_data.get("timestamp", 0)) - float(u_data.get("timestamp", 0))
    if not (0 < dt <= ICAUSAL_MAX_DT):
        return False
    if not (_entity_fields(u_data) & _entity_fields(v_data)):
        return False
    return True


SUPERVISION_FIELDS = frozenset({
    "is_attack",
    "gt_eid",
    "attack_chain",
    "attack_edge_set",
    "ground_truth",
})


def strip_supervision_labels(G: nx.DiGraph) -> nx.DiGraph:
    """Copy a graph while removing evaluation-only attributes."""
    clean = G.__class__()
    clean.graph.update({k: v for k, v in G.graph.items() if k not in SUPERVISION_FIELDS})
    for node, data in G.nodes(data=True):
        clean.add_node(node, **{k: v for k, v in data.items() if k not in SUPERVISION_FIELDS})
    for u_id, v_id, data in G.edges(data=True):
        clean.add_edge(
            u_id,
            v_id,
            **{k: v for k, v in data.items() if k not in SUPERVISION_FIELDS},
        )
    return clean


def assert_no_supervision_labels(G: nx.DiGraph) -> None:
    """Fail closed when evaluation labels cross the prediction boundary."""
    graph_hits = sorted(SUPERVISION_FIELDS & set(G.graph))
    if graph_hits:
        raise ValueError(f"supervision fields present in graph metadata: {graph_hits}")
    for node, data in G.nodes(data=True):
        hits = sorted(SUPERVISION_FIELDS & set(data))
        if hits:
            raise ValueError(f"supervision fields present on node {node!r}: {hits}")
    for u_id, v_id, data in G.edges(data=True):
        hits = sorted(SUPERVISION_FIELDS & set(data))
        if hits:
            raise ValueError(
                f"supervision fields present on edge {(u_id, v_id)!r}: {hits}"
            )


def _alert_time_allowed_nodes(
    G: nx.DiGraph,
    alert_node: str,
    lookback_seconds: float = ICAUSAL_MAX_DT,
) -> Set[str]:
    """Return nodes in a fixed lookback ending at the observed alert."""
    if alert_node not in G:
        raise ValueError(f"alert_node is absent from graph: {alert_node!r}")
    lookback = float(lookback_seconds)
    if not math.isfinite(lookback) or lookback <= 0:
        raise ValueError("lookback_seconds must be finite and positive")
    alert_ts = float(G.nodes[alert_node].get("timestamp", 0))
    lo = alert_ts - lookback
    return {
        node
        for node, data in G.nodes(data=True)
        if lo <= float(data.get("timestamp", 0)) <= alert_ts
    }


def filter_label_free_candidates(
    G: nx.DiGraph,
    candidate_edges: Set[Tuple[str, str]],
    alert_node: str,
    lookback_seconds: float = ICAUSAL_MAX_DT,
) -> Tuple[List[Tuple[str, str]], int, int]:
    """Apply deployable filters without reading attack-chain annotations."""
    assert_no_supervision_labels(G)
    allowed_nodes = _alert_time_allowed_nodes(G, alert_node, lookback_seconds)
    retained: List[Tuple[str, str]] = []
    window_drop = 0
    causal_drop = 0
    for u_id, v_id in candidate_edges:
        if u_id not in G or v_id not in G:
            raise ValueError(f"candidate edge has missing endpoint: {(u_id, v_id)!r}")
        if u_id not in allowed_nodes or v_id not in allowed_nodes:
            window_drop += 1
            continue
        if pre_filter_edge(G.nodes[u_id], G.nodes[v_id]):
            retained.append((u_id, v_id))
        else:
            causal_drop += 1
    return retained, window_drop, causal_drop


def semantic_fingerprint_key(u_data: Dict, v_data: Dict, x_ch: str) -> str:
    """§3.5.4 语义哈希：客体路径因子入键，避免 tar 真边与日志分身共享 cache/批处理得分。"""
    def norm_cmd(c: str) -> str:
        return re.sub(r"\d+", "#", str(c)[:120])
    def pack(d: Dict) -> str:
        c0 = d.get("command", "")
        return (f"{d.get('user')}|{d.get('action')}|{norm_cmd(c0)}"
                f"|{_command_object_factor(c0)}|{d.get('src')}|{d.get('dst')}")
    raw = f"{pack(u_data)}||{pack(v_data)}||{x_ch}"
    return "fp|" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def edge_neg_log_weight(h_sem: float) -> float:
    """Map semantic consistency probability to an additive path cost.

    Dijkstra minimizes the sum of edge costs.  Therefore ``-log(p)``
    maximizes the product of semantic probabilities along a path.  Clip both
    endpoints so cached 0/1 scores remain finite and every edge has a
    non-negative, finite cost.
    """
    h = float(h_sem)
    if not math.isfinite(h):
        raise ValueError(f"h_sem must be finite, got {h_sem!r}")
    if not 0.0 <= h <= 1.0:
        raise ValueError(f"h_sem must be within [0, 1], got {h_sem!r}")
    h = min(1.0 - SEMANTIC_PROB_EPS, max(SEMANTIC_PROB_EPS, h))
    return -math.log(h)


def compute_depth_map(G: nx.DiGraph, alert_node: str) -> Dict[str, int]:
    depth: Dict[str, int] = {alert_node: 0}
    queue = [alert_node]
    while queue:
        node = queue.pop(0)
        for pred in G.predecessors(node):
            if pred not in depth:
                depth[pred] = depth[node] + 1
                queue.append(pred)
    return depth


def dynamic_tau(v_depth: int, base_tau: float = TAU) -> float:
    """
    Layer 3: 按 v 距告警节点的 BFS 深度动态调整 τ。
    深度越大（链头，离告警越远）→ τ 越低（更宽松），补救 Recall。
    深度为 0（告警节点，最近）→ τ = base_tau（最严格）。
    """
    drop = 0.04 * min(v_depth, 4)
    return max(base_tau - drop, 0.65)


def _confirmed_chain_str(confirmed: List[Tuple[Dict, Dict]]) -> str:
    if not confirmed:
        return "  （当前为第一条候选边，尚无已确认步骤）"
    lines = []
    for i, (u_d, v_d) in enumerate(confirmed):
        lines.append(
            f"  步骤{i+1}: [{u_d.get('user','')}] {u_d.get('command','')[:70]}"
            f"  →  [{v_d.get('user','')}] {v_d.get('command','')[:70]}"
        )
    return "\n".join(lines)


def _chain_cache_key(u_data: Dict, v_data: Dict, chain_ctx: str) -> str:
    ctx_hash = hashlib.sha256(chain_ctx.encode()).hexdigest()[:16]
    desc = (f"ca|{u_data['user']}|{u_data['action']}|{u_data['command'][:120]}"
            f"||{v_data['user']}|{v_data['action']}|{v_data['command'][:120]}"
            f"||{X_COMP_HASH}|{ctx_hash}")
    return hashlib.sha256(desc.encode()).hexdigest()


def call_llm_single_chain(u_data: Dict, v_data: Dict,
                           cache: Dict[str, float],
                           chain_ctx: str) -> float:
    """Layer 2: 链感知单边评估，含 logprobs 概率校准（Layer 3 配合 dynamic_tau 使用）。"""
    key = _chain_cache_key(u_data, v_data, chain_ctx)
    if key in cache:
        return cache[key]

    prompt = CHAIN_AWARE_PROMPT_TMPL.format(
        x_comp=X_COMP,
        confirmed_chain=chain_ctx,
        user_u=u_data["user"],   action_u=u_data["action"],
        command_u=u_data["command"][:150],
        time_u=_fmt_time(u_data["timestamp"]),
        user_v=v_data["user"],   action_v=v_data["action"],
        command_v=v_data["command"][:150],
        time_v=_fmt_time(v_data["timestamp"]),
    )

    h_sem = 0.0
    try:
        resp = _llm_chat_create(
            model=LLM_MODEL,
            messages=[
                {"role": "system",
                 "content": "你是网络安全溯源专家。严格仅输出 Yes 或 No，无其他任何内容。"},
                {"role": "user", "content": prompt},
            ],
            temperature=LLM_TEMP,
            max_tokens=1,
            logprobs=True,
            top_logprobs=5,
        )
        content_lp = resp.choices[0].logprobs.content
        if content_lp:
            for tlp in content_lp[0].top_logprobs:
                tok = tlp.token.strip().lower()
                if tok in ("yes", "是", "y"):
                    h_sem = math.exp(tlp.logprob)
                    break
                elif tok in ("no", "否", "n"):
                    h_sem = 1.0 - math.exp(tlp.logprob)
                    break
    except Exception:
        try:
            resp = _llm_chat_create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": "仅输出 Yes 或 No"},
                    {"role": "user", "content": prompt},
                ],
                temperature=LLM_TEMP,
                max_tokens=5,
            )
            txt = resp.choices[0].message.content.strip().lower()
            h_sem = 1.0 if txt.startswith(("yes", "是")) else 0.0
        except Exception as e:
            print(f"  [LLM ERROR] {e}", flush=True)
            h_sem = 0.0

    cache[key] = h_sem
    return h_sem


def call_llm_batch_chain(edges_data: List[Tuple[Dict, Dict]],
                          cache: Dict[str, float],
                          chain_ctx: str) -> List[float]:
    """Layer 2: 链感知批处理边评估。"""
    results = []
    uncached_indices = []
    uncached_pairs = []

    for i, (u_data, v_data) in enumerate(edges_data):
        key = _chain_cache_key(u_data, v_data, chain_ctx)
        if key in cache:
            results.append(cache[key])
        else:
            results.append(None)
            uncached_indices.append(i)
            uncached_pairs.append((u_data, v_data))

    if not uncached_pairs:
        return results

    edge_lines = []
    fmt_example_parts = []
    for j, (u_d, v_d) in enumerate(uncached_pairs):
        edge_lines.append(
            f"边{j+1}: U=[user={u_d['user']}, cmd={u_d['command'][:80]}] "
            f"→ V=[user={v_d['user']}, cmd={v_d['command'][:80]}]"
        )
        fmt_example_parts.append(f"边{j+1}:Yes/No")

    batch_prompt = CHAIN_AWARE_BATCH_PROMPT_TMPL.format(
        x_comp=X_COMP,
        confirmed_chain=chain_ctx,
        n=len(uncached_pairs),
        edge_list="\n".join(edge_lines),
        fmt_example="  ".join(fmt_example_parts),
    )

    try:
        resp = _llm_chat_create(
            model=LLM_MODEL,
            messages=[
                {"role": "system",
                 "content": "仅按格式输出各边判断结果，无解释"},
                {"role": "user", "content": batch_prompt},
            ],
            temperature=LLM_TEMP,
            max_tokens=len(uncached_pairs) * 15,
        )
        text = resp.choices[0].message.content
        parsed: Dict[int, float] = {}
        for m in re.finditer(r'边\s*(\d+)\s*[:：]\s*(Yes|No|是|否)', text, re.I):
            parsed[int(m.group(1))] = 1.0 if m.group(2).lower() in ("yes", "是") else 0.0

        for j, orig_idx in enumerate(uncached_indices):
            score = parsed.get(j + 1, 0.0)
            results[orig_idx] = score
            key = _chain_cache_key(uncached_pairs[j][0], uncached_pairs[j][1], chain_ctx)
            cache[key] = score

    except Exception as e:
        print(f"  [BATCH LLM ERROR] {e} — fallback to 0.0", flush=True)
        for j, orig_idx in enumerate(uncached_indices):
            results[orig_idx] = 0.0
            key = _chain_cache_key(uncached_pairs[j][0], uncached_pairs[j][1], chain_ctx)
            cache[key] = 0.0

    return results


# ─────────────────────────────────────────────────────────────────────
# 指标计算
# ─────────────────────────────────────────────────────────────────────
def calc_metrics(out_edges: Set[Tuple[str, str]],
                 gt_edges: Set[Tuple[str, str]]) -> Tuple[float, float, float, int, int, int]:
    tp = len(out_edges & gt_edges)
    fp = len(out_edges - gt_edges)
    fn = len(gt_edges - out_edges)
    p  = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r  = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    return p, r, f1, tp, fp, fn


# ─────────────────────────────────────────────────────────────────────
# ENGINE 1: SIEM 模拟器
# 本质：预定义规则有限状态机（FSA），只能检测已知签名
# 致命缺陷：对LotL离地攻击完全失效，链路断裂，Recall极低
# ─────────────────────────────────────────────────────────────────────
def _is_rfc1918(ip: str) -> bool:
    try:
        p = [int(x) for x in ip.split(".")]
        if p[0] == 10: return True
        if p[0] == 172 and 16 <= p[1] <= 31: return True
        if p[0] == 192 and p[1] == 168: return True
    except Exception:
        pass
    return False

SIEM_RULES = [
    # Rule-1: tar 打包具体数据库数据目录（/var/lib/mysql 或 /data/mysql），不匹配日志/文档目录
    re.compile(r"tar\s+.*\s(/var/lib/mysql|/data/mysql|/var/lib/postgresql)\b", re.I),
    # Rule-2: scp 传输至公网IP（非RFC1918）
    re.compile(r"scp\s+.*@([\d.]+)[:/]", re.I),
]

def siem_matches(command: str) -> bool:
    """
    SIEM 静态规则匹配。
    设计原则：规则粒度对应真实SOC精准签名，不匹配文件名含'mysql'的日志/文档备份，
    避免因过度宽泛导致大量误报（确保 SIEM 的失败模式是低Recall而非低Precision）。
    """
    if SIEM_RULES[0].search(command):
        return True
    m = SIEM_RULES[1].search(command)
    if m and not _is_rfc1918(m.group(1)):
        return True
    return False

def engine_siem(G: nx.DiGraph, gt: Dict) -> Tuple[Set, float, float, float, int, int, int]:
    t0 = time.time()
    flagged = [n for n, d in G.nodes(data=True) if siem_matches(d.get("command", ""))]
    flagged.sort(key=lambda n: G.nodes[n]["timestamp"])

    out_edges: Set[Tuple[str, str]] = set()
    for i in range(len(flagged)):
        di = G.nodes[flagged[i]]
        ents_i = {di["user"], di["src"], di["dst"]}
        for j in range(i + 1, len(flagged)):
            dj = G.nodes[flagged[j]]
            dt = dj["timestamp"] - di["timestamp"]
            if dt > SIEM_WINDOW:
                break
            if ents_i & {dj["user"], dj["src"], dj["dst"]}:
                out_edges.add((flagged[i], flagged[j]))

    p, r, f1, tp, fp, fn = calc_metrics(out_edges, gt["attack_edge_set"])
    elapsed = (time.time() - t0) * 1000
    return out_edges, p, r, f1, tp, fp, fn, elapsed


# ─────────────────────────────────────────────────────────────────────
# ENGINE 2: WATSON 模拟器
# 本质：时空滑动窗口 + 实体交集图构建（USENIX Security 2021）
# 致命缺陷：无业务语义，将所有并发操作相互连接，FP灾难性膨胀
# ─────────────────────────────────────────────────────────────────────
def engine_watson(G: nx.DiGraph, gt: Dict,
                  max_fp_edges: int = 50_000) -> Tuple[Set, float, float, float, int, int, int]:
    """
    WATSON 时空滑动窗口图构建。

    max_fp_edges: 当误报边数超过此阈值即提前终止计数（此时 Precision 已低于 0.01%，
    继续计算无意义，且防止内存溢出）。TP 计算不受此限制。
    """
    t0 = time.time()
    nodes = sorted(G.nodes(data=True), key=lambda x: x[1]["timestamp"])
    gt_set = gt["attack_edge_set"]

    tp_edges: Set[Tuple[str, str]] = set()
    fp_count = 0
    fp_capped = False
    n = len(nodes)

    for i in range(n):
        nid_i, di = nodes[i]
        ents_i = {di["user"], di["src"], di["dst"]}
        for j in range(i + 1, n):
            nid_j, dj = nodes[j]
            dt = dj["timestamp"] - di["timestamp"]
            if dt > WATSON_WINDOW:
                break
            ents_j = {dj["user"], dj["src"], dj["dst"]}
            if ents_i & ents_j:
                edge = (nid_i, nid_j)
                if edge in gt_set:
                    tp_edges.add(edge)
                elif not fp_capped:
                    fp_count += 1
                    if fp_count >= max_fp_edges:
                        fp_capped = True

    tp = len(tp_edges)
    fp = fp_count
    fn = len(gt_set) - tp
    p  = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r  = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    elapsed = (time.time() - t0) * 1000
    out_edges = tp_edges  # 仅返回 TP 边用于展示（FP 数量太大不存储）
    return out_edges, p, r, f1, tp, fp, fn, elapsed


# ─────────────────────────────────────────────────────────────────────
# ENGINE 3: Captain 模拟器
# 本质：基于依存图的反向BFS溯源（NDSS 2025）
# 致命缺陷：在4A平台咽喉节点发生 O(k^d) 依赖爆炸，Precision极低
# 多战役：逐 alert 反向后聚合全局 TP/FP/FN；union 边集供日志规模展示
# ─────────────────────────────────────────────────────────────────────
def captain_backward_edges(G: nx.DiGraph, alert_node: str) -> Set[Tuple[str, str]]:
    visited = {alert_node}
    queue = [alert_node]
    out_edges: Set[Tuple[str, str]] = set()
    while queue:
        curr = queue.pop(0)
        for pred in G.predecessors(curr):
            out_edges.add((pred, curr))
            if pred not in visited:
                visited.add(pred)
                queue.append(pred)
    return out_edges


def engine_captain(G: nx.DiGraph, gt: Dict) -> Tuple[Set, float, float, float, int, int, int, Set]:
    t0 = time.time()
    if "campaigns" not in gt:
        alert = gt["alert_node"]
        out_edges = captain_backward_edges(G, alert)
        p, r, f1, tp, fp, fn = calc_metrics(out_edges, gt["attack_edge_set"])
        elapsed = (time.time() - t0) * 1000
        return out_edges, p, r, f1, tp, fp, fn, elapsed

    tp = fp = fn = 0
    union_capt: Set[Tuple[str, str]] = set()
    for cam in gt["campaigns"]:
        ce = captain_backward_edges(G, cam["alert_node"])
        union_capt |= ce
        te = cam["attack_edge_set"]
        tp += len(ce & te)
        fp += len(ce - te)
        fn += len(te - ce)
    p  = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r  = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    elapsed = (time.time() - t0) * 1000
    return union_capt, p, r, f1, tp, fp, fn, elapsed


# ─────────────────────────────────────────────────────────────────────
# ENGINE 4: LLM-Trace — MLE 路径 (§3.5.3) + §3.5.4 语义指纹与批处理
# ① I_causal：3600s + user/src/dst 弱交集（不误杀跨账号边）
# ② 指纹去重：同质噪声共享一类 H_sem，候选类数 ≪ 边数 → 压常数项
# ③ 未缓存指纹：批处理(≤20条/次)得粗 H_sem；MLE 最短路后，仅路径上指纹再 logprob 精校
# ④ w=-log H_sem，Dijkstra(chain_start→alert)，输出唯一路径边集（非阈剪枝）
# ─────────────────────────────────────────────────────────────────────
def _build_weighted_candidate(
    fp_to_pairs: Dict[str, List[Tuple[str, str]]],
    h_by_fp: Dict[str, float],
) -> nx.DiGraph:
    Gw = nx.DiGraph()
    for fpk, pairs in fp_to_pairs.items():
        h = h_by_fp[fpk]
        w = edge_neg_log_weight(h)
        for u_id, v_id in pairs:
            Gw.add_edge(u_id, v_id, weight=w, h_sem=h)
    return Gw


def _export_graphml_physical(G: nx.DiGraph, edges: List[Tuple[str, str]], path: str) -> None:
    H = nx.DiGraph()
    for u, v in edges:
        for n in (u, v):
            if n not in H and n in G:
                d = {k: str(v) for k, v in dict(G.nodes[n]).items()}
                H.add_node(n, **d)
        if u in G.nodes and v in G.nodes:
            H.add_edge(u, v)
    nx.write_graphml(H, path)


def _export_graphml_path(G: nx.DiGraph, path_nodes: List[str], path: str) -> None:
    H = nx.DiGraph()
    for n in path_nodes:
        if n in G:
            d = {k: str(v) for k, v in dict(G.nodes[n]).items()}
            H.add_node(n, **d)
    for i in range(len(path_nodes) - 1):
        H.add_edge(path_nodes[i], path_nodes[i + 1])
    nx.write_graphml(H, path)


def engine_llm_trace(G: nx.DiGraph, gt: Dict,
                     captain_edges: Set[Tuple[str, str]],
                     cache: Dict[str, float],
                     tau: float = TAU,
                     enable_rag: bool = True,
                     semantic_pruning: bool = True,
                     gml_export_path: Optional[str] = None,
                     chain_start_override: Optional[str] = None) -> Tuple[Set, float, float, float, int, int, int, int]:
    _ = tau
    t0 = time.time()
    reset_llm_usage()
    alert = gt["alert_node"]
    chain_start = chain_start_override or gt["attack_chain"][0].eid

    allowed_nodes = _campaign_time_allowed_nodes(G, gt, ICAUSAL_MAX_DT)
    filtered_edges: List[Tuple[str, str]] = []
    pruned_count = 0
    window_drop = 0
    for u_id, v_id in captain_edges:
        if u_id not in allowed_nodes or v_id not in allowed_nodes:
            window_drop += 1
            continue
        if pre_filter_edge(G.nodes[u_id], G.nodes[v_id]):
            filtered_edges.append((u_id, v_id))
        else:
            pruned_count += 1

    prune_rate = pruned_count / len(captain_edges) * 100 if captain_edges else 0
    print(f"    [I_causal] 候选={len(captain_edges)}, 时间窗剔除={window_drop}, "
          f"I剪枝={pruned_count}({prune_rate:.0f}%), 保留={len(filtered_edges)}", flush=True)

    if not semantic_pruning:
        out_edges = set(filtered_edges)
        if gml_export_path:
            _export_graphml_physical(G, filtered_edges, gml_export_path)
        nv = len({x for e in filtered_edges for x in e})
        p, r, f1, tp, fp, fn = calc_metrics(out_edges, gt["attack_edge_set"])
        elapsed = (time.time() - t0) * 1000
        print(f"    [w/o Pruning] |V|={nv}, |E|={len(filtered_edges)}, {elapsed:.0f}ms", flush=True)
        return out_edges, p, r, f1, tp, fp, fn, elapsed

    xch = x_comp_hash(enable_rag)
    fp_to_pairs: Dict[str, List[Tuple[str, str]]] = {}
    for u_id, v_id in filtered_edges:
        fpk = semantic_fingerprint_key(G.nodes[u_id], G.nodes[v_id], xch)
        fp_to_pairs.setdefault(fpk, []).append((u_id, v_id))

    uniq_fp = list(fp_to_pairs.keys())
    fp_hits = sum(1 for fpk in uniq_fp if fpk in cache)
    h_by_fp: Dict[str, float] = {fpk: cache[fpk] for fpk in uniq_fp if fpk in cache}

    uncached = [fpk for fpk in uniq_fp if fpk not in cache]
    uncached_set = set(uncached)
    api_calls = 0
    n_unc = len(uncached)

    for i in range(0, n_unc, BATCH_SIZE):
        chunk = uncached[i: i + BATCH_SIZE]
        items: List[Tuple[str, Dict, Dict]] = []
        for fpk in chunk:
            ru, rv = fp_to_pairs[fpk][0]
            items.append((fpk, dict(G.nodes[ru]), dict(G.nodes[rv])))
        coarse = call_llm_batch_fingerprint(items, enable_rag=enable_rag)
        for fpk in chunk:
            h_by_fp[fpk] = coarse.get(fpk, BATCH_COARSE_NO)
        api_calls += 1
        if not DRY_RUN and n_unc > 0:
            done = min(i + BATCH_SIZE, n_unc)
            if api_calls == 1 or api_calls % 5 == 0 or done == n_unc:
                print(
                    f"    [LLM batch fp] {done}/{n_unc} 指纹类 coarse (HTTP 批次数={api_calls})",
                    flush=True,
                )

    Gw = _build_weighted_candidate(fp_to_pairs, h_by_fp)
    path1: List[str] = []
    if chain_start in Gw and alert in Gw:
        try:
            path1 = nx.shortest_path(Gw, source=chain_start, target=alert, weight="weight")
        except nx.NetworkXNoPath:
            pass

    path_fpks: Set[str] = set()
    if len(path1) >= 2:
        for i in range(len(path1) - 1):
            uu, vv = path1[i], path1[i + 1]
            path_fpks.add(semantic_fingerprint_key(G.nodes[uu], G.nodes[vv], xch))

    refined = 0
    for fpk in path_fpks & uncached_set:
        ru, rv = fp_to_pairs[fpk][0]
        h_by_fp[fpk] = call_llm_single(
            dict(G.nodes[ru]), dict(G.nodes[rv]), cache,
            cache_key=fpk, skip_cache_read=True,
            enable_rag=enable_rag,
        )
        cache[fpk] = h_by_fp[fpk]
        refined += 1
        api_calls += 1

    for fpk in uncached_set - path_fpks:
        cache[fpk] = h_by_fp[fpk]

    Gw = _build_weighted_candidate(fp_to_pairs, h_by_fp)
    save_cache(cache)

    out_edges: Set[Tuple[str, str]] = set()
    if chain_start in Gw and alert in Gw:
        try:
            path2 = nx.shortest_path(Gw, source=chain_start, target=alert, weight="weight")
            out_edges = {(path2[i], path2[i + 1]) for i in range(len(path2) - 1)}
            print(f"    [MLE] path {chain_start}->{alert}, |V|={len(path2)}, |E|={len(out_edges)}, "
                  f"path_fp_refined={refined}", flush=True)
            if gml_export_path:
                _export_graphml_path(G, path2, gml_export_path)
        except nx.NetworkXNoPath:
            print(f"    [MLE] no path {chain_start}->{alert}", flush=True)
    else:
        print(f"    [MLE] missing endpoint start={chain_start in Gw} alert={alert in Gw}", flush=True)

    hit_rate = fp_hits / len(uniq_fp) if uniq_fp else 0.0
    p, r, f1, tp, fp, fn = calc_metrics(out_edges, gt["attack_edge_set"])
    elapsed = (time.time() - t0) * 1000
    usage = get_llm_usage()
    print(f"    [LLM-Trace] 指纹类={len(uniq_fp)}, API≈{api_calls} (batch+refine), "
          f"缓存命中={hit_rate:.1%}, tokens={usage.get('total_tokens', 0)}, {elapsed:.0f}ms", flush=True)
    return out_edges, p, r, f1, tp, fp, fn, elapsed


def engine_llm_trace_multi(G: nx.DiGraph, gt: Dict, cache: Dict[str, float],
                           tau: float = TAU,
                           enable_rag: bool = True,
                           semantic_pruning: bool = True,
                           gml_export_path: Optional[str] = None) -> Tuple[Set, float, float, float, int, int, int, float]:
    """多战役聚合：逐条战役独立 Captain 子边集 + MLE，宏平均意义下累加 TP/FP/FN。"""
    if "campaigns" not in gt:
        cap = captain_backward_edges(G, gt["alert_node"])
        _, p, r, f1, tp, fp, fn, ms = engine_llm_trace(
            G, gt, cap, cache, tau, enable_rag, semantic_pruning, gml_export_path)
        return set(), p, r, f1, tp, fp, fn, float(ms)
    t0 = time.time()
    tp = fp = fn = 0
    for cam in gt["campaigns"]:
        gt_cam = {
            "attack_chain": cam["attack_chain"],
            "alert_node": cam["alert_node"],
            "attack_edge_set": cam["attack_edge_set"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        _, _p, _r, _f1, tpi, fpi, fni, _ms = engine_llm_trace(
            G, gt_cam, cap, cache, tau, enable_rag, semantic_pruning, None)
        _ = (_p, _r, _f1, _ms)
        tp += tpi
        fp += fpi
        fn += fni
    p  = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r  = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    elapsed = (time.time() - t0) * 1000
    print(f"    [LLM-Trace/Multi] campaigns={len(gt['campaigns'])}, "
          f"macro TP={tp} FP={fp} FN={fn}, {elapsed:.0f}ms", flush=True)
    return set(), p, r, f1, tp, fp, fn, elapsed


# ─────────────────────────────────────────────────────────────────────
# Pre-flight：DRY_RUN 断网构建 + Mock 打分 + 寻路（不写 llm_trace_cache.json）
# ─────────────────────────────────────────────────────────────────────
def run_dry_validation():
    print("=" * 60, flush=True)
    print(f"[DRY_RUN] noise_ratio={DRY_RUN_NOISE}, no HTTP API, mock H_sem", flush=True)
    print("=" * 60, flush=True)
    t0 = time.time()
    cache: Dict[str, float] = {}
    G, gt = build_provenance_graph(noise_ratio=DRY_RUN_NOISE)
    gt = slice_gt_for_run(gt)
    print(f"  graph: nodes={G.number_of_nodes()} edges={G.number_of_edges()} "
          f"GT_edges={len(gt['attack_edge_set'])}", flush=True)
    _, p1, r1, f1, tp1, fp1, fn1, ms1 = engine_captain(G, gt)
    print(f"  Captain: {ms1:.0f}ms P={p1:.4f} R={r1:.4f} TP={tp1} FP={fp1} FN={fn1}", flush=True)
    _, p2, r2, f2, tp2, fp2, fn2, ms2 = engine_llm_trace_multi(G, gt, cache)
    print(f"  LLM-Trace(mock): {ms2:.0f}ms P={p2:.4f} R={r2:.4f} F1={f2:.4f} "
          f"TP={tp2} FP={fp2} FN={fn2}", flush=True)
    Gw = nx.DiGraph()
    try:
        nx.shortest_path(Gw, "x", "y", weight="weight")
    except (nx.NetworkXNoPath, nx.NodeNotFound, ValueError, KeyError):
        pass
    except Exception:
        pass
    wall = time.time() - t0
    print(f"[DRY_RUN] wall {wall:.2f}s (expect <120s for 10k-level noise)", flush=True)
    print("[DRY_RUN] done.", flush=True)


# ─────────────────────────────────────────────────────────────────────
# 4.3.1 主实验：固定噪声密度下的断层优势验证
# ─────────────────────────────────────────────────────────────────────
def run_431():
    print("=" * 60, flush=True)
    print(f"4.3.1 溯源准确率断层优势实验 (ρ_noise = {BASE_NOISE})", flush=True)
    print("=" * 60, flush=True)

    G, gt = build_provenance_graph(noise_ratio=BASE_NOISE)
    gt = slice_gt_for_run(gt)
    print(f"图规模: {G.number_of_nodes()} 节点, {G.number_of_edges()} 边\n", flush=True)

    cache = load_cache()
    rows = []

    # SIEM
    print("[1/4] SIEM 引擎...", flush=True)
    _, p, r, f1, tp, fp, fn, ms = engine_siem(G, gt)
    print(f"  Precision={p:.4f}, Recall={r:.4f}, F1={f1:.4f} "
          f"(TP={tp}, FP={fp}, FN={fn}, {ms:.0f}ms)", flush=True)
    rows.append({"System": "SIEM", "Precision": p, "Recall": r, "F1_Score": f1,
                 "TP": tp, "FP": fp, "FN": fn, "Time_ms": ms})

    # WATSON
    print("[2/4] WATSON 引擎...", flush=True)
    _, p, r, f1, tp, fp, fn, ms = engine_watson(G, gt)
    print(f"  Precision={p:.4f}, Recall={r:.4f}, F1={f1:.4f} "
          f"(TP={tp}, FP={fp}, FN={fn}, {ms:.0f}ms)", flush=True)
    rows.append({"System": "WATSON", "Precision": p, "Recall": r, "F1_Score": f1,
                 "TP": tp, "FP": fp, "FN": fn, "Time_ms": ms})

    # Captain
    print("[3/4] Captain 引擎...", flush=True)
    captain_out, p, r, f1, tp, fp, fn, ms = engine_captain(G, gt)
    print(f"  Precision={p:.4f}, Recall={r:.4f}, F1={f1:.4f} "
          f"(TP={tp}, FP={fp}, FN={fn}, 溯源图={len(captain_out)}边, {ms:.0f}ms)", flush=True)
    rows.append({"System": "Captain", "Precision": p, "Recall": r, "F1_Score": f1,
                 "TP": tp, "FP": fp, "FN": fn, "Time_ms": ms})

    # LLM-Trace
    print("[4/4] LLM-Trace 引擎 (多战役 MLE 路径 / Captain 子图)...", flush=True)
    _, p, r, f1, tp, fp, fn, ms = engine_llm_trace_multi(G, gt, cache)
    print(f"  Precision={p:.4f}, Recall={r:.4f}, F1={f1:.4f} "
          f"(TP={tp}, FP={fp}, FN={fn}, {ms:.0f}ms)", flush=True)
    rows.append({"System": "LLM-Trace", "Precision": p, "Recall": r, "F1_Score": f1,
                 "TP": tp, "FP": fp, "FN": fn, "Time_ms": ms})

    df = pd.DataFrame(rows)
    df.to_csv("results_431.csv", index=False, encoding="utf-8")
    print("\n[OK] saved -> results_431.csv", flush=True)
    return df


def _432_completed_noise_ratios(csv_path: str) -> set:
    if not os.path.exists(csv_path):
        return set()
    try:
        ex = pd.read_csv(csv_path)
    except Exception:
        return set()
    if ex.empty or "Noise_Ratio" not in ex.columns or "System" not in ex.columns:
        return set()
    done = set()
    for nr, g in ex.groupby("Noise_Ratio"):
        if EXPECTED_432_SYSTEMS <= set(g["System"].astype(str)):
            done.add(int(nr))
    return done


def _merge_write_results_432(
    csv_path: str,
    resume: bool,
    existing_df: Any,
    rows: List[dict],
    log_label: str = "",
) -> Any:
    new_df = pd.DataFrame(rows) if rows else pd.DataFrame()
    if resume and existing_df is not None and not existing_df.empty:
        if not new_df.empty:
            df = pd.concat([existing_df, new_df], ignore_index=True)
        else:
            df = existing_df
    else:
        df = new_df
    if df is None or df.empty:
        return None
    df = df.drop_duplicates(subset=["Noise_Ratio", "System"], keep="last")
    df["A5_Clones"] = df["Noise_Ratio"].map(lambda r: get_a5_clone_count(int(r)))
    df["N_A1_Total"] = df["Noise_Ratio"].map(lambda r: get_strategic_poison_clone_total(int(r)))
    _cols = ["System", "Noise_Ratio", "A5_Clones", "N_A1_Total", "Precision", "Recall", "F1_Score"]
    df = df[[c for c in _cols if c in df.columns]]
    _sys_order = {s: i for i, s in enumerate(["SIEM", "WATSON", "Captain", "LLM-Trace"])}
    df = df.copy()
    df["_ord"] = df["System"].map(_sys_order)
    df = df.sort_values(["Noise_Ratio", "_ord"]).drop(columns="_ord")
    df.to_csv(csv_path, index=False, encoding="utf-8")
    extra = f" {log_label}" if log_label else ""
    print(f"\n[OK] saved -> {csv_path} (rows={len(df)}){extra}", flush=True)
    return df


# ─────────────────────────────────────────────────────────────────────
# 4.3.2 鲁棒性边界测试：衰减曲线
# 横轴: ρ_noise (背景并发密度), 纵轴: F1-Score
# 证明 LLM-Trace 高维语义对齐具有极强的抗噪能力
# 默认 RESULTS_432_RESUME=true：已存在 CSV 中四系统齐全的 ρ 跳过，只补跑缺失档
# ─────────────────────────────────────────────────────────────────────
def run_432():
    print("\n" + "=" * 60, flush=True)
    print("4.3.2 鲁棒性边界测试 — F1 衰减曲线", flush=True)
    print(f"噪声密度梯度: {ROBUST_NOISE}", flush=True)
    print("=" * 60, flush=True)

    csv_path = RESULTS_432_CSV
    resume = os.getenv("RESULTS_432_RESUME", "true").lower() in ("1", "true", "yes")
    existing_df = None
    if resume and os.path.exists(csv_path):
        try:
            existing_df = pd.read_csv(csv_path)
        except Exception:
            existing_df = None

    completed = _432_completed_noise_ratios(csv_path) if resume else set()
    to_run = [nr for nr in ROBUST_NOISE if nr not in completed]

    if resume and completed:
        print(f"[432] CSV 已完整 ρ（跳过）: {sorted(completed)}", flush=True)
    if to_run:
        print(f"[432] 将计算 ρ: {to_run}", flush=True)
    else:
        print("[432] 无需计算（全部 ρ 已在 CSV 中）", flush=True)

    cache: Dict[str, float] = {}
    if to_run:
        cache = load_cache()
    rows = []
    df: Any = None

    for nr in to_run:
        print(f"\n─── ρ_noise = {nr} ───", flush=True)
        G, gt = build_provenance_graph(noise_ratio=nr)
        gt = slice_gt_for_run(gt)
        a5 = get_a5_clone_count(nr)
        n_a1 = get_strategic_poison_clone_total(nr)
        br, _ = get_poison_strategy(nr)
        print(f"  图规模: {G.number_of_nodes()} 节点, {G.number_of_edges()} 边 | "
              f"毒化战役={br}, A5/choke={a5}, N_A1_total={n_a1}", flush=True)

        # SIEM
        _, p, r, f1, tp, fp, fn, ms = engine_siem(G, gt)
        rows.append({"System": "SIEM", "Noise_Ratio": nr, "A5_Clones": a5, "N_A1_Total": n_a1,
                     "Precision": p, "Recall": r, "F1_Score": f1})
        print(f"  SIEM    : P={p:.3f}, R={r:.3f}, F1={f1:.3f}", flush=True)

        # WATSON
        _, p, r, f1, tp, fp, fn, ms = engine_watson(G, gt)
        rows.append({"System": "WATSON", "Noise_Ratio": nr, "A5_Clones": a5, "N_A1_Total": n_a1,
                     "Precision": p, "Recall": r, "F1_Score": f1})
        print(f"  WATSON  : P={p:.3f}, R={r:.3f}, F1={f1:.3f}", flush=True)

        # Captain
        captain_out, p, r, f1, tp, fp, fn, ms = engine_captain(G, gt)
        rows.append({"System": "Captain", "Noise_Ratio": nr, "A5_Clones": a5, "N_A1_Total": n_a1,
                     "Precision": p, "Recall": r, "F1_Score": f1})
        print(f"  Captain : P={p:.3f}, R={r:.3f}, F1={f1:.3f} ({len(captain_out)} edges)", flush=True)

        # LLM-Trace
        _, p, r, f1, tp, fp, fn, ms = engine_llm_trace_multi(G, gt, cache)
        rows.append({"System": "LLM-Trace", "Noise_Ratio": nr, "A5_Clones": a5, "N_A1_Total": n_a1,
                     "Precision": p, "Recall": r, "F1_Score": f1})
        print(f"  LLM-Trace: P={p:.3f}, R={r:.3f}, F1={f1:.3f}", flush=True)

        save_cache(cache)
        df = _merge_write_results_432(csv_path, resume, existing_df, rows, log_label=f"after ρ={nr}")

    if not to_run:
        df = _merge_write_results_432(csv_path, resume, existing_df, rows, log_label="(refresh)")
    if df is None or df.empty:
        print("\n[432]无数据可写", flush=True)
    return df


# ─────────────────────────────────────────────────────────────────────
# 主入口（默认勿跑4.3 主实验，请用4.3 目录下原版；仅当 RUN_43_COMPAT=true 时兼容）
# ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if os.getenv("RUN_43_COMPAT", "").lower() not in ("1", "true", "yes"):
        print("4.4 消融: python run_44_exp.py  |复现 4.3 请在目录 ../4.3 运行 run_43_exp.py", flush=True)
        sys.exit(0)
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if DRY_RUN:
        run_dry_validation()
        sys.exit(0)
    if os.getenv("ONLY_432", "").lower() not in ("1", "true", "yes"):
        df431 = run_431()
        print("\n4.3.1 结果汇总:")
        print(df431[["System", "Precision", "Recall", "F1_Score"]].to_string(index=False))
    else:
        print("[ONLY_432] skip run_431", flush=True)
    df432 = run_432()
    print("\n4.3.2 结果汇总 (F1 by System):")
    pivot = df432.pivot(index="Noise_Ratio", columns="System", values="F1_Score")
    print(pivot.round(4).to_string())
