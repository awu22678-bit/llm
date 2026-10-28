# -*- coding: utf-8 -*-
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from merge_results_into_revised_draft import (  # noqa: E402
    ROOT,
    _csv_table,
    _fig,
    _p,
)
from docx import Document

OUT = os.path.join(ROOT, "LLM_Trace_Revised_Draft.docx")


def _elem_text(el) -> str:
    return "".join(el.itertext()).strip()


def _find_body_idx(doc, prefix: str, after_idx: int = 0) -> int | None:
    for i, el in enumerate(doc.element.body):
        if i < after_idx:
            continue
        if _elem_text(el).startswith(prefix):
            return i
    return None


def _remove_from_idx(doc, idx: int) -> None:
    body = doc.element.body
    for el in list(body)[idx:]:
        body.remove(el)


def _insert_results_before(doc, before_idx: int) -> None:
    anchor = doc.element.body[before_idx]
    tmp = Document()

    def add_heading(text, level=2):
        return tmp.add_heading(text, level=level)

    def add_para(text, bold=False, size=11):
        return _p(tmp, text, bold=bold, size=size)

    def add_fig(path, caption, width=5.5):
        _fig(tmp, path, caption, width=width)

    def add_csv(path, title=None, filter_fn=None, max_rows=25):
        _csv_table(tmp, path, title=title, filter_fn=filter_fn, max_rows=max_rows)

    add_heading("4.3 跨模态编译准度（RQ1）")
    add_para(
        "在 500 题主基准（seed=42）上，Full(LLM-Trace) 的执行成功率（ESR）为 100%，"
        "Vanilla 基线仅 14.8%。Markov 自纠错收敛细节从略。"
    )
    add_fig(
        os.path.join(ROOT, "4.2", "Fig_4_1_ESR_Comparison.png"),
        "图 4-3-1 跨模态编译执行成功率（ESR）消融",
    )

    add_heading("4.4 端到端溯源效能与鲁棒性（RQ2）")
    add_para(
        "在 ρ=3000、20 场战役 / 100 条 GT 边的设定下，LLM-Trace 的 Precision、Recall 与 F1 均为 0.96，"
        "显著优于仓内简化实现的 WATSON（F1≈0.004）与 Captain（F1≈0.059）；SIEM 规则基线为 0。"
        "当背景噪声 ρ 增至 10000 时，F1 仍维持在 0.92。对比基线为仓内简化实现，非官方原版系统。"
    )
    add_csv(
        os.path.join(ROOT, "4.3", "results_431.csv"),
        "表 4-4-1 ρ=3000 四系统对比",
    )
    add_fig(
        os.path.join(ROOT, "4.3", "Fig_4_3_1_PRF_Comparison.png"),
        "图 4-4-1 Precision / Recall / F1 对比",
    )
    add_csv(
        os.path.join(ROOT, "4.3", "results_432.csv"),
        "表 4-4-2 LLM-Trace 噪声扫描（节选 ρ=3000 与 10000）",
        filter_fn=lambda r: r.get("System") == "LLM-Trace"
        and str(r.get("Noise_Ratio")) in ("3000", "10000"),
        max_rows=2,
    )
    add_fig(
        os.path.join(ROOT, "4.3", "Fig_4_3_2_Robustness_Decay.png"),
        "图 4-4-2 F1 随背景噪声 ρ 的变化",
    )

    add_heading("4.5 机制消融（RAG 与语义剪枝）")
    add_para(
        "主集（20 战役）上 RAG 开/关的宏 F1 分别为 0.94 与 0.92，差异不大；"
        "RAG 的增益主要体现在合规克隆压力子集 C_21–C_25：关闭 RAG 时 F1=0.6，开启后为 1.0。"
    )
    add_csv(
        os.path.join(ROOT, "4.4", "results_441_stress_rag_prf_summary.csv"),
        "表 4-5-1 压力子集 RAG 消融（C_21–C_25）",
    )
    add_csv(
        os.path.join(ROOT, "4.4", "results_442_pruning_ablation.csv"),
        "表 4-5-2 C_08 剪枝压缩",
        filter_fn=lambda r: str(r.get("Campaign")) == "C_08",
        max_rows=2,
    )

    add_heading("4.6 复杂度验证与管线墙钟（RQ4）")
    add_para(
        "战役 C_08 上，I_causal 子图规模为 |V|=162、|E|=161；语义剪枝后收敛为 6 节点、5 边（96.89% 边压缩）。"
        "表 4-6-2 为单次冷启动剖析（single_shot，n=1），非 P95；Human 2700 s 为示意基线，"
        "与机器管线采用不同测量协议。LLM 段占端到端墙钟约 99%。"
    )
    add_csv(
        os.path.join(ROOT, "4.5", "table_4_5_1_C08.csv"),
        "表 4-6-1 C_08 BFS 波前与压缩",
    )
    add_csv(
        os.path.join(ROOT, "4.5", "results_452_pipeline_p95_ms.csv"),
        "表 4-6-2 管线分段墙钟",
        filter_fn=lambda r: str(r.get("Battle", "")).startswith("C_"),
        max_rows=3,
    )
    add_fig(
        os.path.join(ROOT, "4.5", "fig_452_pipeline_latency.png"),
        "图 4-6-1 管线延迟堆叠（C_08 约 15.05 s，single_shot）",
    )

    for el in list(tmp.element.body):
        anchor.addprevious(el)


def patch_text(doc: Document) -> None:
    for para in doc.paragraphs:
        t = para.text.strip()
        if t.startswith("在定制化异构对抗数据集上，ρ=3000"):
            para.clear()
            para.add_run(
                "在定制化异构对抗数据集上，ρ=3000 时 LLM-Trace 攻击边还原 F1=0.96；"
                "ρ=10000 时为 0.92。单场战役单次冷启动墙钟约 15 s（single_shot，n=1）。"
                "本研究为零信任架构下的自动化威胁溯源提供了可复现的原型与实证。"
            )
        if t.startswith("在 ρ=3000 下 F1=0.96；单次冷启动") and not t.startswith("4."):
            para.clear()
            para.add_run(
                "4. **系统性评估与开销分析。** ρ=3000 下 F1=0.96；单次冷启动墙钟约 15 s；"
                "LLM 段占主导（Token 计数待 engine 埋点）。"
            )
        if t.startswith("实验表明：在 ρ=3000 下 F1=0.96"):
            para.clear()
            para.add_run(
                "实验表明 ρ=3000 下 F1=0.96；合规压力子集 RAG 0.6→1.0；C_08 单次冷启动约 15 s。"
                "本文提出 LLM-Trace，通过 RAG 软约束、Text-to-SPL 与启发式图剪枝缓解异构检索门槛与依赖爆炸；"
                "局限包括合成数据、简化基线与 Token 成本待测。"
            )


def main():
    doc = Document(OUT)
    patch_text(doc)

    misplaced = _find_body_idx(doc, "4.2 跨模态编译准度（RQ1）", after_idx=0)
    if misplaced is not None:
        _remove_from_idx(doc, misplaced)

    sec5 = _find_body_idx(doc, "5. 讨论与局限性")
    if sec5 is None:
        raise SystemExit("missing section 5 heading")
    _insert_results_before(doc, sec5)

    doc.save(OUT)
    print("fixed", OUT)


if __name__ == "__main__":
    main()
