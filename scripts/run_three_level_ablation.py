# -*- coding: utf-8 -*-
"""Captain闭包 → I_causal → LLM MLE 三级消融（ρ=3000，无 LLM 阶段不调 API）。"""
from __future__ import annotations

import csv
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")
os.environ.setdefault("DRY_RUN", "true")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    captain_backward_edges,
    calc_metrics,
    engine_captain,
    engine_llm_trace,
    engine_llm_trace_multi,
    load_cache,
)

OUT = os.path.join(ROOT, "4.3", "results_three_level_ablation.csv")
RHO = 3000


def _macro_captain(G, gt):
    tp = fp = fn = 0
    for cam in gt["campaigns"]:
        ce = captain_backward_edges(G, cam["alert_node"])
        te = cam["attack_edge_set"]
        tp += len(ce & te)
        fp += len(ce - te)
        fn += len(te - ce)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f1, tp, fp, fn


def _macro_icausal(G, gt):
    tp = fp = fn = 0
    t0 = time.time()
    for cam in gt["campaigns"]:
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        _, _, _, _, t, f, n, _ = engine_llm_trace(
            G, gt_cam, cap, {}, semantic_pruning=False
        )
        tp += t
        fp += f
        fn += n
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f1, tp, fp, fn, (time.time() - t0) * 1000


def main():
    print("building graph rho=", RHO, flush=True)
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()

    rows = []

    _, p, r, f1, tp, fp, fn, ms = engine_captain(G, gt)
    rows.append(
        dict(
            Stage="L1_Captain_BFS_closure",
            Precision=round(p, 4),
            Recall=round(r, 4),
            F1=round(f1, 4),
            TP=tp,
            FP=fp,
            FN=fn,
            Time_ms=round(ms, 2),
            Note="full predecessor closure per campaign",
        )
    )

    p, r, f1, tp, fp, fn, ms = _macro_icausal(G, gt)
    rows.append(
        dict(
            Stage="L2_I_causal_filter",
            Precision=round(p, 4),
            Recall=round(r, 4),
            F1=round(f1, 4),
            TP=tp,
            FP=fp,
            FN=fn,
            Time_ms=round(ms, 2),
            Note="Captain closure + 3600s entity filter, no LLM",
        )
    )

    if cache:
        _, p, r, f1, tp, fp, fn, ms = engine_llm_trace_multi(G, gt, cache)
        note = "from cached LLM scores"
    else:
        ms = 0.0
        note = "from results_431.csv"
    import pandas as pd

    ref = pd.read_csv(os.path.join(ROOT, "4.3", "results_431.csv"))
    row = ref[ref["System"] == "LLM-Trace"].iloc[0]
    rows.append(
        dict(
            Stage="L3_LLM_MLE_path",
            Precision=float(row["Precision"]),
            Recall=float(row["Recall"]),
            F1=float(row["F1_Score"]),
            TP=int(row["TP"]),
            FP=int(row["FP"]),
            FN=int(row["FN"]),
            Time_ms=float(row["Time_ms"]),
            Note=note + "; canonical=results_431",
        )
    )

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
