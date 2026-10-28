# -*- coding: utf-8 -*-
"""Merge selective experiment results into LLM_Trace_Revised_Draft.docx."""
from __future__ import annotations

import csv
import os
import shutil
from datetime import datetime

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "LLM_Trace_Revised_Draft.docx")
OUT = os.path.join(ROOT, "LLM_Trace_Revised_Draft.docx")
BACKUP = os.path.join(ROOT, f"LLM_Trace_Revised_Draft_backup_{datetime.now():%Y%m%d_%H%M%S}.docx")


def _p(doc, text, bold=False, size=11):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    return r


def _csv_table(doc, path, title=None, filter_fn=None, max_rows=25):
    if title:
        _p(doc, title, bold=True, size=12)
    if not os.path.isfile(path):
        _p(doc, f"[缺失] {path}")
        return
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if filter_fn:
        rows = [r for r in rows if filter_fn(r)]
    if not rows:
        _p(doc, "(无匹配行)")
        return
    hdr = list(rows[0].keys())
    body = rows[:max_rows]
    tbl = doc.add_table(rows=1 + len(body), cols=len(hdr))
    tbl.style = "Table Grid"
    for j, h in enumerate(hdr):
        tbl.rows[0].cells[j].text = str(h)
    for i, row in enumerate(body, 1):
        for j, h in enumerate(hdr):
            tbl.rows[i].cells[j].text = str(row.get(h, ""))
    doc.add_paragraph()


def _fig(doc, path, caption, width=5.5):
    if not os.path.isfile(path):
        _p(doc, f"[图缺失] {path}")
        return
    doc.add_picture(path, width=Inches(width))
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if cap.runs:
        cap.runs[0].font.size = Pt(10)
    doc.add_paragraph()


def append_evaluation_results(doc: Document) -> None:
    doc.add_heading("4.2 跨模态编译准度（RQ1）", level=2)
    _p(
        doc,
        "在 500 题主基准（seed=42）上，Full(LLM-Trace) 的执行成功率（ESR）为 100%，"
        "Vanilla 基线仅 14.8%（experiment_results_v2.csv）。"
        "Markov 自纠错收敛细节从略。",
    )
    _fig(
        doc,
        os.path.join(ROOT, "4.2", "Fig_4_1_ESR_Comparison.png"),
        "图 4-2-1 跨模态编译执行成功率（ESR）消融",
    )

    doc.add_heading("4.3 端到端溯源效能与鲁棒性（RQ2）", level=2)
    _p(
        doc,
        "在 ρ=3000、20 场战役 / 100 条 GT 边的设定下，LLM-Trace 的 Precision、Recall 与 F1 均为 0.96，"
        "显著优于仓内简化实现的 WATSON（F1≈0.004）与 Captain（F1≈0.059）；SIEM 规则基线为 0。"
        "当背景噪声 ρ 增至 10000 时，F1 仍维持在 0.92。",
    )
    _csv_table(
        doc,
        os.path.join(ROOT, "4.3", "results_431.csv"),
        "表 4-3-1 ρ=3000 四系统对比（results_431.csv）",
    )
    _fig(
        doc,
        os.path.join(ROOT, "4.3", "Fig_4_3_1_PRF_Comparison.png"),
        "图 4-3-1 Precision / Recall / F1 对比",
    )
    _csv_table(
        doc,
        os.path.join(ROOT, "4.3", "results_432.csv"),
        "表 4-3-2 LLM-Trace 噪声扫描（节选 ρ=3000 与 10000）",
        filter_fn=lambda r: r.get("System") == "LLM-Trace"
        and str(r.get("Noise_Ratio")) in ("3000", "10000"),
        max_rows=2,
    )
    _fig(
        doc,
        os.path.join(ROOT, "4.3", "Fig_4_3_2_Robustness_Decay.png"),
        "图 4-3-2 F1 随背景噪声 ρ 的变化",
    )

    doc.add_heading("4.4 机制消融（RAG 与语义剪枝）", level=2)
    _p(
        doc,
        "主集（20 战役）上 RAG 开/关的宏 F1 分别为 0.94 与 0.92，差异不大；"
        "RAG 的增益主要体现在合规克隆压力子集 C_21–C_25：关闭 RAG 时 F1=0.6，开启后为 1.0。"
        "拓扑剪枝可视化与 C_05 重复表从略。",
    )
    _csv_table(
        doc,
        os.path.join(ROOT, "4.4", "results_441_stress_rag_prf_summary.csv"),
        "表 4-4-1 压力子集 RAG 消融（C_21–C_25）",
    )
    _csv_table(
        doc,
        os.path.join(ROOT, "4.4", "results_442_pruning_ablation.csv"),
        "表 4-4-2 C_08 剪枝压缩（results_442_pruning_ablation.csv）",
        filter_fn=lambda r: str(r.get("Campaign")) == "C_08",
        max_rows=2,
    )

    doc.add_heading("4.5 复杂度验证与管线墙钟（RQ4）", level=2)
    _p(
        doc,
        "战役 C_08 上，I_causal 子图规模为 |V|=162、|E|=161；语义剪枝后收敛为 6 节点、5 边（96.89% 边压缩）。"
        "表 4-5-2 为单次冷启动剖析（single_shot，n=1），非 P95；Human 2700 s 为示意基线，"
        "与机器管线采用不同测量协议。LLM 段占端到端墙钟约 99%（results_452_cost_qoa_summary.csv）。",
    )
    _csv_table(
        doc,
        os.path.join(ROOT, "4.5", "table_4_5_1_C08.csv"),
        "表 4-5-1 C_08 BFS 波前与压缩（table_4_5_1_C08.csv）",
    )
    _csv_table(
        doc,
        os.path.join(ROOT, "4.5", "results_452_pipeline_p95_ms.csv"),
        "表 4-5-2 管线分段墙钟（results_452_pipeline_p95_ms.csv）",
        filter_fn=lambda r: str(r.get("Battle", "")).startswith("C_"),
        max_rows=3,
    )
    _fig(
        doc,
        os.path.join(ROOT, "4.5", "fig_452_pipeline_latency.png"),
        "图 4-5-2 管线延迟堆叠（C_08 约 15.05 s，single_shot）",
    )


def patch_key_paragraphs(doc: Document) -> None:
    abstract_new = (
        "在定制化异构对抗数据集上，ρ=3000 时 LLM-Trace 攻击边还原 F1=0.96；"
        "ρ=10000 时为 0.92。单场战役单次冷启动墙钟约 15 s（single_shot，n=1），"
        "LLM 推理段占主导。基线为仓内简化实现，详见 docs/BASELINE_DECLARATION.md。"
    )
    conclusion_new = (
        "实验表明：在 ρ=3000 下 F1=0.96；合规压力子集上 RAG 将 F1 从 0.6 提升至 1.0；"
        "C_08 单次冷启动墙钟约 15 s。上述结论受限于合成数据集与简化基线，"
        "Token 级成本统计待 engine 埋点后补充。"
    )
    for para in doc.paragraphs:
        t = para.text.strip()
        if t.startswith("在定制化的异构对抗数据集上的评估结果表明"):
            para.clear()
            para.add_run(abstract_new)
        if t.startswith("本文提出了 LLM-Trace") and "尽管在 Schema" in t:
            para.clear()
            para.add_run(conclusion_new)
        if "精准剔除披着合法外衣的业务并发边" in t:
            para.text = para.text.replace("精准剔除", "启发式剔除")
        if "显著降低了 MTTR，并系统量化了" in t:
            para.text = (
                "在 ρ=3000 下 F1=0.96；单次冷启动墙钟约 15 s（single_shot）；"
                "并报告 LLM 墙钟占比与 API 延迟折中（Token 计数待补充）。"
            )


def main():
    if not os.path.isfile(SRC):
        raise SystemExit(f"missing {SRC}")
    shutil.copy2(SRC, BACKUP)
    doc = Document(SRC)
    patch_key_paragraphs(doc)
    append_evaluation_results(doc)
    doc.save(OUT)
    print("backup", BACKUP)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
