# -*- coding: utf-8 -*-
"""Publication figures for EI full paper."""
from __future__ import annotations

import os
import sys

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIG = os.path.join(ROOT, "figures", "paper")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial"],
    "axes.unicode_minus": False,
    "pdf.fonttype": 42,
    "font.size": 11,
    "axes.linewidth": 1.2,
})

C_OURS = "#8B2323"
C_BASE = "#4A6FA5"
C_GRAY = "#9AA5B1"
C_ACCENT = "#2E7D32"


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"{name}.{ext}"), dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("saved", name)


def fig_workflow():
    fig, ax = plt.subplots(figsize=(11, 3.8))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 3.8)
    ax.axis("off")
    layers = [
        (0.2, 2.0, 1.5, 1.2, "分析师\n自然语言", "#E3F2FD"),
        (2.0, 2.0, 1.6, 1.2, "RAG\n合规注入", "#E8F5E9"),
        (3.9, 2.0, 1.8, 1.2, "Text-to-SPL\n编译执行", "#FFF3E0"),
        (6.0, 2.0, 1.6, 1.2, "异构日志\n检索", "#FFF3E0"),
        (7.9, 2.0, 1.4, 1.2, "出处图\n构建", "#F3E5F5"),
        (5.2, 0.35, 2.2, 1.1, "Captain 闭包\n+ I_causal", "#FFEBEE"),
        (2.8, 0.35, 2.0, 1.1, "LLM 语义 MLE\n单路径", C_OURS, "white"),
    ]
    for item in layers:
        x, y, w, h, txt, col = item[:6]
        fc = col
        tc = item[6] if len(item) > 6 else "#222"
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", fc=fc, ec="#333", lw=1.3))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=9, color=tc, fontweight="bold" if col == C_OURS else "normal")
    arrows = [(1.7, 2.6, 2.0, 2.6), (3.6, 2.6, 3.9, 2.6), (5.7, 2.6, 6.0, 2.6), (7.6, 2.6, 7.9, 2.6),
              (8.6, 2.0, 6.3, 1.45), (5.2, 0.9, 4.8, 0.9)]
    for x1, y1, x2, y2 in arrows:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#444"))
    ax.text(5.5, 3.55, "LLM-Trace：安全语义编译与事后攻击边路径提取", ha="center", fontsize=12, fontweight="bold")
    save(fig, "fig01_workflow")


def fig_hub_explosion():
    fig, ax = plt.subplots(figsize=(7, 4))
    rho = [100, 500, 1000, 3000, 5000, 10000]
    captain_fp = [59, 590, 1086, 3168, 5258, 10400]
    llm_fp = [0, 0, 4, 4, 4, 8]
    x = np.arange(len(rho))
    w = 0.35
    ax.bar(x - w / 2, captain_fp, w, label="Captain 简化（FP）", color=C_BASE, alpha=0.85)
    ax.bar(x + w / 2, llm_fp, w, label="LLM-Trace（FP）", color=C_OURS, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([str(r) for r in rho])
    ax.set_xlabel("背景噪声密度 ρ")
    ax.set_ylabel("误报边数 FP（macro）")
    ax.set_title("咽喉节点依赖爆炸：闭包 FP vs 语义剪枝后 FP")
    ax.legend(frameon=False)
    ax.set_yscale("log")
    save(fig, "fig06_fp_vs_rho")


def fig_multiseed():
    p = os.path.join(ROOT, "4.4", "results_441_multiseed_summary.csv")
    if not os.path.isfile(p):
        return
    df = pd.read_csv(p)
    pivot = df.pivot(index="Campaign_ID", columns="Mode", values="F1_mean")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    im = ax.imshow(pivot.values, aspect="auto", cmap="RdYlGn", vmin=0.5, vmax=1.0)
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=8)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            ax.text(j, i, f"{pivot.values[i, j]:.2f}", ha="center", va="center", fontsize=7)
    ax.set_title("全战役 multiseed（3 seeds）F1 均值热力图")
    fig.colorbar(im, ax=ax, fraction=0.02)
    save(fig, "fig09_multiseed_heatmap")


def fig_latency_stack():
    p = os.path.join(ROOT, "4.5", "results_452_pipeline_p95_ms_measured.csv")
    if not os.path.isfile(p):
        p = os.path.join(ROOT, "4.5", "results_452_pipeline_p95_ms.csv")
    df = pd.read_csv(p)
    df = df[df["Battle"].str.startswith("C_")]
    fig, ax = plt.subplots(figsize=(7, 4))
    battles = df["Battle"].tolist()
    comp = df["T_compile_ms"].astype(float) / 1000
    retr = df["T_retrieval_ms"].astype(float) / 1000
    llm = df["T_LLM_prune_ms"].astype(float) / 1000
    x = np.arange(len(battles))
    ax.bar(x, comp, label="编译+闭包", color=C_GRAY)
    ax.bar(x, retr, bottom=comp, label="图检索", color=C_BASE, alpha=0.7)
    ax.bar(x, llm, bottom=comp + retr, label="LLM 剪枝", color=C_OURS)
    ax.set_xticks(x)
    ax.set_xticklabels(battles)
    ax.set_ylabel("墙钟时间 (s, P95)")
    ax.set_title("单战役管线分段延迟（n=10）")
    ax.legend(frameon=False, loc="upper right")
    for i, t in enumerate(df["T_total_s"]):
        ax.text(i, comp[i] + retr[i] + llm[i] + 0.3, f"{t}s", ha="center", fontsize=9)
    save(fig, "fig08_latency_stack")


def fig_token_cost():
    p = os.path.join(ROOT, "4.5", "results_452_cost_qoa_summary.csv")
    if not os.path.isfile(p):
        return
    df = pd.read_csv(p)
    fig, ax1 = plt.subplots(figsize=(7, 4))
    x = np.arange(len(df))
    bars = ax1.bar(x, df["tokens_total"].astype(float), color=C_OURS, alpha=0.85, width=0.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(df["campaign"])
    ax1.set_ylabel("Token 总数 (P95)")
    ax2 = ax1.twinx()
    ax2.plot(x, df["T_total"].astype(float), "o--", color=C_BASE, lw=2, markersize=8)
    ax2.set_ylabel("墙钟 (s, P95)")
    ax1.set_title("单战役 Token 与墙钟（冷启动，n=10）")
    for b, v in zip(bars, df["tokens_total"]):
        ax1.text(b.get_x() + b.get_width() / 2, float(v) + 300, f"{int(v)}", ha="center", fontsize=8)
    save(fig, "fig10_token_latency")


def _run_in_dir(subdir, script):
    import subprocess
    d = os.path.join(ROOT, subdir)
    subprocess.run([sys.executable, script], cwd=d, check=False)


def main():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import plot_paper_figures_v2 as p2
    p2.main()
    fig_workflow()
    fig_hub_explosion()
    fig_multiseed()
    fig_latency_stack()
    fig_token_cost()
    _run_in_dir("4.2", "plot_academic_charts.py")
    _run_in_dir("4.3", "plot_43_charts.py")
    _run_in_dir("4.4", "plot_44_paper_figs.py")
    print("all paper figures in", FIG)


if __name__ == "__main__":
    main()
