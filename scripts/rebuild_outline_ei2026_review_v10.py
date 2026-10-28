# -*- coding: utf-8 -*-
"""v10 改稿后 EI 2026 审稿报告写入写作大纲。"""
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


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2.5)
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run("LLM-Trace 论文写作大纲与修改总计划")
    tr.bold = True
    tr.font.size = Pt(16)
    P(doc, f"更新日期：{date.today().isoformat()}　|　目标投稿：EI 检索国际会议（EI 2026）")
    P(doc, "当前正稿：LLM_Trace_EI_Conference_Paper_v11.docx / LLM_Trace_ISPEC2026_Paper_v11_EN.docx", bold=True)

    doc.add_heading("一、投稿定位", 1)
    P(doc, "类型：EI 会议系统/安全应用论文。")
    P(doc, "主 Claim：Text-to-SPL 管线 + 单路径公平对比 F1 0.92→0.96（FP 8→4）。")

    doc.add_heading("二、v11 相对 v10 已落实（ISPEC 二轮改稿）", 1)
    for x in [
        "Practice 叙事：摘要/结论定位为可复现审计原型",
        "表5b：启发式链首公平对比 LLM 0.78 vs Captain-SinglePath 0.74",
        "表7：逐战役 F1（macro 0.96，4 战役 F1=0.8）",
        "Related Work 增引 ISPEC 2024/2025 [28-30]",
        "Discussion 强化共适应 + DARPA 适用边界",
        "英文双盲稿 LLM_Trace_ISPEC2026_Paper_v11_EN.docx",
    ]:
        P(doc, "☑ " + x)

    doc.add_heading("三、权威数字映射", 1)
    for line in [
        "results_431.csv → LLM-Trace F1=0.96（GT chain_start）",
        "results_captain_singlepath.csv → Captain-SinglePath F1=0.92",
        "results_captain_singlepath_rule.csv → Captain-SinglePath-Rule F1=0.90",
        "results_oracle_sensitivity.csv → mock 重放：GT 0.92 / 启发式 0.73",
        "results_oracle_heuristic_api.csv → 启发式 LLM-Trace 全 API F1=0.78",
        "results_captain_singlepath_heuristic.csv → 启发式 Captain-SinglePath F1=0.74",
        "results_three_level_ablation.csv → L1/L2/L3",
        "results_441_stress_rag_prf_summary.csv → RAG 0.6→1.0",
        "results_452_pipeline_p95_ms_measured.csv → P95 10.51s",
    ]:
        P(doc, line)

    doc.add_heading("四、EI 2026 三轮审稿报告（Part 1）", 1)

    doc.add_heading("Summary", 2)
    P(
        doc,
        "v10 在 v9 基础上补全 LLM 披露、Captain 引用、表注与启发式全 API Oracle；"
        "核心主张不变：应用层合规日志上的 Text-to-SPL+MLE 单路径审计原型，"
        "单路径 F1 0.92→0.96，全闭包 FP 3168→4；无 GT 源时 F1≈0.78。",
    )

    doc.add_heading("Strengths", 2)
    P(doc, "（1）单路径公平基线 + 三级消融证据链完整。")
    P(doc, "（2）Oracle 表区分全 API / mock 重放，启发式全 API F1=0.78 填补证据缺口。")
    P(doc, "（3）参考文献 27 条，DARPA 负面对照界定适用域。")

    doc.add_heading("Weaknesses (Critical)", 2)
    P(doc, "（W1，仍存）主实验仅合成 20 战役；EI 可接受。")
    P(doc, "（W2，仍存）LLM 增量 4pp；已降调表述。")
    P(doc, "（W3，部分缓解）启发式全 API F1=0.78，仍低于 GT 0.96。")
    P(doc, "无结构性致命缺陷。")

    doc.add_heading("Rating（EI 2026 三轮）", 2)
    P(doc, "7.5/10（Weak Accept）", bold=True)

    doc.add_heading("五、改稿建议（Part 2）", 1)
    P(doc, "投稿前执行：python scripts/build_ei_v10.py 重建正稿。")

    doc.add_heading("六、目标会议待确认清单", 1)
    for x in [
        "□ 确认会议名称、截稿日期、EI 检索状态（Compendex）",
        "□ 确认全文语言：英文须全文翻译；中文仅适用于接受中文的 EI 会议",
        "□ 确认页限（通常 6–8 页）与模板（IEEE/ACM/自建）",
        "□ 确认是否要求双盲、PDF 格式与图表分辨率",
        "□ 选定会议后更新正稿投稿栏会议名称",
    ]:
        P(doc, x)

    doc.add_heading("七、复现命令", 1)
    for c in [
        "python scripts/run_captain_singlepath_baseline.py",
        "python scripts/run_captain_singlepath_rule_baseline.py",
        "python scripts/run_oracle_sensitivity.py",
        "python scripts/run_oracle_heuristic_api.py",
        "python scripts/run_captain_singlepath_heuristic.py",
        "python scripts/build_ei_v11.py",
        "python scripts/gen_ispec_en.py",
    ]:
        P(doc, c)

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
