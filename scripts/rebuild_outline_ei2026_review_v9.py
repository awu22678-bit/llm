# -*- coding: utf-8 -*-
"""v9 改稿后 EI 2026 二轮审稿报告写入写作大纲。"""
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
    P(doc, "当前正稿：LLM_Trace_EI_Conference_Paper_v9.docx", bold=True)

    doc.add_heading("一、投稿定位", 1)
    P(doc, "类型：EI 会议系统/安全应用论文。")
    P(doc, "主 Claim：Text-to-SPL 管线 + 单路径公平对比 F1 0.92→0.96（FP 8→4）。")

    doc.add_heading("二、v9 相对 v8 已落实（二轮审稿意见）", 1)
    for x in [
        "补 Captain-SinglePath-Rule 基线（F1=0.90，results_captain_singlepath_rule.csv）",
        "表2 三行单路径对比 + C_08 咽喉误剪枝定性案例",
        "删 4 图（Markov、ρ-FP、cost散点、multiseed热力图），保留 6 图",
        "表5 Oracle 拆分「全 API 0.96」与「重放脚本 0.92」，消除数字矛盾",
        "摘要/讨论/结论弱化过度宣称，明确 LLM 增益幅度有限",
    ]:
        P(doc, "☑ " + x)

    doc.add_heading("三、权威数字映射", 1)
    for line in [
        "results_431.csv → LLM-Trace F1=0.96",
        "results_captain_singlepath.csv → Captain-SinglePath F1=0.92",
        "results_captain_singlepath_rule.csv → Captain-SinglePath-Rule F1=0.90",
        "results_oracle_sensitivity.csv → 重放脚本 GT 0.92 / 启发式 0.73",
        "results_three_level_ablation.csv → L1/L2/L3",
        "results_441_stress_rag_prf_summary.csv → RAG 0.6→1.0",
        "results_452_pipeline_p95_ms_measured.csv → P95 10.51s",
    ]:
        P(doc, line)

    doc.add_heading("四、EI 2026 二轮审稿报告（Part 1）", 1)

    doc.add_heading("Summary", 2)
    P(
        doc,
        "v9 在 v8 基础上落实了公平基线加强、图表精简与 Oracle 数字溯源；"
        "核心主张不变：应用层合规日志上的 Text-to-SPL+MLE 单路径审计原型，"
        "单路径 F1 0.92→0.96，全闭包 FP 3168→4。",
    )

    doc.add_heading("Strengths", 2)
    P(doc, "（1）W3 已封堵：Captain-SinglePath-Rule（F1=0.90）反而劣于 hub 惩罚（0.92），说明规则先验不足以替代 LLM，叙事更可信。")
    P(doc, "（2）W4/W5 已修：6 图排版适中；Oracle 表明确区分全 API 与重放脚本，数字一致性达标。")
    P(doc, "（3）C_08 案例将 4pp F1 增益锚定到咽喉语义克隆误剪枝，避免空泛宣称。")

    doc.add_heading("Weaknesses (Critical)", 2)
    P(doc, "（W1，仍存，EI 可接受）主实验仍仅合成 20 战役，无真实脱敏日志；EI 会议通常不因此拒稿，但摘要已正确限定范围。")
    P(doc, "（W2，已缓解）LLM 增益 0.92→0.96 幅度有限，v9 全文表述已与数据对齐，不再过度宣称。")
    P(doc, "（W6，Minor）参考文献仅 4 条，EI 稿建议扩至 15–20 条含 WATSON/Captain/Text-to-SQL/零信任标准。")
    P(doc, "（W7，Minor）英文投稿前需全文翻译；当前中文稿仅适合国内 EI 会议或先作技术报告。")
    P(doc, "无结构性致命缺陷。")

    doc.add_heading("Rating（EI 2026 二轮）", 2)
    P(doc, "7.5/10（Accept）", bold=True)
    P(doc, "依据：v8 的 Weak Accept 瓶颈（基线偏弱、图表过密、Oracle 矛盾）已在 v9 修复；剩余 W1 为 EI 可接受范围。较 v8 上调 0.5 分。")

    doc.add_heading("五、改稿建议（Part 2）", 1)
    P(doc, "问题根源：W1 为数据获取；W6/W7 为投稿形式，非方法缺陷。")
    P(doc, "可救性：W6 扩参考文献 1 天内可完成；W7 翻译独立进行；W1 需合作方日志，非修订期必选项。")
    P(doc, "行动：① 补参考文献至 15+；② 若会议要求英文，基于 v9 结构翻译；③ 投稿前核对会议 EI 检索与页限；④ 保留 v8 作 diff 对照，正式投稿用 v9。")

    doc.add_heading("六、复现命令", 1)
    for c in [
        "python scripts/run_captain_singlepath_baseline.py",
        "python scripts/run_captain_singlepath_rule_baseline.py",
        "python scripts/run_oracle_sensitivity.py",
        "python scripts/build_ei_v9.py",
    ]:
        P(doc, c)

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
