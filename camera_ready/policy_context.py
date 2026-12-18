"""Offline prompt inspection for the historical Text-to-SPL/SQL prototype."""

import argparse
import json

import numpy as np

DPR_DELTA = 0.75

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


class ContextBuilder:
    """Select one policy rule and assemble an offline query prompt."""

    def retrieve_k_rag(self, intent: str, db_type: str) -> str:
        """关键词优先命中 + 字符二元组计数余弦回退。返回匹配到的规则文本。"""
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

        # 阶段 2：字符二元组计数余弦回退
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=tuple(M_SCHEMA), required=True)
    parser.add_argument("--intent", required=True)
    parser.add_argument("--mode", choices=("schema-only", "full"), default="full")
    args = parser.parse_args()
    builder = ContextBuilder()
    baseline = 1 if args.mode == "schema-only" else 2
    system_prompt, user_prompt = builder.build_x_comp(args.intent, args.target, baseline)
    result = {
        "target": args.target,
        "mode": args.mode,
        "retrieved_rule": builder.retrieve_k_rag(args.intent, args.target) if baseline == 2 else None,
        "system_prompt": system_prompt,
        "user_prompt": user_prompt,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
