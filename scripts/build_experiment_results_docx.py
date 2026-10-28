# -*- coding: utf-8 -*-
"""Build experiment results Word docs with figures + CSV tables + narrative."""
from __future__ import annotations

import csv
import os
import shutil
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_SUMMARY = os.path.join(ROOT, "references", "论文_实验结果汇总.docx")
OUT_THESIS = os.path.join(ROOT, "references", "论文_含实验结果.docx")
SRC_THESIS = os.path.join(ROOT, "references", "论文.docx")


def _p(doc, text, bold=False, size=11):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    return r


def _csv_table(doc, path, title=None, max_rows=25):
    if title:
        _p(doc, title, bold=True, size=12)
    if not os.path.isfile(path):
        _p(doc, f"[缺失] {path}")
        return
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return
    hdr, body = rows[0], rows[1 : max_rows + 1]
    tbl = doc.add_table(rows=1 + len(body), cols=len(hdr))
    tbl.style = "Table Grid"
    for j, h in enumerate(hdr):
        tbl.rows[0].cells[j].text = str(h)
    for i, row in enumerate(body, 1):
        for j, cell in enumerate(row):
            if j < len(tbl.rows[i].cells):
                tbl.rows[i].cells[j].text = str(cell)
    doc.add_paragraph()


def _fig(doc, path, caption, width=5.6):
    if not os.path.isfile(path):
        _p(doc, f"[图缺失] {path}")
        return
    doc.add_picture(path, width=Inches(width))
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if cap.runs:
        cap.runs[0].font.size = Pt(10)
    doc.add_paragraph()


def _pipe_csv():
    m = os.path.join(ROOT, "4.5", "results_452_pipeline_p95_ms_measured.csv")
    c = os.path.join(ROOT, "4.5", "results_452_pipeline_p95_ms.csv")
    return m if os.path.isfile(m) else c


def append_experiment_chapter(doc: Document) -> None:
    doc.add_page_break()
    doc.add_heading("第4章 实验结果（数据与图表汇编）", level=1)
    _p(
        doc,
        "本节汇总仓库 4.2–4.5 当前可复现 CSV 与出图结果。"
        "计时协议：表 4-5-2 为 single_shot（n=1），非 P95；Human 2700s 为示意基线。"
        "基线为仓内简化实现，见 docs/BASELINE_DECLARATION.md。",
        size=10,
    )

    doc.add_heading("4.2 跨模态编译准度（RQ1）", level=2)
    _p(
        doc,
        "在 500 题主基准上，Full(LLM-Trace) 执行成功率 100%（experiment_results_v2.csv）；"
        "Vanilla 仅 14.8%，说明 Schema 感知与 RAG 约束对可执行检索至关重要。",
    )
    _fig(doc, os.path.join(ROOT, "4.2", "Fig_4_1_ESR_Comparison.png"), "图 4-2-1 不同架构配置的 ESR 对比")
    _fig(doc, os.path.join(ROOT, "4.2", "Fig_4_2_Markov_Convergence.png"), "图 4-2-2 自反思编译迭代收敛")

    doc.add_heading("4.3 端到端溯源效能（RQ2）", level=2)
    _p(
        doc,
        "ρ=3000、20 战役 / 100 GT 边：LLM-Trace F1=0.96，显著高于 WATSON（≈0.004）与 Captain（≈0.059）；"
        "SIEM 规则基线为 0。ρ 扫描至 10000 时 F1=0.92，仍维持可用平台。",
    )
    _csv_table(doc, os.path.join(ROOT, "4.3", "results_431.csv"), "表 4-3-1 ρ=3000 系统对比（results_431.csv）")
    _fig(doc, os.path.join(ROOT, "4.3", "Fig_4_3_1_PRF_Comparison.png"), "图 4-3-1 Precision / Recall / F1")
    _csv_table(
        doc,
        os.path.join(ROOT, "4.3", "results_432.csv"),
        "表 4-3-2 背景噪声 ρ 扫描（results_432.csv）",
    )
    _fig(doc, os.path.join(ROOT, "4.3", "Fig_4_3_2_Robustness_Decay.png"), "图 4-3-2 F1 随 ρ 变化")

    doc.add_heading("4.4 机制消融（RAG 与语义剪枝）", level=2)
    _p(
        doc,
        "主集（20 战役）：RAG 开/关 F1 分别为 0.94 与 0.92，宏观持平。"
        "压力集 C_21–C_25（合规克隆）：关闭 RAG 时 F1=0.6，开启后 1.0，"
        "表明 RAG 价值集中在高压合规混淆场景。",
    )
    _csv_table(doc, os.path.join(ROOT, "4.4", "results_441_rag_prf_summary.csv"), "表 4-4-1a 主集 RAG 汇总")
    _csv_table(doc, os.path.join(ROOT, "4.4", "results_441_stress_rag_prf_summary.csv"), "表 4-4-1b 压力集 RAG 汇总")
    _fig(doc, os.path.join(ROOT, "4.4", "fig_4441_rag_main_stress_f1.png"), "图 4-4-1 RAG 主集与压力集 F1")
    _fig(doc, os.path.join(ROOT, "4.4", "fig_4442_c08_topology_pruning.png"), "图 4-4-2 C_08 剪枝前后拓扑")
    _csv_table(doc, os.path.join(ROOT, "4.4", "results_442_pruning_ablation.csv"), "表 4-4-2 剪枝压缩（442）")

    doc.add_heading("4.5 复杂度与管线墙钟（RQ4）", level=2)
    _p(
        doc,
        "C_08：I_causal 子图 |V|=162、|E|=161；语义剪枝后 |V|=6、|E|=5（96.89% 边压缩）。"
        "452 分段：T_LLM 占端到端墙钟约 99%；C_08 总时延约 15.05 s（api_http，冷启动单次）。",
    )
    _csv_table(doc, os.path.join(ROOT, "4.5", "table_4_5_1_C08.csv"), "表 4-5-1 C_08 波前序列（table_4_5_1_C08.csv）")
    _csv_table(doc, _pipe_csv(), "表 4-5-2 管线分段墙钟")
    _csv_table(doc, os.path.join(ROOT, "4.5", "results_452_cost_qoa_summary.csv"), "表 4-5-2 附 QoA / LLM 占比")
    _fig(doc, os.path.join(ROOT, "4.5", "fig_451_frontier_bars.png"), "图 4-5-1 BFS 波前层宽对比")
    _fig(doc, os.path.join(ROOT, "4.5", "fig_452_pipeline_latency.png"), "图 4-5-2 管线延迟堆叠（fig_452_pipeline_latency.png）")

    doc.add_heading("写稿核对清单", level=2)
    for line in [
        "摘要/结论 F1：用 0.96（ρ=3000），勿用 93.6%",
        "RAG：主集写持平；压力集写 0.6→1.0",
        "452：写 single_shot，不写 P95",
        "Human 2700s：注明 illustrative，不与 15s 机器管线混比",
    ]:
        _p(doc, "• " + line, size=10)


def build_summary_only():
    doc = Document()
    h = doc.add_heading("LLM-Trace 实验结果汇总", 0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    append_experiment_chapter(doc)
    doc.save(OUT_SUMMARY)
    print("wrote", OUT_SUMMARY)


def build_thesis_with_results():
    if not os.path.isfile(SRC_THESIS):
        print("[skip] missing", SRC_THESIS)
        return
    shutil.copy2(SRC_THESIS, OUT_THESIS)
    doc = Document(OUT_THESIS)
    append_experiment_chapter(doc)
    doc.save(OUT_THESIS)
    print("wrote", OUT_THESIS)


def main():
    os.makedirs(os.path.dirname(OUT_SUMMARY), exist_ok=True)
    build_summary_only()
    build_thesis_with_results()


if __name__ == "__main__":
    main()
