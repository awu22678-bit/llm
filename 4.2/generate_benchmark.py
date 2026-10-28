#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第二阶段：零样本混合测试集构造 (Zero-Shot Dataset Construction)
基于属性图模板的受控语义生成算法

设计原则（冻结基准测试集）：
  - random.seed(42) 全局锁定，保证完全可复现
  - 生成后落盘 llm_trace_benchmark_v1.csv / llm_trace_stress_v1.csv
  - 此后所有实验只读 CSV，不重新生成
"""

import random
import csv
import sys
from typing import List, Tuple

# ===== 全局随机种子（最重要） =====
random.seed(42)

# ================= 常量池 =================
USERS = ["whzx", "hux11", "admin_01", "temp_dev", "zhaol",
         "wangwei", "lisiyuan", "chenxb", "zhangtt", "liuj",
         "outsorc_a", "outsorc_b", "ops_mgr", "sec_analyst", "dba_user"]

DEPARTMENTS = ["研发部", "外包组", "财务部", "运维部", "安全部",
               "市场部", "人力资源部", "法务部", "产品部", "测试部"]

ACTIONS = ["数据导出", "高危提权", "敏感文件读取", "数据库查询",
           "系统配置修改", "日志清理", "权限变更", "账号创建",
           "网络扫描", "文件上传"]

TICKET_NOS = ["T-992", "T-1012", "T-887", "T-1205", "T-456",
              "T-789", "T-234", "T-567", "T-890", "T-123",
              "T-3310", "T-4421", "T-5502", "T-6613", "T-7724"]

ACCOUNT_STATUSES = ["正常", "过期", "锁定", "禁用", "待审核"]

TIME_WINDOWS_EASY = [
    "昨天", "今天上午", "今天下午", "本周", "最近24小时",
    "昨晚", "今天", "最近一周", "上午", "最近3天"
]
TIME_WINDOWS_MEDIUM = [
    "最近一周", "上周", "本月", "上个月", "最近24小时",
    "过去7天", "最近48小时", "最近72小时", "本季度", "过去30天"
]
TIME_WINDOWS_HARD = [
    "最近24小时", "最近一周", "本月", "上周",
    "过去7天", "最近3天", "最近48小时", "昨天到今天"
]

IP_ADDRESSES = ["192.168.1.100", "10.0.0.15", "172.16.0.25",
                "192.168.2.50", "10.1.1.100", "172.20.0.30"]


# ================= 随机选取工具 =================
_rng = random.Random(42)

def pick(lst): return _rng.choice(lst)
def pick2(lst):
    a, b = _rng.sample(lst, 2)
    return a, b


# ================= SPL 模板生成 =================

def gen_spl_easy() -> Tuple[str, str]:
    user = pick(USERS)
    tw = pick(TIME_WINDOWS_EASY)
    action = pick(ACTIONS)
    templates = [
        f"查询{tw}{user}执行的所有{action}操作",
        f"统计{tw}{user}的{action}次数",
        f"排查{user}在{tw}是否有{action}行为",
        f"拉取{tw}{user}的{action}审计记录",
        f"检查{tw}账号{user}是否执行过{action}",
    ]
    nl = pick(templates)
    gt = f"TIME={tw} AND USER={user} AND ACTION={action}"
    return nl, gt


def gen_spl_medium() -> Tuple[str, str]:
    tw = pick(TIME_WINDOWS_MEDIUM)
    action = pick(ACTIONS)
    templates = [
        f"统计{tw}各用户执行{action}的次数分布",
        f"分析{tw}哪些IP频繁发起{action}",
        f"按用户分组统计{tw}的{action}次数",
        f"找出{tw}执行{action}超过5次的账号",
        f"分析{tw}{action}操作的时间分布规律",
        f"统计{tw}各来源IP的{action}频率",
    ]
    nl = pick(templates)
    gt = f"TIME={tw} AND ACTION={action} | STATS_COUNT_BY_USER_IP"
    return nl, gt


def gen_spl_hard() -> Tuple[str, str]:
    tw = pick(TIME_WINDOWS_HARD)
    a1, a2 = pick2(ACTIONS)
    user = pick(USERS)
    templates = [
        f"关联分析{tw}先执行{a1}再执行{a2}的可疑行为链路",
        f"结合工单表，查出{tw}无特批工单却在堡垒机执行{a1}的人员",
        f"分析{tw}在非工作时间执行{a1}且IP来源异常的用户",
        f"找出{tw}执行{a1}后短时间内又执行{a2}的高危行为序列",
        f"关联堡垒机与4A工单记录，分析{tw}{a1}操作的合规性",
        f"检测{tw}账号{user}的{a1}行为是否与{a2}存在因果关联",
    ]
    nl = pick(templates)
    gt = f"TIME={tw} AND (ACTION={a1} OR ACTION={a2}) | JOIN_WITH_TICKETS | COMPLEX_CORRELATION"
    return nl, gt


# ================= SQL 模板生成 =================

def gen_sql_easy() -> Tuple[str, str]:
    dept = pick(DEPARTMENTS)
    status = pick(ACCOUNT_STATUSES)
    ticket = pick(TICKET_NOS)
    # 明确区分两类意图，保证 GT 一致
    variant = _rng.randint(0, 1)
    if variant == 0:
        # 部门+状态查询
        templates = [
            f"查询{dept}所有{status}状态的账号",
            f"查看{dept}有哪些账号处于{status}状态",
            f"列出{dept}目前{status}的所有账号",
            f"统计{dept}{status}账号的数量",
            f"检查{dept}是否存在{status}状态的账号",
        ]
        nl = pick(templates)
        gt = f"DEPT={dept} AND STATUS={status}"
    else:
        # 工单号直接查询
        templates = [
            f"查找工单号为{ticket}对应的所有账号",
            f"列出所有{ticket}工单关联的账号",
            f"查询工单{ticket}涉及的账号清单",
        ]
        nl = pick(templates)
        gt = f"TICKET_NO={ticket}"
    return nl, gt


def gen_sql_medium() -> Tuple[str, str]:
    status = pick(ACCOUNT_STATUSES)
    dept = pick(DEPARTMENTS)
    templates = [
        f"统计各部门{status}账号的数量分布",
        f"分析所有部门中{status}账号的占比",
        f"按部门分组统计{status}状态的账号数",
        f"查看哪个部门的{status}账号最多",
        f"生成各部门{status}账号的对比报告",
        f"统计每个部门当前处于{status}状态的特权账号数",
    ]
    nl = pick(templates)
    gt = f"STATUS={status} | GROUP_BY_DEPT | COUNT_AGGREGATION"
    return nl, gt


def gen_sql_hard() -> Tuple[str, str]:
    dept = pick(DEPARTMENTS)
    s1, s2 = pick2(ACCOUNT_STATUSES)
    ticket = pick(TICKET_NOS)
    templates = [
        f"查询{dept}中{s1}且关联过{ticket}工单的所有特权账号",
        f"分析{dept}过期账号与{ticket}类工单的关联模式",
        f"查询{dept}中既{s1}又执行过特定操作的所有账号",
        f"找出{dept}中{s1}或{s2}状态且有工单关联的账号",
        f"统计{dept}{s1}账号关联的各类工单数量分布",
    ]
    nl = pick(templates)
    gt = f"DEPT={dept} AND (STATUS={s1} OR STATUS={s2}) | JOIN_WITH_ACTIONS | COMPLEX_FILTERS"
    return nl, gt


# ================= 压力测试模板（全部 hard+ 级） =================

def gen_spl_stress() -> Tuple[str, str]:
    tw = pick(TIME_WINDOWS_HARD)
    a1, a2 = pick2(ACTIONS)
    user = pick(USERS)
    dept = pick(DEPARTMENTS)
    ip = pick(IP_ADDRESSES)
    templates = [
        (f"分析{tw}来自{ip}的{a1}与{a2}是否存在时序因果关联，输出攻击链路",
         f"TIME={tw} AND (ACTION={a1} OR ACTION={a2}) AND IP={ip} | JOIN_WITH_TICKETS | COMPLEX_CORRELATION | TIMELINE_CHAIN"),
        (f"结合4A工单审批记录，找出{tw}无审批单却执行{a1}的外包账号，并关联{a2}事件",
         f"TIME={tw} AND ACTION={a1} | JOIN_WITH_TICKETS | NO_APPROVAL | COMPLEX_CORRELATION"),
        (f"检测{tw}账号{user}的{a1}行为是否符合合规红线，关联{a2}的时间窗口合理性",
         f"TIME={tw} AND USER={user} AND (ACTION={a1} OR ACTION={a2}) | COMPLIANCE_CHECK | COMPLEX_CORRELATION"),
        (f"找出{tw}在工作时间窗口外执行{a1}且来源IP与注册IP不符的可疑会话",
         f"TIME={tw} AND ACTION={a1} | OFF_HOURS_FILTER | IP_ANOMALY | COMPLEX_CORRELATION"),
        (f"对比{tw}同一账号的{a1}行为序列是否出现明显异常跳变，检测语义伪装攻击",
         f"TIME={tw} AND ACTION={a1} | STATS_SEQUENCE | ANOMALY_DETECTION | COMPLEX_CORRELATION"),
    ]
    nl, gt = pick(templates)
    return nl, gt


def gen_sql_stress() -> Tuple[str, str]:
    dept = pick(DEPARTMENTS)
    s1, s2 = pick2(ACCOUNT_STATUSES)
    ticket = pick(TICKET_NOS)
    templates = [
        (f"查询{dept}中{s1}状态且工单号不在合规审批清单内的账号，并统计数量",
         f"DEPT={dept} AND STATUS={s1} | JOIN_WITH_APPROVAL | NOT_IN_WHITELIST | COUNT_AGGREGATION"),
        (f"关联堡垒机会话记录，找出{dept}中{s1}账号在{ticket}工单有效期内的所有操作",
         f"DEPT={dept} AND STATUS={s1} | JOIN_WITH_BASTION | FILTER_TICKET={ticket} | COMPLEX_FILTERS"),
        (f"统计各部门中{s1}账号占比超过30%的部门，输出账号清单及关联工单",
         f"STATUS={s1} | GROUP_BY_DEPT | HAVING_RATIO | JOIN_WITH_TICKETS | COMPLEX_AGGREGATION"),
        (f"找出同时处于{s1}和存在{ticket}工单关联的账号，排除已在{dept}审批的例外情况",
         f"STATUS={s1} AND TICKET_NO={ticket} | EXCLUDE_APPROVED | DEPT_FILTER | COMPLEX_FILTERS"),
        (f"分析所有部门中账号状态从{s2}变更为{s1}的记录，关联对应的工单审批流程",
         f"STATUS_CHANGE FROM {s2} TO {s1} | JOIN_WITH_APPROVAL_FLOW | COMPLEX_CORRELATION"),
    ]
    nl, gt = pick(templates)
    return nl, gt


# ================= 主生成逻辑 =================

def generate_main_benchmark(n_spl: int = 250, n_sql: int = 250) -> List[dict]:
    """生成主基准集。Easy:Medium:Hard = 30:40:30"""
    rows = []

    for db, gen_easy, gen_med, gen_hard, n in [
        ("splunk", gen_spl_easy, gen_spl_medium, gen_spl_hard, n_spl),
        ("sql",    gen_sql_easy, gen_sql_medium, gen_sql_hard, n_sql),
    ]:
        n_easy   = int(n * 0.30)
        n_medium = int(n * 0.40)
        n_hard   = n - n_easy - n_medium

        for _ in range(n_easy):
            nl, gt = gen_easy()
            rows.append({"target_db": db, "nl_intent": nl,
                          "difficulty": "easy", "ground_truth_logic": gt})
        for _ in range(n_medium):
            nl, gt = gen_med()
            rows.append({"target_db": db, "nl_intent": nl,
                          "difficulty": "medium", "ground_truth_logic": gt})
        for _ in range(n_hard):
            nl, gt = gen_hard()
            rows.append({"target_db": db, "nl_intent": nl,
                          "difficulty": "hard", "ground_truth_logic": gt})

    # 固定种子打散
    random.shuffle(rows)
    for i, r in enumerate(rows):
        r["query_id"] = f"{i+1:03d}"
    return rows


def generate_stress_benchmark(n_spl: int = 38, n_sql: int = 37) -> List[dict]:
    """生成压力测试集（全部 hard+ 级别）。"""
    rows = []
    for _ in range(n_spl):
        nl, gt = gen_spl_stress()
        rows.append({"target_db": "splunk", "nl_intent": nl,
                      "difficulty": "hard+", "ground_truth_logic": gt})
    for _ in range(n_sql):
        nl, gt = gen_sql_stress()
        rows.append({"target_db": "sql", "nl_intent": nl,
                      "difficulty": "hard+", "ground_truth_logic": gt})
    random.shuffle(rows)
    for i, r in enumerate(rows):
        r["query_id"] = f"S{i+1:03d}"
    return rows


def write_csv(rows: List[dict], path: str):
    fields = ["query_id", "target_db", "nl_intent", "difficulty", "ground_truth_logic"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"[OK] {path}: {len(rows)} rows")


def verify(rows: List[dict], label: str):
    spl = sum(1 for r in rows if r["target_db"] == "splunk")
    sql = sum(1 for r in rows if r["target_db"] == "sql")
    by_diff = {}
    for r in rows:
        by_diff[r["difficulty"]] = by_diff.get(r["difficulty"], 0) + 1
    print(f"\n{label}: total={len(rows)}  SPL={spl}  SQL={sql}  diff={dict(sorted(by_diff.items()))}")
    # Schema 隔离检查（确保 nl_intent 无英文字段名）
    leak_fields = ["dest_ip", "account_id", "ticket_no", "status",
                   "department", "_time", " user ", " action "]
    leaks = sum(1 for r in rows for f in leak_fields if f in r["nl_intent"].lower())
    print(f"  Schema 隔离泄漏检查: {leaks} 处（应为 0）")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 60)
    print("LLM-Trace 零样本异构基准集生成器  seed=42")
    print("=" * 60)

    main_rows = generate_main_benchmark(n_spl=250, n_sql=250)
    write_csv(main_rows, "llm_trace_benchmark_v1.csv")
    verify(main_rows, "主基准集")

    stress_rows = generate_stress_benchmark(n_spl=38, n_sql=37)
    write_csv(stress_rows, "llm_trace_stress_v1.csv")
    verify(stress_rows, "压力测试集")

    print("\n[DONE] 基准集已冻结，后续实验只读 CSV，不重新生成。")
