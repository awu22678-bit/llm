# -*- coding: utf-8 -*-
"""论文配图：架构图 + 三级消融 + 成本权衡 + 重绘主结果图。"""
from __future__ import annotations

import os

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

plt.rcParams.update(
    {
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "pdf.fonttype": 42,
        "font.size": 10,
    }
)


def fig_architecture():
    out = os.path.join(ROOT, "figures", "fig_architecture.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.2)
    ax.axis("off")

    boxes = [
        (0.3, 2.4, 1.6, 1.0, "分析师\n自然语言", "#E8F0FE"),
        (2.2, 2.4, 1.8, 1.0, "RAG\n合规注入", "#E8F0FE"),
        (4.3, 2.4, 1.9, 1.0, "Text-to-SPL\n编译", "#D5E8D4"),
        (6.5, 2.4, 1.7, 1.0, "异构日志\n检索", "#D5E8D4"),
        (8.4, 2.4, 1.4, 1.0, "出处图 G", "#FFF2CC"),
        (6.8, 0.5, 2.4, 1.2, "Captain 闭包\n+ I_causal", "#F8CECC"),
        (3.5, 0.5, 2.4, 1.2, "LLM 语义评分\nMLE 单路径", "#F8CECC"),
    ]
    for x, y, w, h, txt, col in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=col, ec="#333", lw=1.2))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=9)

    arrows = [
        (1.9, 2.9, 2.2, 2.9),
        (4.0, 2.9, 4.3, 2.9),
        (6.2, 2.9, 6.5, 2.9),
        (8.2, 2.9, 8.4, 2.9),
        (9.1, 2.4, 8.0, 1.7),
        (7.5, 0.5, 5.9, 0.5),
    ]
    for x1, y1, x2, y2 in arrows:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.2))
    ax.text(5, 3.85, "LLM-Trace：安全语义编译与事后攻击边路径提取", ha="center", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", out)


def fig_three_level_ablation():
    csv_path = os.path.join(ROOT, "4.3", "results_three_level_ablation.csv")
    if not os.path.isfile(csv_path):
        return
    df = pd.read_csv(csv_path)
    out = os.path.join(ROOT, "figures", "fig_three_level_ablation.png")
    labels = ["Captain\n全闭包", "I_causal\n时空过滤", "LLM MLE\n单路径"]
    f1 = df["F1"].tolist()
    fp = df["FP"].tolist()
    x = np.arange(3)
    fig, ax1 = plt.subplots(figsize=(7, 4))
    bars = ax1.bar(x, f1, color=["#A8B6CC", "#6B8E9F", "#8B2323"], width=0.55)
    ax1.set_ylabel("F1")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylim(0, 1.05)
    for b, v in zip(bars, f1):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.02, f"{v:.3f}", ha="center", fontsize=9)
    ax2 = ax1.twinx()
    ax2.plot(x, fp, "o--", color="#555", label="FP")
    ax2.set_ylabel("FP（对数轴）")
    ax2.set_yscale("log")
    ax2.set_ylim(max(1, min(fp) / 2), max(fp) * 2)
    fig.suptitle("三级消融（ρ=3000，20 战役）", fontsize=11)
    fig.tight_layout()
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", out)


def fig_cost_tradeoff():
    out = os.path.join(ROOT, "figures", "fig_cost_tradeoff.png")
    systems = ["Captain\n(简化)", "LLM-Trace"]
    time_ms = [2.2, 928332]
    f1 = [0.059, 0.96]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(time_ms, f1, s=[120, 220], c=["#A8B6CC", "#8B2323"], zorder=3)
    for i, s in enumerate(systems):
        ax.annotate(s, (time_ms[i], f1[i]), textcoords="offset points", xytext=(8, 8), fontsize=9)
    ax.set_xscale("log")
    ax.set_xlabel("墙钟时间 (ms, log)")
    ax.set_ylabel("F1")
    ax.set_title("精度—延迟权衡（ρ=3000，20 战役聚合）")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", out)


def fig_baseline_prf():
    csv_path = os.path.join(ROOT, "4.3", "results_431.csv")
    df = pd.read_csv(csv_path)
    out = os.path.join(ROOT, "figures", "fig_baseline_prf.png")
    systems = df["System"].tolist()
    metrics = ["Precision", "Recall", "F1_Score"]
    x = np.arange(len(systems))
    w = 0.25
    fig, ax = plt.subplots(figsize=(8, 4))
    for i, m in enumerate(metrics):
        ax.bar(x + (i - 1) * w, df[m], w, label=m.replace("_Score", ""))
    ax.set_xticks(x)
    ax.set_xticklabels(systems, rotation=15)
    ax.set_ylim(0, 1.05)
    ax.legend()
    ax.set_title("四系统攻击边 P/R/F1（简化范式基线，ρ=3000）")
    fig.tight_layout()
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", out)


def main():
    fig_architecture()
    fig_three_level_ablation()
    fig_cost_tradeoff()
    fig_baseline_prf()
    for mod, fn in [
        ("4.2.plot_academic_charts", "main"),
        ("4.3.plot_43_charts", "main"),
    ]:
        try:
            import importlib

            m = importlib.import_module(mod)
            if hasattr(m, fn):
                getattr(m, fn)()
        except Exception as e:
            print("skip", mod, e)


if __name__ == "__main__":
    main()
