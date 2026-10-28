# -*- coding: utf-8 -*-
"""更新写作大纲：v8 改稿 + EI 可投性评估。"""
from __future__ import annotations

import os
from datetime import date

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_写作大纲与修改计划.docx")


def P(doc, text, bold=False):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(10.5)
    run.bold = bold


def rebuild_outline():
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2.5)
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run("LLM-Trace 论文写作大纲与修改总计划")
    tr.bold = True
    tr.font.size = Pt(16)
    P(doc, f"更新日期：{date.today().isoformat()}　|　目标投稿：EI 检索国际会议")
    P(doc, "当前正稿：LLM_Trace_EI_Conference_Paper_v8.docx（基于 v7 + sciL 审稿改稿）", bold=True)

    doc.add_heading("一、投稿定位（必读）", 1)
    P(doc, "1. 定位：应用层合规日志上的安全语义编译系统集成论文，非算法顶会稿。")
    P(doc, "2. 适用域：堡垒机/4A/DB 审计等高层语义日志；不适用 syscall 级 DARPA TC。")
    P(doc, "3. 主 Claim：单路径公平对比下 LLM 将 F1 从 0.92→0.96；全闭包对照下 FP 3168→4。")
    P(doc, "4. 禁止 Claim：超越 WATSON 92.8%、Captain 全检出、大规模真实企业验证。")

    doc.add_heading("二、sciL 2026 审稿弱点与 v8 对应修改", 1)
    items = [
        ("W1 合成数据/外部效度", "引言首段划定应用层 vs syscall 层；DARPA 改为“层次对照”非失败借口；摘要说清适用域。"),
        ("W2 单路径公平性", "新增 Captain-SinglePath 基线（results_captain_singlepath.csv，F1=0.92）；表2 单路径对单路径；表1 全闭包单独成节解释 FP 机制。"),
        ("W3 算法深度不足", "讨论节承认系统集成定位；不宣称 GNN/新模型；强调 Text-to-SPL+审计工作流贡献。"),
        ("Oracle 敏感性", "results_oracle_sensitivity.csv：启发式源 F1=0.73，随机源 F1≈0.57；GT+完整管线 F1=0.96。"),
        ("W5 结构", "图1–6、表1–5 连续编号；删除 Move 标签与 CSV 直贴。"),
    ]
    for title, fix in items:
        P(doc, f"【{title}】{fix}", bold=True)

    doc.add_heading("三、权威数字来源", 1)
    mapping = [
        ("results_431.csv", "LLM-Trace F1=0.96；全闭包基线"),
        ("results_captain_singlepath.csv", "Captain-SinglePath F1=0.92（公平单路径）"),
        ("results_oracle_sensitivity.csv", "链起点敏感性"),
        ("results_three_level_ablation.csv", "三级消融"),
        ("results_441_stress_rag_prf_summary.csv", "RAG 压力集 0.6→1.0"),
        ("results_452_pipeline_p95_ms_measured.csv", "P95 10.51s"),
        ("results_darpa_tc_pilot.csv", "DARPA F1≈0.057"),
    ]
    for p, role in mapping:
        P(doc, f"{p} → {role}")

    doc.add_heading("四、图表清单（v8，6 图 5 表）", 1)
    for x in [
        "图1 架构；图2 ESR；图3 PRF；图4 三级消融；图5 C_08 拓扑；图6 成本权衡",
        "表1 全闭包组；表2 单路径公平对比；表3 RAG 压力；表4 Oracle；表5 DARPA",
    ]:
        P(doc, x)

    doc.add_heading("五、EI 可投性评估", 1)
    P(doc, "结论：修改后可以投 EI 会议。", bold=True)
    P(
        doc,
        "依据：（1）v8 已完成 sciL 审稿中“修订期内可救”项——单路径基线、故事重构、DARPA 层次化、机制解释；"
        "（2）EI 接受系统实现+合成基准+诚实局限的完整工作，不要求 ICML 级算法创新或大规模公开集 SOTA；"
        "（3）10 页左右篇幅、6 图 5 表、可复现 CSV 溯源，符合 EI 工程论文惯例。",
    )
    P(
        doc,
        " residual 风险：仍无真实企业日志验证；若审稿人追问泛化，Rebuttal 强调“应用层语义日志工作流原型+可复现基准”，"
        "不承诺 syscall 域或 NDSS 级检测率。建议投稿前核对目标 EI 会议是否收录安全/信息系统主题。",
    )

    doc.add_heading("六、复现命令", 1)
    for c in [
        "python scripts/run_captain_singlepath_baseline.py",
        "python scripts/run_oracle_sensitivity.py",
        "python scripts/run_three_level_ablation.py",
        "python scripts/build_ei_v8.py",
    ]:
        P(doc, c)

    doc.add_heading("七、sciL 审稿报告存档（Rating 5/10）", 1)
    P(doc, "Summary：LLM-Trace = RAG + Text-to-SPL + MLE 单路径，解决查询异构与咽喉闭包爆炸。")
    P(doc, "Strengths：诚实边界；端到端管线。")
    P(doc, "Weaknesses：合成数据；单路径公平性（v8 已补）；算法深度（v8 改定位）。")
    P(doc, "对 EI 预估：Weak Accept ~6.5–7/10（若写作与格式规范）。")

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    rebuild_outline()
