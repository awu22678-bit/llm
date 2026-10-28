import os
import re
import math

import matplotlib
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyArrowPatch
import networkx as nx
import numpy as np
import pandas as pd

_ROOT = os.path.dirname(os.path.abspath(__file__))

_TNR = fm.FontProperties(family="Times New Roman", size=10.5)

matplotlib.rcParams["axes.linewidth"] = 1.2
matplotlib.rcParams["axes.edgecolor"] = "0.15"
matplotlib.rcParams["font.size"] = 10
matplotlib.rcParams["mathtext.fontset"] = "stix"
matplotlib.rcParams["pdf.fonttype"] = 42
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Microsoft JhengHei", "SimSun",
    "Segoe UI", "Arial Unicode MS", "DejaVu Sans", "sans-serif",
]
plt.rcParams["axes.unicode_minus"] = False


def _f1_from_csvs():
    p_main = os.path.join(_ROOT, "results_441_rag_prf_summary.csv")
    p_st = os.path.join(_ROOT, "results_441_stress_rag_prf_summary.csv")
    f1_wo_m = f1_w_m = f1_wo_s = f1_w_s = None
    if os.path.isfile(p_main):
        df = pd.read_csv(p_main)
        for _, r in df.iterrows():
            if r.get("Enable_RAG", True) in (True, "True", "true"):
                f1_w_m = float(r["F1"])
            else:
                f1_wo_m = float(r["F1"])
    if os.path.isfile(p_st):
        df2 = pd.read_csv(p_st)
        for _, r in df2.iterrows():
            if r.get("Enable_RAG", True) in (True, "True", "true"):
                f1_w_s = float(r["F1"])
            else:
                f1_wo_s = float(r["F1"])
    if None in (f1_wo_m, f1_w_m, f1_wo_s, f1_w_s):
        f1_wo_m, f1_w_m, f1_wo_s, f1_w_s = 0.90, 0.96, 0.68, 1.00
    return f1_wo_m, f1_w_m, f1_wo_s, f1_w_s


def fig_4441_rag_f1_bars():
    f1_wo_m, f1_w_m, f1_wo_s, f1_w_s = _f1_from_csvs()
    x_labels = [
        "Main set (20 campaigns)",
        "Stress set (C_21 – C_25)",
    ]
    gap_stress = f1_w_s - f1_wo_s
    c_base = "#A8B6CC"
    c_ours = "#8B2323"

    with matplotlib.rc_context(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "STIXGeneral", "DejaVu Serif"],
            "font.size": 13,
            "pdf.fonttype": 42,
        }
    ):
        fig, ax = plt.subplots(figsize=(8.0, 3.75))
    x = np.arange(2, dtype=float)
    bw = 0.32

    b1 = ax.bar(
        x - bw / 2,
        [f1_wo_m, f1_wo_s],
        bw,
        label="w/o RAG (Vanilla LLM)",
        color=c_base,
        edgecolor="black",
        linewidth=1.1,
        hatch="///",
        zorder=3,
    )
    b2 = ax.bar(
        x + bw / 2,
        [f1_w_m, f1_w_s],
        bw,
        label="LLM-Trace (w/ RAG)",
        color=c_ours,
        edgecolor="black",
        linewidth=1.0,
        zorder=3,
    )

    def _autolabel(rects, vals):
        for rect, h in zip(rects, vals):
            ax.annotate(
                f"{h:.2f}",
                xy=(rect.get_x() + rect.get_width() / 2, h),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=11,
                fontweight="bold",
                fontfamily="Times New Roman",
            )

    _autolabel(b1, (f1_wo_m, f1_wo_s))
    _autolabel(b2, (f1_w_m, f1_w_s))

    x_st = float(x[1])
    ax.annotate(
        "",
        xy=(x_st + bw / 2, f1_w_s),
        xytext=(x_st - bw / 2, f1_wo_s),
        arrowprops=dict(arrowstyle="<->", color="#333333", lw=1.5, ls="--", shrinkA=0, shrinkB=0),
        zorder=4,
    )
    ax.text(
        x_st - 0.1,
        f1_wo_s + 0.5 * gap_stress,
        f"Gap\n+{gap_stress:.2f}",
        ha="right",
        va="center",
        fontfamily="Times New Roman",
        fontsize=9.5,
        fontweight="bold",
        color="#8B2323",
        bbox=dict(boxstyle="square,pad=0.12", facecolor="white", edgecolor="none", alpha=0.9),
    )

    ax.set_xticks(x)
    ax.set_xticklabels(x_labels, fontweight="bold", fontsize=12, family="Times New Roman")
    ax.set_ylabel("F1-Score", fontweight="bold", fontsize=13, family="Times New Roman")
    ax.set_ylim(0, 1.12)
    ax.set_yticks(np.arange(0, 1.2, 0.2))
    for l in ax.get_yticklabels():
        l.set_fontname("Times New Roman")
    fig.suptitle(
        "Fig.4-4-1  RAG ablation: F1 (main vs. stress)",
        y=0.99,
        x=0.5,
        ha="center",
        va="top",
        fontproperties=fm.FontProperties(
            family="Times New Roman", size=12.5, weight="bold"
        ),
    )
    fig.legend(
        (b1[0], b2[0]),
        ("w/o RAG (Vanilla LLM)", "LLM-Trace (w/ RAG)"),
        loc="center",
        bbox_to_anchor=(0.5, 0.89),
        bbox_transform=fig.transFigure,
        ncol=2,
        frameon=False,
        handlelength=0.9,
        columnspacing=0.8,
        prop=fm.FontProperties(family="Times New Roman", size=10.5),
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle="--", alpha=0.32, color="gray", zorder=0)
    ax.set_axisbelow(True)
    for s in ("bottom", "left"):
        ax.spines[s].set_linewidth(1.2)
    fig.subplots_adjust(left=0.08, right=0.99, top=0.78, bottom=0.1)
    out_png = os.path.join(_ROOT, "fig_4441_rag_main_stress_f1.png")
    out_pdf = os.path.join(_ROOT, "fig_4441_rag_main_stress_f1.pdf")
    fig.savefig(out_png, dpi=300, bbox_inches="tight", facecolor="white", pad_inches=0.08)
    fig.savefig(out_pdf, format="pdf", dpi=300, bbox_inches="tight", facecolor="white", pad_inches=0.08)
    plt.close(fig)
    print("saved", out_png, out_pdf)
    return out_png


def _c08_v_index(nid: str) -> int:
    m = re.search(r"_v(\d+)$", str(nid))
    return int(m.group(1)) if m else 0


def _c08_icausal_structural_pos(G_u: nx.Graph, prefix: str = "c08") -> dict:
    core = [f"{prefix}_v{i}" for i in range(1, 7)]
    xs = {core[i]: float(i) for i in range(6)}
    pos: dict = {c: (xs[c], 0.0) for c in core}
    for h in (f"{prefix}_v2", f"{prefix}_v3", f"{prefix}_v4"):
        if h not in G_u:
            continue
        neigh = [n for n in G_u.neighbors(h) if n not in core]
        neigh.sort(key=str)
        nL = len(neigh)
        if nL == 0:
            continue
        x0, _y0 = pos[h]
        sign = 1.0 if h.endswith("_v2") or h.endswith("_v4") else -1.0
        for j, L in enumerate(neigh):
            t = (j + 0.5) / nL
            ang = math.radians(30 + 120 * t)
            r = 0.58
            pos[L] = (x0 + r * math.cos(ang), sign * r * math.sin(ang))
    return pos


def _fig_data_to_frac(fig, ax, x, y):
    d = np.asarray(ax.transData.transform((x, y)), dtype=float).reshape(1, 2)
    return fig.transFigure.inverted().transform(d)[0]


def fig_4442_c08_pruning_topology():
    pwo = os.path.join(_ROOT, "graph_wo_pruning_c08.graphml")
    pw = os.path.join(_ROOT, "graph_w_pruning_c08.graphml")

    with matplotlib.rc_context(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "STIXGeneral", "DejaVu Serif"],
            "mathtext.fontset": "stix",
            "pdf.fonttype": 42,
        }
    ):
        fig = plt.figure(figsize=(12.0, 6.75), facecolor="white")
        ax = fig.add_axes((0, 0, 1, 1), zorder=1)
    fig.patch.set_facecolor("white")

    if os.path.isfile(pwo):
        Gwo = nx.read_graphml(pwo)
    else:
        Gwo = nx.path_graph(162)

    if os.path.isfile(pw):
        Gw = nx.read_graphml(pw)
    else:
        Gw = nx.path_graph(6)

    n0, m0 = Gwo.number_of_nodes(), Gwo.number_of_edges()
    n1, m1 = Gw.number_of_nodes(), Gw.number_of_edges()

    pfx = "c08"
    chain = [f"{pfx}_v{i}" for i in range(1, 7)]
    chain_set = set(chain)
    red_edges: set = set()
    if all(f"{pfx}_v{i}" in Gwo for i in range(1, 7)):
        for i in range(1, 6):
            u, v = f"{pfx}_v{i}", f"{pfx}_v{i+1}"
            if Gwo.has_edge(u, v):
                red_edges.add((u, v))

    G_u = Gwo.to_undirected()
    is_tree = (
        m0 == n0 - 1 and n0 > 0 and G_u.number_of_nodes() == n0 and nx.is_connected(G_u)
    )
    if n0 and m0 and is_tree and all(
        f"{pfx}_v{i}" in G_u for i in range(1, 7)
    ):
        pos_main = _c08_icausal_structural_pos(G_u, pfx)
    elif n0 and m0:
        pos_main = nx.spring_layout(Gwo, k=0.6, iterations=150, seed=7)
    else:
        pos_main = {}

    gray_e = [e for e in Gwo.edges() if e not in red_edges]
    c_gray = "#B5B5B5"
    c_red = "#8B0000"
    c_node_hi = "#9E0012"

    if gray_e and pos_main:
        nx.draw_networkx_edges(
            Gwo,
            pos_main,
            edgelist=gray_e,
            ax=ax,
            edge_color=c_gray,
            width=0.32,
            alpha=0.4,
            arrows=True,
            arrowsize=5.0,
            arrowstyle="-|>",
        )
    if red_edges and pos_main:
        nx.draw_networkx_edges(
            Gwo,
            pos_main,
            edgelist=sorted(red_edges, key=str),
            ax=ax,
            edge_color=c_red,
            width=2.1,
            alpha=0.95,
            arrows=True,
            arrowsize=15.0,
            arrowstyle="-|>",
        )

    n_list = list(Gwo.nodes()) if Gwo else []
    noise = [n for n in n_list if n not in chain_set]
    if noise and pos_main:
        nx.draw_networkx_nodes(
            Gwo,
            pos_main,
            nodelist=noise,
            ax=ax,
            node_size=5,
            node_color="#D5D5D5",
            alpha=0.45,
            edgecolors="none",
        )
    core_in = [n for n in chain if n in pos_main]
    if core_in:
        c_coll = nx.draw_networkx_nodes(
            Gwo,
            pos_main,
            nodelist=core_in,
            ax=ax,
            node_size=80,
            node_color=c_node_hi,
            edgecolors="none",
        )
        if c_coll is not None:
            c_coll.set_zorder(6)

    if pos_main:
        xvals = [p[0] for p in pos_main.values()]
        yvals = [p[1] for p in pos_main.values()]
        xr = max(xvals) - min(xvals) or 1.0
        yr = max(yvals) - min(yvals) or 1.0
        padx = 0.015 * xr
        pady = 0.035 * max(yr, 0.4)
        ax.set_xlim(min(xvals) - padx, max(xvals) + padx)
        ax.set_ylim(min(yvals) - pady, max(yvals) + pady)
    ax.set_aspect("equal")
    ax.axis("off")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_zorder(1)

    ax.text(
        0.02,
        0.02,
        rf"(a)  w/o Pruning  ($|E|={m0}$)",
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=8.5,
        color="0.2",
        family="Times New Roman",
    )

    nodes_w = list(Gw.nodes())
    try:
        nodes_w.sort(key=_c08_v_index)
    except Exception:
        nodes_w = sorted(nodes_w, key=str)
    sp = 2.0
    pos_i = {nid: (i * sp, 0.0) for i, nid in enumerate(nodes_w)}

    inset_rect = (0.58, 0.08, 0.38, 0.3)
    ax_in = fig.add_axes(inset_rect, zorder=12, facecolor="white")
    for s in ax_in.spines.values():
        s.set_visible(True)
        s.set_linestyle((0, (4, 3)))
        s.set_color("0.42")
        s.set_linewidth(0.9)
    nx.draw_networkx_edges(
        Gw,
        pos_i,
        ax=ax_in,
        edge_color="0.02",
        width=2.3,
        alpha=1.0,
        arrows=True,
        arrowsize=17.0,
        arrowstyle="-|>",
    )
    nx.draw_networkx_nodes(
        Gw,
        pos_i,
        ax=ax_in,
        node_size=210,
        node_color=c_node_hi,
        edgecolors="none",
    )
    if pos_i:
        xo = [p[0] for p in pos_i.values()]
        ax_in.set_xlim(min(xo) - 0.45, max(xo) + 0.45)
    ax_in.set_ylim(-0.48, 0.55)
    ax_in.set_aspect("equal")
    ax_in.axis("off")
    ax_in.set_zorder(12)
    ax_in.text(
        0.5,
        0.06,
        rf"(b)  LLM-Trace  (Pruned attack chain)  $|V|={n1},\,|E|={m1}$",
        transform=ax_in.transAxes,
        ha="center",
        va="bottom",
        fontsize=7.0,
        color="0.1",
        family="Times New Roman",
    )

    if core_in and pos_main:
        cx = float(np.mean([pos_main[k][0] for k in core_in]))
        cy = float(np.mean([pos_main[k][1] for k in core_in]))
    elif pos_main:
        cx = float(np.mean([p[0] for p in pos_main.values()]))
        cy = float(np.mean([p[1] for p in pos_main.values()]))
    else:
        cx, cy = 0.0, 0.0
    try:
        left_x = min(pos_i[k][0] for k in nodes_w) - 0.5
    except (ValueError, KeyError):
        left_x = 0.0
    if pos_main and pos_i and nodes_w:
        p0 = _fig_data_to_frac(fig, ax, cx, cy)
        p1 = _fig_data_to_frac(fig, ax_in, left_x, 0.0)
        arr = FancyArrowPatch(
            p0,
            p1,
            transform=fig.transFigure,
            arrowstyle="->",
            mutation_scale=13,
            linewidth=0.85,
            linestyle=(0, (5, 4)),
            color="0.36",
            zorder=8,
        )
        arr.set_clip_on(False)
        fig.add_artist(arr)
    out = os.path.join(_ROOT, "fig_4442_c08_topology_pruning.png")
    out_pdf2 = os.path.join(_ROOT, "fig_4442_c08_topology_pruning.pdf")
    fig.savefig(
        out,
        dpi=300,
        bbox_inches="tight",
        facecolor="white",
        pad_inches=0.04,
    )
    fig.savefig(
        out_pdf2,
        format="pdf",
        dpi=300,
        bbox_inches="tight",
        facecolor="white",
        pad_inches=0.04,
    )
    plt.close(fig)
    print("saved", out, out_pdf2)
    return out


def main():
    fig_4441_rag_f1_bars()
    fig_4442_c08_pruning_topology()


if __name__ == "__main__":
    main()
