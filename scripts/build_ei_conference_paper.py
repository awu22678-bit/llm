# -*- coding: utf-8 -*-
"""Build EI-style Chinese paper docx from LLM_Trace_EI_Paper.md content."""
from __future__ import annotations

import csv
import os

from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_EI_Conference_Paper.docx")
FIG = os.path.join(ROOT, "figures")


def _p(doc, text, bold=False, size=11, align=None):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    if align:
        r.alignment = align
    return r


def _fig(doc, name, caption, w=5.8):
    path = os.path.join(FIG, name)
    if not os.path.isfile(path):
        _p(doc, f"[图缺失] {name}")
        return
    doc.add_picture(path, width=Inches(w))
    c = doc.add_paragraph(caption)
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if c.runs:
        c.runs[0].font.size = Pt(9)
    doc.add_paragraph()


def _csv(doc, path, title, max_rows=8):
    _p(doc, title, bold=True, size=10)
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return
    hdr = list(rows[0].keys())
    body = rows[:max_rows]
    t = doc.add_table(rows=1 + len(body), cols=len(hdr))
    t.style = "Table Grid"
    for j, h in enumerate(hdr):
        t.rows[0].cells[j].text = str(h)
    for i, row in enumerate(body, 1):
        for j, h in enumerate(hdr):
            t.rows[i].cells[j].text = str(row.get(h, ""))
    doc.add_paragraph()


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = title.add_run("LLM-Trace：面向零信任终端合规审计的跨模态语义编译与图谱剪枝")
    tr.bold = True
    tr.font.size = Pt(14)

    _p(doc, "（投稿：EI 检索国际会议，审稿中）", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()

    _p(doc, "摘要", bold=True, size=11)
    _p(
        doc,
        "零信任终端事后合规审计中，分析师需跨堡垒机、4A 平台与数据库等多源异构日志手工编写 SPL/SQL；"
        "离地攻击（LotL）又使传统规则难以命中，咽喉节点并发还会导致出处图依赖爆炸。"
        "本文提出 LLM-Trace：以 RAG 注入合规软约束，Text-to-SPL 将自然语言编译为可执行查询，"
        "并在 Captain 式告警反向子图上用 LLM 语义评分提取单条 MLE 攻击路径。"
        "在可复现合成基准（20 战役、100 条 GT 攻击边，ρ=3000）上，查询编译 ESR=100%，"
        "攻击边 F1=0.96（相对仓内简化 Captain 基线 0.059；非 NDSS 官方复现）。"
        "三级消融表明：I_causal 单独几乎不改变边集 F1，F1 增益来自 MLE 单路径将 FP 从 3168 压至 4。"
        "全管线 20 战役约 928 s，单战役冷启动约 15 s（n=1）。",
        size=10.5,
    )
    _p(doc, "关键词：零信任；合规审计；Text-to-SPL；出处图；大语言模型", size=10)

    doc.add_heading("1  引言", level=1)
    _p(
        doc,
        "终端侧 LotL 与特权滥用使“规则能命中”与“能定责”成为两件不同的事。"
        "WATSON（NDSS'21）解决会话级行为抽象，Captain（NDSS'25）解决实时检测误报——"
        "本文聚焦事后 Tier-2/3 的**攻击边路径重构**，与上述任务不可数值对齐。"
        "我们在合成 ZTA 靶场上用范式级简化基线检验：当 Captain 式反向 BFS 在咽喉节点 FP 爆炸时，"
        "LLM 语义剪枝能否把分析师可见边规模压下去。",
    )

    doc.add_heading("2  方法与威胁模型", level=1)
    _fig(doc, "fig_architecture.png", "图1  LLM-Trace 总体架构")
    _p(
        doc,
        "系统分四段：意图捕获→RAG 合规注入→Text-to-SPL 编译→出处图构建与剪枝。"
        "剪枝阶段先取告警根反向 BFS 闭包（与 Captain 简化基线同范式），"
        "再经 I_causal（Δt≤3600s、实体弱交集）过滤，"
        "最后对语义指纹批处理打分，以 w=−log H_sem 做 Dijkstra，输出 chain_start→alert 的**单条路径**（约 5 边/战役）。"
        "必须声明：Captain 基线输出**全闭包边集**（数千边），LLM-Trace 输出**单路径**——"
        "二者 F1 差距部分来自输出任务不对称，核心贡献是闭包上的 FP 压缩。",
    )

    doc.add_heading("3  实验设置", level=1)
    _p(
        doc,
        "数据集：SEED=42，20 战役×5 GT 边，ρ=3000 时约 3268 条日志。"
        "基线均为仓内简化实现（2 规则 SIEM、600s 实体窗 WATSON、反向 BFS Captain），"
        "不得与 WATSON 92.8% 或 CAPTAIN 全检出直接对比。",
    )

    doc.add_heading("4  结果与分析", level=1)
    doc.add_heading("4.1  端到端对比（ρ=3000）", level=2)
    _fig(doc, "fig_baseline_prf.png", "图2  四系统 P/R/F1（简化范式基线）")
    _csv(doc, os.path.join(ROOT, "4.3", "results_431.csv"), "表1  results_431.csv")

    doc.add_heading("4.2  三级消融", level=2)
    _p(
        doc,
        "表2 显示：L1/L2 在边集指标下 F1 均为 0.059（FP=3168），"
        "说明 I_causal 对 macro-F1 贡献有限；L3 MLE 单路径将 FP 降至 4、F1 升至 0.96。"
        "单战役边规模由约 161 条降至 5 条（约 97% 压缩）。",
    )
    _csv(doc, os.path.join(ROOT, "4.3", "results_three_level_ablation.csv"), "表2  三级消融")
    _fig(doc, "fig_three_level_ablation.png", "图3  三级消融 F1 与 FP")

    doc.add_heading("4.3  RAG 与 F1 口径", level=2)
    _p(
        doc,
        "§4.1 主表 F1=0.96 来自 results_431（四系统同跑配置）。"
        "§4.3 RAG 消融主集 macro F1 为 0.94（开）/ 0.92（关），差异来自 RAG 开关重跑，"
        "不代表 RAG 将主结论从 0.92 提升至 0.96。"
        "压力子集 C_21–C_25 上 RAG 将 F1 从 0.6 提升至 1.0——RAG 仅在合规语义克隆场景 decisive。",
    )
    _csv(
        doc,
        os.path.join(ROOT, "4.4", "results_441_stress_rag_prf_summary.csv"),
        "表3  压力子集 RAG",
    )

    doc.add_heading("4.4  成本与延迟", level=2)
    _fig(doc, "fig_cost_tradeoff.png", "图4  精度—延迟权衡（log 轴）")
    _p(
        doc,
        "Captain 简化基线 2 ms vs LLM-Trace 928 s（20 战役）；单战役冷启动 15–18 s（n=1）。"
        "LLM 指纹类约 139–152/战役；Token 计数待 engine 埋点。"
        "multiseed（C_08，3 seeds）F1 均为 1.0，全战役 multiseed 与 n≥10 延迟留作后续工作。",
    )
    _csv(
        doc,
        os.path.join(ROOT, "4.5", "results_452_cost_qoa_summary.csv"),
        "表4  单战役墙钟与指纹类",
    )

    doc.add_heading("4.5  外部效度（规划）", level=2)
    _p(
        doc,
        "DARPA TC E3 最小试点已列入规划（results_darpa_tc_pilot.csv），"
        "用于验证剪枝模块在外部 schema 上的可移植性；主结论仍锚定合成 ZTA 基准。",
    )

    doc.add_heading("5  结论", level=1)
    _p(
        doc,
        "LLM-Trace 在合成零信任基准上实现了可执行的 Text-to-SPL 工作流，"
        "并在 Captain 闭包上将攻击边 F1 由 0.059 提升至 0.96（FP 3168→4）。"
        "上述结论限于同图、简化基线、受控任务；非对 NDSS'21/25 的系统级超越。"
        "后续将补充 DARPA 试点、Token 成本与 multiseed 统计。",
    )

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
