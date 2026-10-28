# -*- coding: utf-8 -*-
"""Full-campaign multiseed (default: 20 campaigns × seeds 42–44)."""
import os
import sys

sys.stdout.reconfigure(line_buffering=True)
_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(_ROOT)

SEEDS = [int(x) for x in os.getenv("MULTISEED_SEEDS", "42,43,44").split(",") if x.strip().isdigit()]
RHO = int(os.getenv("RAG_ABLATION_RHO", "3000"))

import numpy as np
import pandas as pd

import generate_dataset as gd
from generate_dataset import build_provenance_graph
from engine_llm_trace_44 import (
    captain_backward_edges,
    engine_llm_trace,
    load_cache,
    save_cache,
)


def _parse_cids(n_campaigns: int):
    s = os.getenv("MULTISEED_CIDS", "ALL").strip().upper()
    if s == "ALL":
        return list(range(n_campaigns))
    return [int(x.strip()) for x in s.split(",") if x.strip().isdigit()]


def _run_seed(seed, cids, G, gt):
    cache = load_cache()
    rows = []
    for cid in cids:
        cam = next(c for c in gt["campaigns"] if c["campaign_id"] == cid)
        gt_cam = {
            "attack_chain": cam["attack_chain"],
            "alert_node": cam["alert_node"],
            "attack_edge_set": cam["attack_edge_set"],
            "campaigns": [cam],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        for enable_rag in (True, False):
            _, p, r, f1, tp, fp, fn, _ = engine_llm_trace(
                G, gt_cam, cap, cache, enable_rag=enable_rag, semantic_pruning=True
            )
            rows.append({
                "Seed": seed,
                "Campaign_ID": f"C_{cid:02d}",
                "Mode": "w/ RAG" if enable_rag else "w/o RAG",
                "F1": f1,
                "Precision": p,
                "Recall": r,
                "TP": tp,
                "FP": fp,
                "FN": fn,
            })
    save_cache(cache)
    return rows


if __name__ == "__main__":
    gd.SEED = 42
    np.random.seed(42)
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cids = _parse_cids(len(gt["campaigns"]))
    print("=== multiseed seeds=%s cids=%s rho=%d ===" % (SEEDS, cids, RHO), flush=True)
    detail = []
    for seed in SEEDS:
        gd.SEED = seed
        np.random.seed(seed)
        Gs, gts = build_provenance_graph(noise_ratio=RHO)
        detail.extend(_run_seed(seed, cids, Gs, gts))
    df = pd.DataFrame(detail)
    detail_path = os.path.join(_ROOT, "results_441_multiseed_detail.csv")
    df.to_csv(detail_path, index=False, encoding="utf-8-sig")
    summary = (
        df.groupby(["Campaign_ID", "Mode"], as_index=False)
        .agg(
            F1_mean=("F1", "mean"),
            F1_std=("F1", "std"),
            Precision_mean=("Precision", "mean"),
            Recall_mean=("Recall", "mean"),
        )
    )
    summary["F1_std"] = summary["F1_std"].fillna(0.0)
    macro = (
        df.groupby(["Seed", "Mode"], as_index=False)
        .agg(TP=("TP", "sum"), FP=("FP", "sum"), FN=("FN", "sum"))
    )
    for _, r in macro.iterrows():
        tp, fp, fn = int(r["TP"]), int(r["FP"]), int(r["FN"])
        p = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * p * rec / (p + rec) if (p + rec) else 0.0
        print(f"macro seed={r['Seed']} {r['Mode']} F1={f1:.4f}", flush=True)
    out = os.path.join(_ROOT, "results_441_multiseed_summary.csv")
    summary.to_csv(out, index=False, encoding="utf-8-sig")
    print("[OK]", detail_path, out, flush=True)
