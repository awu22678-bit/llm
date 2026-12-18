"""Offline subset of the original 4.4 engine used by the canonical runner."""

import hashlib
import math
import re
from typing import Any, Dict, List, Set, Tuple

import networkx as nx


ICAUSAL_MAX_DT = 3600.0


SEMANTIC_PROB_EPS = 1e-5


BATCH_COARSE_YES = 0.88


BATCH_COARSE_NO  = 0.12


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
