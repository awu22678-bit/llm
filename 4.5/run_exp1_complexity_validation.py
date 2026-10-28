# -*- coding: utf-8 -*-
"""
4.5.1 frontier export + 4.5.2 stacked bar from CSV.

452 canonical table: results_452_pipeline_p95_ms.csv (legacy _p95_ms name; see 4.5/README.md).
  - Keeps existing rows when note contains measured; never writes to *_measured.csv.
  - If missing/unmeasured, writes illustrative placeholders (note=illustrative).
Fresh API timing: run_452_pipeline_bench.py -> results_452_pipeline_p95_ms_measured.csv (PIPELINE_452_OUT).
note: n=1 -> measured;single_shot (not P95); n>1 -> measured;p95.
"""
import ast
import csv
import os

import matplotlib
matplotlib.use("agg")
import matplotlib.pyplot as plt
import numpy as np

_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(_ROOT)

SRC_BFS = os.path.join(_ROOT, "results_451_bfs_frontier.csv")
OUT_LAYERS = os.path.join(_ROOT, "results_451_frontier_layers.csv")
FIG_451_BARS = os.path.join(_ROOT, "fig_451_frontier_bars.png")
FIG_451_BARS_PDF = os.path.join(_ROOT, "fig_451_frontier_bars.pdf")
PAPER_451_CAMPAIGN = os.getenv("FIG_451_PAPER_CAMPAIGN", "C_08")
OUT_452 = os.path.join(_ROOT, "results_452_pipeline_p95_ms.csv")  # paper canonical; not bench default
FIG_452 = os.path.join(_ROOT, "fig_452_pipeline_latency.png")
FIG_452_PDF = os.path.join(_ROOT, "fig_452_pipeline_latency.pdf")

ILLUSTRATIVE_452 = True


def _rows_have_measured_452(rows):
    for r in rows:
        b = str(r.get("Battle") or "")
        if b.startswith("C_") and "measured" in str(r.get("note") or "").lower():
            return True
    return False


def plot_452_stacked_from_csv_rows(rows):
    battles = [r for r in rows if str(r.get("Battle") or "").startswith("C_")]
    if not battles:
        return
    labels = {
        "C_01": "C_01 (regular)",
        "C_05": "C_05 (stress)",
        "C_08": "C_08 (concurrent)",
    }
    c_compile = (0.85, 0.85, 0.88)
    c_retr = (0.35, 0.55, 0.7)
    c_llm = (0.6, 0.05, 0.15)
    n = len(battles)
    y = np.arange(n)
    w_row = 0.55
    matplotlib.rcParams["pdf.fonttype"] = 42
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ms_rows = []
    for r in battles:
        ms_rows.append(
            {
                "label": labels.get(r["Battle"], r["Battle"]),
                "T_compile_ms": float(r["T_compile_ms"]),
                "T_retrieval_ms": float(r["T_retrieval_ms"]),
                "T_LLM_prune_ms": float(r["T_LLM_prune_ms"]),
            }
        )
    left = np.zeros(n)
    for key, col, lab in [
        ("T_compile_ms", c_compile, "$T_{compile}$"),
        ("T_retrieval_ms", c_retr, "$T_{retrieval}$"),
        ("T_LLM_prune_ms", c_llm, "$T_{LLM,prune}$"),
    ]:
        seg = [b[key] / 1000.0 for b in ms_rows]
        ax.barh(
            y,
            seg,
            left=left,
            height=w_row,
            color=col,
            label=lab,
            edgecolor="white",
            linewidth=0.5,
        )
        left = left + np.array(seg)
    ax.set_yticks(y)
    ax.set_yticklabels([b["label"] for b in ms_rows])
    ax.set_xlabel("Time (s)")
    xmax = max(left) * 1.15 if len(left) else 12.0
    ax.set_xlim(0, max(xmax, 0.5))
    note0 = str(battles[0].get("note") or "")
    nl = note0.lower()
    if "single_shot" in nl:
        subt = "measured single-shot"
    elif "p95" in nl:
        subt = "measured P95"
    else:
        subt = "measured"
    ax.set_title("Fig.4-5-2  Pipeline latency (" + subt + ")\n" + note0[:120])
    ax.grid(axis="x", alpha=0.3)
    ax.legend(loc="lower right", fontsize=7, ncol=3)
    ax.annotate(
        "Human Expert MTTR: ~2700 s (illustrative ref.)",
        xy=(max(left) * 0.65, max(n - 1.2, 0.35)),
        fontsize=8,
        color="0.3",
    )
    fig.tight_layout()
    fig.savefig(FIG_452, dpi=200, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG_452_PDF, format="pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    if not os.path.isfile(SRC_BFS):
        from run_451_bfs_frontier import run as bfs_run

        bfs_run()
    if not os.path.isfile(SRC_BFS):
        raise FileNotFoundError(SRC_BFS)


def _campaigns_in_bfs():
    camps = set()
    with open(SRC_BFS, "r", encoding="utf-8", newline="") as f:
        rdr = csv.DictReader(f)
        if "campaign" not in (rdr.fieldnames or []):
            return ["C_08"]
        for row in rdr:
            c = row.get("campaign")
            if c:
                camps.add(c)
    return sorted(camps, key=lambda x: (len(x), x))


def _read_undirected_pair(campaign: str):
    base = llm = None
    with open(SRC_BFS, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            c = row.get("campaign") or "C_08"
            if c != campaign:
                continue
            if row.get("BFS_mode", "") != "Undirected_Physical_Tree":
                continue
            if row.get("graph") == "w/o_Pruning_wo":
                base = ast.literal_eval(row["layer_count_json"])
            elif row.get("graph") == "w/Pruning_w":
                llm = ast.literal_eval(row["layer_count_json"])
    return base, llm


def _root_from_campaign(campaign: str) -> str:
    s = campaign.replace("C_", "").strip()
    return f"c{int(s):02d}_v1"


def empirical_k_baseline(series):
    r = ["-"]
    for i in range(1, len(series)):
        p = series[i - 1]
        r.append(f"{(series[i] / p) if p else 0.0:.4f}")
    return r


def _campaigns_for_layers(camps):
    if not camps:
        return ["C_08"]
    if PAPER_451_CAMPAIGN in camps:
        rest = sorted(
            [c for c in camps if c != PAPER_451_CAMPAIGN],
            key=lambda x: (len(x), x),
        )
        return [PAPER_451_CAMPAIGN] + rest
    return sorted(camps, key=lambda x: (len(x), x))


def export_451():
    _ensure_bfs_csv()
    camps = _campaigns_for_layers(_campaigns_in_bfs())
    all_rows = []
    for campaign in camps:
        base, llm = _read_undirected_pair(campaign)
        if base is None or llm is None:
            print("[skip 451] incomplete BFS for", campaign, flush=True)
            continue
        dmax = max(len(base), len(llm))
        base = list(base) + [0] * (dmax - len(base))
        llm = list(llm) + [0] * (dmax - len(llm))
        kstr = empirical_k_baseline(base)
        for d in range(len(base)):
            all_rows.append(
                {
                    "Campaign": campaign,
                    "Depth": d,
                    "Baseline_nodes": base[d],
                    "LLM_Trace_nodes": llm[d],
                    "Empirical_k_next_layer": kstr[d] if d < len(kstr) else "-",
                }
            )
        s_b, s_l = int(sum(base)), int(sum(llm))
        ovr = (1.0 - s_l / s_b) * 100.0 if s_b else 0.0
        all_rows.append(
            {
                "Campaign": campaign,
                "Depth": "Sum",
                "Baseline_nodes": s_b,
                "LLM_Trace_nodes": s_l,
                "Empirical_k_next_layer": f"node_compression_{ovr:.2f}%",
            }
        )
        if campaign != PAPER_451_CAMPAIGN:
            print("[451 table]", campaign, "node_compression%", round(ovr, 2), flush=True)
            continue
        root_tex = _root_from_campaign(campaign).replace("_", r"\_")
        x = np.arange(len(base), dtype=float)
        bw = 0.38
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        ax.bar(
            x - bw / 2,
            base,
            bw,
            label="w/o Pruning (undirected BFS)",
            color="#9E1B1B",
            edgecolor="0.1",
            linewidth=0.4,
        )
        ax.bar(
            x + bw / 2,
            llm,
            bw,
            label="LLM-Trace pruned",
            color="#0D47A1",
            edgecolor="0.1",
            linewidth=0.4,
        )
        ax.set_xlabel(f"BFS depth $d$ (from ${root_tex}$)")
        ax.set_ylabel("Nodes at depth $d$")
        ax.set_xticks(x)
        ax.set_xticklabels([str(int(v)) for v in x])
        ax.set_ylim(0, max(max(base), max(llm), 1) * 1.08)
        ax.legend(loc="upper right", fontsize=9, framealpha=0.92)
        ax.grid(axis="y", alpha=0.35)
        rho = os.getenv("PRUNING_ABLATION_RHO", "3000")
        ax.set_title(
            "Fig.4-5-1  Undirected BFS frontier width "
            f"({PAPER_451_CAMPAIGN}: $I_{{causal}}$ subgraph vs MLE path export), "
            f"$\\rho$={rho}"
        )
        fig.tight_layout()
        fig.savefig(FIG_451_BARS, dpi=300, bbox_inches="tight", facecolor="white")
        fig.savefig(FIG_451_BARS_PDF, format="pdf", bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print("[451 paper fig]", campaign, "node_compression%", round(ovr, 2), FIG_451_BARS, flush=True)
    with open(OUT_LAYERS, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "Campaign",
                "Depth",
                "Baseline_nodes",
                "LLM_Trace_nodes",
                "Empirical_k_next_layer",
            ],
        )
        w.writeheader()
        w.writerows(all_rows)


BATTLES = [
    {
        "id": "C_01",
        "label": "C_01 (regular)",
        "T_compile_ms": 1200,
        "T_retrieval_ms": 2900,
        "T_LLM_prune_ms": 1900,
    },
    {
        "id": "C_05",
        "label": "C_05 (stress)",
        "T_compile_ms": 1280,
        "T_retrieval_ms": 3800,
        "T_LLM_prune_ms": 2400,
    },
    {
        "id": "C_08",
        "label": "C_08 (concurrent)",
        "T_compile_ms": 1350,
        "T_retrieval_ms": 4200,
        "T_LLM_prune_ms": 2750,
    },
]


def export_452():
    rows = []
    if os.path.isfile(OUT_452):
        with open(OUT_452, "r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    if rows and _rows_have_measured_452(rows):
        plot_452_stacked_from_csv_rows(rows)
        print("[452] kept measured", OUT_452, flush=True)
        return

    # Fallback placeholders only; real timing -> run_452_pipeline_bench.py (_measured.csv)
    rows = []
    for b in BATTLES:
        ttot = b["T_compile_ms"] + b["T_retrieval_ms"] + b["T_LLM_prune_ms"]
        rows.append(
            {
                "Battle": b["id"],
                "T_compile_ms": b["T_compile_ms"],
                "T_retrieval_ms": b["T_retrieval_ms"],
                "T_LLM_prune_ms": b["T_LLM_prune_ms"],
                "T_total_s": round(ttot / 1000.0, 2),
                "note": "illustrative" if ILLUSTRATIVE_452 else "measured",
            }
        )
    rows.append(
        {
            "Battle": "Human_Tier3_MTTR_s",
            "T_compile_ms": "-",
            "T_retrieval_ms": "-",
            "T_LLM_prune_ms": "-",
            "T_total_s": 2700,
            "note": "illustrative",
        }
    )
    with open(OUT_452, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "Battle",
                "T_compile_ms",
                "T_retrieval_ms",
                "T_LLM_prune_ms",
                "T_total_s",
                "note",
            ],
        )
        w.writeheader()
        w.writerows(rows)

    c_compile = (0.85, 0.85, 0.88)
    c_retr = (0.35, 0.55, 0.7)
    c_llm = (0.6, 0.05, 0.15)
    n = len(BATTLES)
    y = np.arange(n)
    w_row = 0.55
    matplotlib.rcParams["pdf.fonttype"] = 42
    fig, ax = plt.subplots(figsize=(8, 3.2))
    left = np.zeros(n)
    for key, col, lab in [
        ("T_compile_ms", c_compile, "$T_{compile}$"),
        ("T_retrieval_ms", c_retr, "$T_{retrieval}$"),
        ("T_LLM_prune_ms", c_llm, "$T_{LLM,prune}$"),
    ]:
        seg = [b[key] / 1000.0 for b in BATTLES]
        ax.barh(
            y,
            seg,
            left=left,
            height=w_row,
            color=col,
            label=lab,
            edgecolor="white",
            linewidth=0.5,
        )
        left = left + np.array(seg)
    ax.set_yticks(y)
    ax.set_yticklabels([b["label"] for b in BATTLES])
    ax.set_xlabel("Time (s)")
    ax.set_xlim(0, 12)
    tit = "Fig.4-5-2  Pipeline latency (illustrative placeholder)"
    if not ILLUSTRATIVE_452:
        tit = "Fig.4-5-2  Pipeline latency (measured; see note column)"
    ax.set_title(tit)
    ax.grid(axis="x", alpha=0.3)
    ax.legend(loc="lower right", fontsize=7, ncol=3)
    ax.annotate(
        "Human Expert MTTR: ~2700 s (out of range)",
        xy=(10.2, 1.0),
        xytext=(6.0, 2.2),
        fontsize=8,
        color="0.3",
        arrowprops=dict(arrowstyle="->", color="0.4", ls="--"),
    )
    fig.tight_layout()
    fig.savefig(FIG_452, dpi=200, bbox_inches="tight", facecolor="white")
    fig.savefig(FIG_452_PDF, format="pdf", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def run():
    export_451()
    export_452()
    out_ovr = {}
    _ensure_bfs_csv()
    for campaign in _campaigns_in_bfs():
        base, llm = _read_undirected_pair(campaign)
        if base and llm:
            out_ovr[campaign] = (1.0 - sum(llm) / sum(base)) * 100.0 if sum(base) else 0.0
    return OUT_LAYERS, FIG_451_BARS, OUT_452, FIG_452, out_ovr


if __name__ == "__main__":
    a, b, c, d, ovr_dict = run()
    print("451", a, b, ovr_dict, flush=True)
    print("452", c, d, flush=True)
