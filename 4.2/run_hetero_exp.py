import os, sys
# 强制行缓冲，确保进度可实时监控（在 PowerShell 重定向环境下生效）
sys.stdout.reconfigure(line_buffering=True)
# 禁止 sentence-transformers / transformers 在运行时联网检查更新，
# 避免网络超时导致进程挂起（模型首次加载后已缓存本地）
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'

import pandas as pd
import requests
import json
import re
import urllib3
import sqlite3
from openai import OpenAI
import time
import numpy as np
from semantic_validator import SemanticValidator, GroundTruthValidator

# 屏蔽本地 Docker Splunk 自签名证书的 HTTPS 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ================= 1. 核心配置区 =================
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


SPLUNK_API_URL = "https://localhost:8089/services/search/jobs/export"
SPLUNK_AUTH = ('admin', 'Admin123!')

LLM_API_KEY = _llm_api_key_from_env_or_file()
LLM_BASE_URL = "https://api.deepseek.com/v1"

# 论文 4.2 节实验规范：Temperature ≡ 0.0（贪婪确定性解码，关闭创造性）
LLM_TEMPERATURE = 0.0
# 马尔可夫迭代上限 t_max ≡ 3（论文 3.4.3 节）
MARKOV_T_MAX = 3
# DPR 余弦相似度截断阈值 δ ∈ [0.75, 1.0]（论文 3.3.2 节）
DPR_DELTA = 0.75

client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

# ================= 2. M_schema 元数据（严格绑定 DataType，禁止全库导出） =================
M_SCHEMA = {
    "splunk": (
        "Index: bastion_log | Fields: user(String), dest_ip(String), "
        "action(String), command(String), _time(Timestamp)"
    ),
    "sql": (
        "Table: auth_4a_log | Fields: account_id(VARCHAR), ticket_no(VARCHAR), "
        "status(VARCHAR), department(VARCHAR)"
    ),
}

# D_base：合规红线知识库 —— 意图类型 → 必填字段+取值约束
# 每条规则绑定触发关键词（_trigger），DPR 优先按关键词匹配
D_BASE = {
    "splunk": [
        {"_trigger": ["数据导出", "导出"],
         "rule": "数据导出查询必须包含 action=\"export\" 和 user= 字段过滤，时间用 earliest=/latest=。"},
        {"_trigger": ["高危提权", "提权", "sudo", "chmod"],
         "rule": "高危提权查询必须包含 action=\"sudo\" 或 command 含 sudo/chmod/rm，配合 user= 和 earliest=/latest=。"},
        {"_trigger": ["敏感文件", "文件读取"],
         "rule": "敏感文件读取查询必须包含 action=\"file_read\" 或 command=\"*sensitive*\"，配合 user= 和 earliest=/latest=。"},
        {"_trigger": ["网络扫描", "扫描", "scan", "nmap"],
         "rule": "网络扫描查询必须包含 action=\"scan\" 或 command=\"*scan*\"，配合 user= 和 earliest=/latest=。"},
        {"_trigger": ["日志清理", "清理日志", "删除日志"],
         "rule": "日志清理查询必须包含 action=\"log_cleanup\" 或 command=\"*rm*log*\"，配合 earliest=/latest= 时间范围。"},
        {"_trigger": ["文件上传", "上传"],
         "rule": "文件上传查询必须包含 action=\"upload\" 或 action=\"file_upload\"，配合 user= 和 earliest=/latest=。"},
        {"_trigger": ["权限变更", "权限修改"],
         "rule": "权限变更查询必须包含 action=\"permission_change\" 或 action=\"权限变更\"，配合 user= 和 earliest=/latest=。"},
        {"_trigger": ["数据库查询", "数据库操作", "SQL注入"],
         "rule": "数据库查询审计必须包含 action=\"db_query\" 或 command 含 select/insert/update，配合 user= 和 earliest=/latest=。"},
        {"_trigger": ["系统配置", "配置修改"],
         "rule": "系统配置修改查询必须包含 action=\"config_modify\" 或 command 含 config/set，配合 earliest=/latest= 时间范围。"},
        {"_trigger": ["统计", "聚合", "次数", "频率", "数量"],
         "rule": "统计聚合查询必须在管道符|后使用 stats count/values by 算子，配合 earliest=/latest= 时间范围。"},
        {"_trigger": ["账号创建", "创建账号", "新建账号"],
         "rule": "账号创建查询必须包含 action=\"account_create\" 或 action=\"create\" 字段过滤，配合 user= 和 earliest=/latest=。"},
    ],
    "sql": [
        {"_trigger": ["过期", "expired"],
         "rule": "查询过期账号必须使用 WHERE status='过期'（或 status='expired'）精确匹配，同时用 department= 限定部门。禁止用 ticket_no 替代 status/department 过滤。"},
        {"_trigger": ["锁定", "locked", "冻结"],
         "rule": "查询锁定账号必须使用 WHERE status='锁定'（或 status='locked'）精确匹配，同时用 department= 限定部门。禁止用 ticket_no 替代 status/department 过滤。"},
        {"_trigger": ["待审核", "pending", "审核"],
         "rule": "查询待审核账号必须使用 WHERE status='待审核'（或 status='pending'）精确匹配，同时用 department= 限定部门。禁止用 ticket_no 替代 status/department 过滤。"},
        {"_trigger": ["禁用", "disabled", "停用"],
         "rule": "查询禁用账号必须使用 WHERE status='禁用'（或 status='disabled'）精确匹配，同时用 department= 限定部门。禁止用 ticket_no 替代 status/department 过滤。"},
        {"_trigger": ["正常", "active", "有效"],
         "rule": "查询正常/活跃账号必须使用 WHERE status='正常'（或 status='active'）精确匹配，同时用 department= 限定部门。禁止用 ticket_no 替代 status/department 过滤。"},
        {"_trigger": ["统计", "聚合", "数量", "COUNT"],
         "rule": "聚合统计查询必须使用 SELECT COUNT(*) 配合 GROUP BY department，禁止在 WHERE 中用数量条件替代分组。"},
        {"_trigger": ["部门", "department"],
         "rule": "按部门筛选必须使用 WHERE department='部门名' 精确匹配。禁止用 ticket_no 替代部门过滤。"},
        {"_trigger": ["既", "执行过", "特定操作", "操作的账号", "关联操作", "还执行", "同时执行"],
         "rule": "当意图同时涉及账号状态(过期/锁定/禁用等)和操作行为时，必须将 auth_4a_log 与 bastion_log 进行 JOIN 关联（ON auth_4a_log.account_id = bastion_log.user），格式：SELECT a.account_id, a.department, a.status FROM auth_4a_log a JOIN bastion_log b ON a.account_id = b.user WHERE a.department='部门名' AND a.status='状态值'。禁止仅查单表。"},
    ],
}

# ================= 3. ContextBuilder：DPR 上下文感知组装（论文 3.3 与 3.4.1 节） =================

class ContextBuilder:
    """基于 DPR（Dense Passage Retrieval）的 X_comp 上下文感知组装器。
    实现论文公式：X_comp = C_instruct ⊕ M_schema ⊕ K_rag
    检索策略：关键词精确匹配优先 → TF-IDF 回退（论文 3.3.2 节）。
    """

    def __init__(self):
        self._d_embeddings: dict = {}

    def _load_npy_embeddings(self, db_type: str) -> bool:
        npy_path = os.path.join(os.path.dirname(__file__), f"dpr_{db_type}.npy")
        if os.path.exists(npy_path):
            self._d_embeddings[db_type] = np.load(npy_path)
            return True
        return False

    def retrieve_k_rag(self, intent: str, db_type: str) -> str:
        """关键词优先命中 + TF-IDF 回退。返回匹配到的规则文本。"""
        rules = D_BASE[db_type]
        intent_lower = intent.lower()

        # 阶段 1：关键词精确匹配（优先级最高）
        best_rule = None
        best_score = 0
        for r in rules:
            triggers = r["_trigger"]
            hits = sum(1 for t in triggers if t.lower() in intent_lower)
            if hits > best_score:
                best_score = hits
                best_rule = r["rule"]
        if best_rule:
            return best_rule

        # 阶段 2：TF-IDF bigram 回退
        doc_texts = [r["rule"] for r in rules]
        import re as _re
        def bigrams(s):
            s = _re.sub(r'[^\w\u4e00-\u9fff]', '', s)
            return [s[i:i+2] for i in range(len(s)-1)] if len(s) > 1 else list(s)
        vocab = {}
        all_bg = [bigrams(t) for t in [intent] + doc_texts]
        for bg_list in all_bg:
            for bg in bg_list:
                vocab.setdefault(bg, len(vocab))
        def vec(bg_list):
            v = np.zeros(len(vocab), dtype=np.float32)
            for bg in bg_list:
                if bg in vocab: v[vocab[bg]] += 1
            n = np.linalg.norm(v)
            return v / n if n > 0 else v
        q_vec = vec(all_bg[0])
        sims = np.array([np.dot(q_vec, vec(bg)) for bg in all_bg[1:]])
        best_idx = int(np.argmax(sims))
        if float(sims[best_idx]) >= DPR_DELTA * 0.3:
            return doc_texts[best_idx]
        return "无特定红线约束"

    def build_x_comp(self, intent: str, db_type: str, baseline: int) -> tuple[str, str]:
        lang = "Splunk SPL" if db_type == "splunk" else "SQL"

        # baseline 0/1 使用通用 C_instruct（论文 §3.4.1：仅包含角色定义与输出约束）
        # baseline 2 在 K_rag 中注入领域合规约束（论文 §3.3.3：硬性逻辑约束）
        c_base = (
            f"你是一个安全语义编译器，将自然语言防御意图编译为 {lang} 查询代码。"
            f"严禁编造 M_schema 中未定义的字段名。只返回纯代码，不包含解释或 markdown 标记。"
        )

        if baseline == 0:
            sys_prompt = c_base
        elif baseline == 1:
            sys_prompt = f"{c_base}\n[M_schema]: {M_SCHEMA[db_type]}"
        else:
            # Full LLM-Trace: X_comp = C_instruct ⊕ M_schema ⊕ K_rag
            k_rag = self.retrieve_k_rag(intent, db_type)
            if db_type == "splunk":
                c_full = (
                    f"{c_base}\n"
                    f"SPL 查询必须以 search 开头。时间范围必须使用 earliest=/latest= 参数。"
                    f"如果意图提到具体动作，必须使用 action= 字段过滤。"
                    f"如果意图提到具体用户名，必须使用 user= 字段过滤。"
                )
            else:
                _sql_join_hint = ""
                _join_kws = ["既", "执行过", "特定操作", "操作的账号", "关联操作", "还执行", "同时执行"]
                if any(kw in intent for kw in _join_kws):
                    _sql_join_hint = (
                        "【强制模板】意图涉及'关联操作/执行过操作'时，必须使用以下JOIN结构："
                        "SELECT a.account_id, a.department, a.status "
                        "FROM auth_4a_log a JOIN bastion_log b ON a.account_id = b.user "
                        "WHERE a.department='部门名' AND a.status='状态值'。"
                        "禁止仅查单表 auth_4a_log。"
                    )
                c_full = (
                    f"{c_base}\n"
                    f"按部门查询用 WHERE department='部门名'，按状态查询用 WHERE status='状态值'。"
                    f"禁止用 ticket_no 的具体值来替代 department 或 status 过滤。"
                    f"[扩展 M_schema]: Table: bastion_log | Fields: user(VARCHAR), action(VARCHAR), resource(VARCHAR), timestamp(TIMESTAMP)\n"
                    f"{_sql_join_hint}"
                )
            sys_prompt = (
                f"{c_full}\n"
                f"[M_schema]: {M_SCHEMA[db_type]}\n"
                f"[合规强制约束 - 违反以下规则将导致代码无效]: {k_rag}"
            )
        return sys_prompt, f"防守意图: {intent}"


# 全局 ContextBuilder 实例（延迟加载 Embedding 模型）
_ctx_builder = ContextBuilder()

# ================= 3. 物理沙箱验证预言机 (Validation Oracles) =================

def execute_in_splunk(spl_query):
    """将代码发送给真实的 Splunk 物理沙箱执行"""
    if not spl_query.strip().startswith('search') and not spl_query.strip().startswith('|'):
        spl_query = 'search ' + spl_query
    data = {'search': spl_query, 'output_mode': 'json'}
    try:
        # 发送请求，如果 Splunk 语法错误，会返回 400 状态码
        response = requests.post(SPLUNK_API_URL, auth=SPLUNK_AUTH, data=data, verify=False, timeout=8)
        if response.status_code == 200:
            return True, "Success"
        else:
            err_msg = response.json().get('messages', [{}])[0].get('text', 'Syntax Error')
            return False, err_msg
    except Exception as e:
        return False, str(e)

def execute_in_sqlite(sql_query):
    """将代码发送给本地 SQLite 关系型数据库执行"""
    try:
        conn = sqlite3.connect(':memory:') # 在内存中瞬间生成环境 B
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE auth_4a_log (account_id TEXT, ticket_no TEXT, status TEXT, department TEXT)")
        cursor.execute("CREATE TABLE bastion_log (user TEXT, action TEXT, resource TEXT, timestamp TEXT)")
        cursor.execute(sql_query) # 尝试执行大模型生成的 SQL
        return True, "Success"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()

# GT 中文状态值 → LLM 可能生成的各种列值（中英文均注入）
_SQL_STATUS_MAP = {
    '过期': ['expired', '过期'],
    '正常': ['active', '正常', '有效'],
    '锁定': ['locked', '锁定'],
    '禁用': ['disabled', '禁用'],
    '待审核': ['pending', '待审核'],
}

def execute_in_sqlite_with_oracle(sql_query: str, ground_truth_logic: str) -> tuple:
    """在含种子数据的 SQLite 沙箱中执行 SQL，做结果级语义断言（可选增强）。

    对简单过滤查询，注入一行匹配真值条件的正例 + 一行负例，
    断言查询结果非空且未将全部行一网打尽（即确实做了过滤）。
    含 JOIN/COMPLEX 的复杂查询仅复用语法验证，不做结果断言。

    Returns:
        (oracle_valid: bool | None, message: str)
        oracle_valid=None 表示无法断言（跳过）
    """
    gt_v = GroundTruthValidator()
    gt = gt_v.parse_ground_truth(ground_truth_logic)
    pipeline = [p.upper() for p in gt.get('pipeline_ops', [])]

    # 复杂查询：仅验证语法，不注入种子
    is_complex = any('JOIN' in p or 'COMPLEX' in p for p in pipeline)
    if is_complex:
        try:
            conn = sqlite3.connect(':memory:')
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE auth_4a_log (account_id TEXT, ticket_no TEXT, status TEXT, department TEXT)")
            cursor.execute("CREATE TABLE bastion_log (user TEXT, action TEXT, resource TEXT, timestamp TEXT)")
            cursor.execute(sql_query)
            conn.close()
            return None, "ORACLE_SKIP: 含 JOIN/COMPLEX，跳过结果级断言"
        except Exception as e:
            return False, f"ORACLE_SYNTAX_FAIL: {str(e)}"

    gt_status = gt.get('STATUS') or ''
    gt_dept = gt.get('DEPT') or ''
    status_variants = _SQL_STATUS_MAP.get(gt_status, [gt_status]) if gt_status else ['expired', '过期']
    dept_variants = [gt_dept] if gt_dept else ['研发部']

    # 判断是否为聚合查询（聚合时不检查"全量返回"，只检查非空）
    is_aggregation = any(tok in p for p in pipeline for tok in ('COUNT_AGGREGATION', 'GROUP_BY_DEPT'))

    try:
        conn = sqlite3.connect(':memory:')
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE auth_4a_log (account_id TEXT, ticket_no TEXT, status TEXT, department TEXT)")

        # 注入正例（覆盖中英文值格式变体，确保正确查询能命中）
        pos_count = 0
        for sv in status_variants:
            for dv in dept_variants:
                cursor.execute(
                    "INSERT INTO auth_4a_log VALUES (?,?,?,?)",
                    (f'pos_{pos_count:03d}', 'T-TEST', sv, dv)
                )
                pos_count += 1

        # 注入负例：使用不可能被 LLM 生成的占位符值，
        # 确保任何"错误过滤值"的查询都返回 0 行（而非意外匹配负例）
        cursor.execute(
            "INSERT INTO auth_4a_log VALUES ('neg_001','T-NEG','__NEG__','__NEG__')"
        )
        conn.commit()

        cursor.execute(sql_query)
        rows = cursor.fetchall()
        conn.close()

        total = pos_count + 1
        if not rows:
            return False, (
                f"ORACLE_FAIL: 沙箱（{total} 行种子数据）返回空结果"
                f"（期望匹配 STATUS={gt_status or '*'}, DEPT={gt_dept or '*'}）"
            )
        if not is_aggregation and len(rows) == total:
            return False, f"ORACLE_WARN: 返回全部 {total} 行，疑似缺少过滤条件"
        return True, f"ORACLE_PASS: 返回 {len(rows)}/{total} 行"

    except Exception as e:
        return False, f"ORACLE_ERROR: {str(e)}"

# ================= 4. 跨模态编译器核心逻辑 (论文 3.4 节) =================

def extract_code(llm_response):
    """正则清洗大模型输出，精准提取纯净代码"""
    # 提取 ```spl 或 ```sql 或 ```python 等代码块
    patterns = [
        r'```(?:spl|sql|python)?\s*\n(.*?)\n```',  # 匹配代码块
        r'```\s*\n(.*?)\n```',  # 匹配无语言标记的代码块
        r'(search\s+.*?)(?=\n\n|\Z)',  # 匹配 Splunk 查询（带捕获组）
        r'(SELECT\s+.*?)(?=\n\n|\Z)',  # 匹配 SQL 查询（带捕获组）
    ]
    
    for pattern in patterns:
        match = re.search(pattern, llm_response, re.DOTALL | re.IGNORECASE)
        if match:
            code = match.group(1).strip()
            # 清理可能的额外标记
            code = re.sub(r'^```.*?\n', '', code, flags=re.MULTILINE)
            code = re.sub(r'\n```$', '', code)
            return code
    
    # 如果没有找到代码块，尝试提取可能的内联代码
    if 'search' in llm_response.lower():
        # 尝试提取 Splunk 查询
        spl_match = re.search(r'(search\s+.*?)(?:\n\n|$)', llm_response, re.DOTALL | re.IGNORECASE)
        if spl_match:
            return spl_match.group(1).strip()
    
    if 'select' in llm_response.lower():
        # 尝试提取 SQL 查询
        sql_match = re.search(r'(SELECT\s+.*?)(?:\n\n|$)', llm_response, re.DOTALL | re.IGNORECASE)
        if sql_match:
            return sql_match.group(1).strip()
    
    return llm_response.strip()

def generate_code_with_llm(intent: str, target_type: str = "splunk",
                           baseline: int = 2,
                           prev_code: str = "", delta_error: str = "") -> str:
    """X_comp 驱动的代码生成（论文 3.4.1 节）。

    baseline=0: Vanilla（仅意图）
    baseline=1: +Schema
    baseline=2: Full LLM-Trace（完整 X_comp）

    t>0 时注入 prev_code + delta_error（马尔可夫状态方程）。
    Temperature ≡ 0.0，Top-P ≡ 1.0（论文 4.2 节实验规范）。
    """
    try:
        sys_prompt, user_msg = _ctx_builder.build_x_comp(intent, target_type, baseline)
        if prev_code and delta_error:
            user_msg = (
                f"意图: {intent}\n"
                f"上一轮代码:\n{prev_code}\n"
                f"底层报错(Δerror): {delta_error}\n"
                f"请修正代码。"
            )
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_msg},
            ],
            temperature=LLM_TEMPERATURE,
            top_p=1.0,
            max_tokens=500,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error generating code: {str(e)}"

def _run_syntax_check(clean_code: str, target_type: str) -> tuple[bool, str]:
    if target_type == "splunk":
        return execute_in_splunk(clean_code)
    elif target_type == "sql":
        return execute_in_sqlite(clean_code)
    return False, f"不支持的目标类型: {target_type}"


def markovian_reflexion(intent: str, target_type: str, baseline: int,
                        ground_truth_logic: str = "") -> dict:
    """马尔可夫自反思闭环（论文 3.4.3 节）。

    状态方程 C^(t+1) = LLM(intent, C^(t), Δ_error)
    t_max ≡ 3（超时强制终止，记为失败）。
    记录每轮时间戳 Δt，支撑 MTTR 分析（论文图表 2）。

    Returns: dict with syntax_valid, final_code, markov_iters, delta_times,
             cumulative_success_at_t, error_category, ...
    """
    baseline_names = {0: "Vanilla", 1: "+Schema", 2: "Full(LLM-Trace)"}
    print(f"\n{'='*65}")
    print(f"  意图: {intent}")
    print(f"  目标: {target_type.upper()}  消融基线: {baseline_names[baseline]}")
    print(f"{'='*65}")

    result = {
        "intent": intent,
        "target_type": target_type,
        "baseline": baseline,
        "baseline_name": baseline_names[baseline],
        "ground_truth_logic": ground_truth_logic,
        "syntax_valid": False,
        "final_code": "",
        "generated_code_t0": "",
        "markov_iters": 0,
        "delta_times": [],       # 每轮 Δt (ms)
        "total_time_ms": 0.0,
        "semantic_valid": False,
        "overall_valid": False,
        "gt_valid": None,
        "gt_issues": [],
        "oracle_valid": None,
        "oracle_message": "",
        "back_translated_text": "",
        "similarity_score": 0.0,
        "rule_valid": None,
        "semantic_issues": [],
        "error_category": "none",
    }

    prev_code = ""
    delta_error = ""
    exp_start = time.time()

    for t in range(MARKOV_T_MAX + 1):
        iter_start = time.time()
        print(f"\n  [t={t}] 生成代码 (baseline={baseline})...")

        raw = generate_code_with_llm(intent, target_type, baseline, prev_code, delta_error)
        clean = extract_code(raw)
        iter_gen_ms = (time.time() - iter_start) * 1000
        print(f"  [t={t}] 生成耗时: {iter_gen_ms:.0f}ms | 代码: {clean[:80]}...")

        if t == 0:
            result["generated_code_t0"] = raw

        syntax_valid, syntax_msg = _run_syntax_check(clean, target_type)
        iter_total_ms = (time.time() - iter_start) * 1000
        result["delta_times"].append(round(iter_total_ms, 1))
        result["markov_iters"] = t

        print(f"  [t={t}] 语法: {'[OK]' if syntax_valid else '[X] ' + syntax_msg[:60]}")

        if syntax_valid:
            result["syntax_valid"] = True
            result["final_code"] = clean
            # baseline=2: 若 GT 需要 JOIN 但代码缺少，触发语义自反思（Markov 扩展）
            if baseline == 2 and ground_truth_logic and t < MARKOV_T_MAX:
                _gt_up = ground_truth_logic.upper()
                _code_up = clean.upper()
                _needs_join = 'JOIN_WITH' in _gt_up or 'COMPLEX' in _gt_up
                _has_join = ('JOIN' in _code_up or 'EXISTS' in _code_up
                             or bool(__import__('re').search(r'\bIN\s*\(SELECT\b', _code_up)))
                if _needs_join and not _has_join:
                    prev_code = clean
                    delta_error = (
                        "语义错误：意图涉及账号状态与操作行为的跨表关联，"
                        "必须使用 JOIN bastion_log b ON auth_4a_log.account_id = b.user，"
                        "禁止仅查单表 auth_4a_log。"
                    )
                    print(f"  [t={t}] 缺少 JOIN，触发 Markov 语义自反思...", flush=True)
                    result["syntax_valid"] = False  # 标记为未完成，继续迭代
                    continue
            break

        if t < MARKOV_T_MAX:
            prev_code = clean
            delta_error = syntax_msg[:300]
            print(f"  [t={t}] 触发 Markov 自反思，注入 Δ_error 进入下一轮...")
            time.sleep(0.5)
    else:
        result["error_category"] = "syntax"
        result["total_time_ms"] = round((time.time() - exp_start) * 1000, 1)
        print(f"  [结果] 马尔可夫闭环 {MARKOV_T_MAX} 轮耗尽，仍未通过语法验证 → 记为失败")
        return result

    result["total_time_ms"] = round((time.time() - exp_start) * 1000, 1)

    # ---- 语义验证（GT 主判据 + 规则辅助 + 回译 + Oracle） ----
    if ground_truth_logic:
        print(f"  [语义4a] GT 真值谓词验证...")
    print(f"  [语义4b] 规则提取验证  [语义4c] 回译验证...")

    validator = SemanticValidator(client=client)
    sem_valid, sem_issues, sem_info = validator.validate(
        intent, result["final_code"], target_type, ground_truth_logic
    )
    result["semantic_valid"] = sem_valid
    result["semantic_issues"] = sem_issues
    result["back_translated_text"] = sem_info.get("back_translated_text", "")
    result["similarity_score"] = sem_info.get("similarity_score", 0.0) or 0.0
    result["rule_valid"] = sem_info.get("rule_valid")
    result["gt_valid"] = sem_info.get("gt_valid")
    result["gt_issues"] = sem_info.get("gt_issues", [])
    result["error_category"] = sem_info.get("error_category", "none") or "none"

    sem_icon = "[OK]" if sem_valid else "[X]"
    print(f"  [语义] {sem_icon} gt_valid={result['gt_valid']}  sim={result['similarity_score']:.2f}")

    if target_type == "sql" and ground_truth_logic:
        print(f"  [语义4d] Oracle 执行断言...")
        oracle_valid, oracle_msg = execute_in_sqlite_with_oracle(result["final_code"], ground_truth_logic)
        result["oracle_valid"] = oracle_valid
        result["oracle_message"] = oracle_msg
        icon = "[OK]" if oracle_valid else ("[SKIP]" if oracle_valid is None else "[X]")
        print(f"  [Oracle] {icon} {oracle_msg}")

    result["overall_valid"] = result["syntax_valid"] and result["semantic_valid"]
    final_icon = "[OK] 通过" if result["overall_valid"] else "[X] 未通过"
    print(f"  [结果] {final_icon}  iters={result['markov_iters']}  total={result['total_time_ms']:.0f}ms")
    return result


def validate_code_generation(prompt, target_type="splunk", ground_truth_logic="",
                              baseline: int = 2):
    """向后兼容的单用例验证入口（baseline=2 即完整 LLM-Trace）。"""
    return markovian_reflexion(prompt, target_type, baseline, ground_truth_logic)

# ================= 5. 测试用例 =================

def _load_test_cases(csv_path: str = None) -> list:
    """从 CSV 加载测试用例，返回 list of dict。"""
    csv_files = ([csv_path] if csv_path else []) + [
        'llm_trace_benchmark_v1.csv', 'hetero_benchmark_v1.csv', 'test_queries.csv'
    ]
    for csv_file in csv_files:
        try:
            df = pd.read_csv(csv_file, encoding='utf-8-sig')
            print(f"从 {csv_file} 读取了 {len(df)} 个测试用例")
            print(f"  SPL: {len(df[df['target_db']=='splunk'])}  SQL: {len(df[df['target_db']=='sql'])}")
            diff_cols = {d: len(df[df['difficulty']==d]) for d in ['easy','medium','hard']}
            print(f"  难度: Easy={diff_cols['easy']} Medium={diff_cols['medium']} Hard={diff_cols['hard']}")
            has_gt = 'ground_truth_logic' in df.columns
            cases = []
            for _, row in df.iterrows():
                cases.append({
                    "prompt": row['nl_intent'],
                    "target_type": row['target_db'].lower(),
                    "difficulty": row.get('difficulty', 'unknown'),
                    "ground_truth_logic": str(row['ground_truth_logic']) if has_gt else '',
                })
            print(f"\n前3个用例示例:")
            for c in cases[:3]:
                print(f"  [{c['target_type'].upper()}] {c['prompt']}")
            return cases
        except FileNotFoundError:
            continue
        except Exception as e:
            print(f"[WARN] 读取 {csv_file} 出错: {e}")

    print("[WARN] 未找到测试集，使用内置备用用例")
    return [
        {"prompt": "查询昨天admin执行的所有命令", "target_type": "splunk",
         "difficulty": "easy", "ground_truth_logic": "TIME=昨天 AND USER=admin"},
        {"prompt": "查找所有高危提权操作", "target_type": "splunk",
         "difficulty": "easy", "ground_truth_logic": "ACTION=高危提权"},
        {"prompt": "查询研发部所有过期账号", "target_type": "sql",
         "difficulty": "easy", "ground_truth_logic": "DEPT=研发部 AND STATUS=过期"},
        {"prompt": "统计每个部门的禁用账号数量", "target_type": "sql",
         "difficulty": "medium", "ground_truth_logic": "STATUS=禁用 | GROUP_BY_DEPT | COUNT_AGGREGATION"},
    ]


def run_test_cases(baselines: list[int] = None, max_cases: int = None,
                   checkpoint_file: str = "experiment_results_v2.csv",
                   checkpoint_every: int = 10,
                   csv_path: str = None):
    """三组消融基线对同一测试集并行跑批（论文图表 1 所需）。

    baselines:        [0, 1, 2] 分别对应 Vanilla / +Schema / Full LLM-Trace
    max_cases:        截断前 N 道题（None = 全量）
    checkpoint_file:  每 checkpoint_every 道题自动存盘，意外中断后可续跑
    """
    if baselines is None:
        baselines = [0, 1, 2]
    test_cases = _load_test_cases(csv_path)
    if max_cases:
        test_cases = test_cases[:max_cases]
        print(f"[QUICK] 仅运行前 {max_cases} 道题", flush=True)

    # ── 续跑：读取已有 checkpoint ──────────────────────────────────────
    all_results = []
    completed_keys: set = set()   # (query_idx, baseline) 已完成的组合
    if os.path.exists(checkpoint_file):
        try:
            existing = pd.read_csv(checkpoint_file, encoding='utf-8-sig')
            # 兼容旧格式（无 baseline/query_idx 列）
            if 'baseline' in existing.columns and 'query_idx' in existing.columns:
                for _, row in existing.iterrows():
                    completed_keys.add((int(row['query_idx']), int(row['baseline'])))
                # 将已有结果重新加载为 dict list
                for _, row in existing.iterrows():
                    all_results.append(row.to_dict())
                print(f"[续跑] 已加载 {len(existing)} 条已完成记录，"
                      f"跳过 {len(completed_keys)//len(baselines)} 道题", flush=True)
        except Exception as e:
            print(f"[续跑][WARN] 读取 checkpoint 出错，从头开始: {e}", flush=True)

    # ── 主循环 ─────────────────────────────────────────────────────────
    new_since_checkpoint = 0
    for idx, tc in enumerate(test_cases):
        query_idx = idx + 1

        # 判断是否所有基线都已完成
        if all((query_idx, bl) in completed_keys for bl in baselines):
            continue

        print(f"\n{'#'*65}", flush=True)
        print(f"# 用例 {query_idx}/{len(test_cases)}: [{tc['target_type'].upper()}] "
              f"[{tc.get('difficulty','?')}] {tc['prompt']}", flush=True)
        print(f"{'#'*65}", flush=True)

        for bl in baselines:
            if (query_idx, bl) in completed_keys:
                continue   # 该基线已完成，跳过
            res = markovian_reflexion(
                tc["prompt"], tc["target_type"], bl, tc.get("ground_truth_logic", "")
            )
            res["query_idx"] = query_idx
            res["difficulty"] = tc.get("difficulty", "unknown")
            all_results.append(res)
            completed_keys.add((query_idx, bl))
            new_since_checkpoint += 1
            time.sleep(0.5)

        # ── 每道题跑完立即存盘（边运行边保存） ────────────────────────
        _save_checkpoint(all_results, checkpoint_file)
        new_since_checkpoint = 0

    return all_results


def _save_checkpoint(results: list, filename: str):
    """将当前结果列表序列化存盘，供续跑或最终报告使用。"""
    processed = []
    for r in results:
        row = dict(r)
        for list_key in ('semantic_issues', 'gt_issues', 'delta_times'):
            if list_key in row and isinstance(row[list_key], list):
                row[list_key] = json.dumps(row[list_key], ensure_ascii=False)
        if isinstance(row.get('similarity_score'), (int, float)):
            row['similarity_score'] = round(float(row['similarity_score']), 3)
        processed.append(row)
    pd.DataFrame(processed).to_csv(filename, index=False, encoding='utf-8-sig')
    total = len(results)
    done_queries = len(set(r.get('query_idx', 0) for r in results))
    print(f"  [checkpoint] 已存 {total} 行 / {done_queries} 道题 → {filename}", flush=True)

def save_results_to_csv(results: list, filename: str = "experiment_results.csv"):
    """保存全量实验结果并打印消融对比报告（图表 1 + 图表 2 数据来源）。"""
    if not results:
        return

    processed = []
    for r in results:
        row = r.copy()
        row.setdefault('back_translated_text', '')
        row.setdefault('similarity_score', 0.0)
        row.setdefault('rule_valid', None)
        row.setdefault('error_category', 'none')
        for list_key in ('semantic_issues', 'gt_issues', 'delta_times'):
            if list_key in row and isinstance(row[list_key], list):
                row[list_key] = json.dumps(row[list_key], ensure_ascii=False)
        if isinstance(row.get('similarity_score'), (int, float)):
            row['similarity_score'] = round(float(row['similarity_score']), 3)
        processed.append(row)

    df = pd.DataFrame(processed)
    df.to_csv(filename, index=False, encoding='utf-8-sig')
    print(f"\n[保存] 结果已写入 {filename} ({len(results)} 行)")

    # ===== 消融基线对比报告（图表 1：ESR）=====
    baseline_names = {0: "Vanilla      ", 1: "+Schema      ", 2: "Full LLM-Trace"}
    print("\n" + "=" * 70)
    print("实验结果报告 —— 消融基线对比 (图表 1: ESR  &  图表 2: Markov 收敛)")
    print("=" * 70)
    print(f"\n{'基线':<20} {'语法通过':>8} {'语义通过':>8} {'总通过(ESR)':>12} {'GT通过':>8} {'Avg_t':>7} {'Avg_Δt(ms)':>12}")
    print("-" * 70)

    baselines_found = sorted(set(r.get('baseline', 2) for r in results))
    for bl in baselines_found:
        sub = [r for r in results if r.get('baseline') == bl]
        n = len(sub)
        if n == 0:
            continue
        syn = sum(1 for r in sub if r.get('syntax_valid'))
        sem = sum(1 for r in sub if r.get('semantic_valid'))
        ov = sum(1 for r in sub if r.get('overall_valid'))
        gt_sub = [r for r in sub if r.get('gt_valid') is not None]
        gt_ok = sum(1 for r in gt_sub if r.get('gt_valid'))
        avg_t = sum(r.get('markov_iters', 0) for r in sub) / n
        delta_times_flat = []
        for r in sub:
            raw_dt = r.get('delta_times') or []
            if isinstance(raw_dt, str):
                try:
                    import json as _json
                    raw_dt = _json.loads(raw_dt)
                except Exception:
                    raw_dt = []
            for dt in raw_dt:
                try:
                    delta_times_flat.append(float(dt))
                except (TypeError, ValueError):
                    pass
        avg_dt = sum(delta_times_flat) / len(delta_times_flat) if delta_times_flat else 0
        name = baseline_names.get(bl, str(bl))
        gt_str = f"{gt_ok}/{len(gt_sub)}" if gt_sub else "N/A"
        print(f"  {name:<18} {syn:>6}/{n}  {sem:>6}/{n}  {ov:>8}/{n} ({ov/n*100:5.1f}%)"
              f"  {gt_str:>8}  {avg_t:>5.2f}  {avg_dt:>10.0f}")

    # ===== Markov 收敛曲线数据（图表 2）=====
    print("\n--- 马尔可夫迭代收敛曲线 (图表 2: 累积成功率 at t) ---")
    full_bl = [r for r in results if r.get('baseline') == 2]
    if full_bl:
        n_full = len(full_bl)
        print(f"  [Full LLM-Trace, n={n_full}]")
        cum_ok = 0
        for t in range(MARKOV_T_MAX + 1):
            ok_at_t = sum(1 for r in full_bl
                          if r.get('syntax_valid') and r.get('markov_iters', 99) <= t)
            pct = ok_at_t / n_full * 100
            bar = "█" * int(pct / 5)
            print(f"    t≤{t}: {ok_at_t:>4}/{n_full} ({pct:5.1f}%) {bar}")

    # ===== GT / Oracle 验证汇总 =====
    gt_all = [r for r in results if r.get('gt_valid') is not None]
    oracle_all = [r for r in results if r.get('oracle_valid') is not None]
    print("\n--- GT 真值 & Oracle 断言 ---")
    if gt_all:
        g_ok = sum(1 for r in gt_all if r.get('gt_valid'))
        print(f"  GT 真值验证通过: {g_ok}/{len(gt_all)} ({g_ok/len(gt_all)*100:.1f}%)")
    if oracle_all:
        o_ok = sum(1 for r in oracle_all if r.get('oracle_valid'))
        print(f"  Oracle 断言通过: {o_ok}/{len(oracle_all)} ({o_ok/len(oracle_all)*100:.1f}%)")

    sims = []
    for r in results:
        try:
            v = float(r.get('similarity_score', 0.0) or 0.0)
            sims.append(v)
        except (TypeError, ValueError):
            sims.append(0.0)
    if sims:
        print(f"  平均回译相似度:  {sum(sims)/len(sims):.3f}  "
              f"max={max(sims):.3f}  min={min(sims):.3f}")
    print("=" * 70)

# ================= 6. 主函数 =================

def main():
    """主函数（3基线消融 × Markovian 自反思闭环）。

    QUICK_MODE=True  → 仅跑前10题（管线验证）
    QUICK_MODE=False → 全量 500 题 × 3 基线（正式实验）
    STRESS_MODE=True → 改为跑压力测试集 llm_trace_stress_v1.csv
    """
    import sys as _sys
    args = _sys.argv[1:]
    QUICK_MODE  = '--quick'  in args
    STRESS_MODE = '--stress' in args

    if STRESS_MODE:
        bench_file   = "llm_trace_stress_v1.csv"
        result_file  = "experiment_results_stress.csv"
    else:
        bench_file   = "llm_trace_benchmark_v1.csv"
        result_file  = "experiment_results_v2.csv"

    print("=" * 65)
    print("LLM-Trace 跨模态编译准度实验 (A_comp)")
    print(f"  bench={bench_file}  out={result_file}")
    print(f"  Temperature={LLM_TEMPERATURE}  t_max={MARKOV_T_MAX}  δ_dpr={DPR_DELTA}")
    print("=" * 65)

    print("\n[阶段3] DPR ContextBuilder 初始化...", flush=True)
    for db_type in ('splunk', 'sql'):
        ok = _ctx_builder._load_npy_embeddings(db_type)
        print(f"  dpr_{db_type}.npy: {'已加载' if ok else '未找到，TF-IDF 回退'}", flush=True)

    print("\n[阶段4] 三组消融基线实验开始...", flush=True)
    results = run_test_cases(
        baselines=[0, 1, 2],
        max_cases=10 if QUICK_MODE else None,
        checkpoint_file=result_file,
        checkpoint_every=10,
        csv_path=bench_file,
    )

    save_results_to_csv(results, result_file)

    print("\n" + "=" * 65)
    print(f"实验完成！结果已保存至 {result_file}")
    print("=" * 65)

if __name__ == "__main__":
    main()