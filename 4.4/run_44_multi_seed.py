import os
import sys

sys.stdout.reconfigure(line_buffering=True)
_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(_ROOT)

SEEDS = [42, 43, 44]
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


def _parse_cids():
    s = os.getenv("MULTISEED_CIDS", "1,5,8").strip()
    return [int(x.strip()) for x in s.split(",") if x.strip().isdigit()]


def _run_seed(seed, cids):
    gd.SEED = seed
    np.random.seed(seed)
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()
    rows = []
    for cid in cids:
        cam = next(c for c in gt["campaigns"] if c["campaign_id"] == cid)
        gt_cam = {
            "attack_chain": cam["attack_chain"],
            "alert_node": cam["alert_node"],
            "attack_edge_set": cam["attack_edge_set"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        for enable_rag in (True, False):
            _, p, r, f1, tp, fp, fn, _ = engine_llm_trace(
                G, gt_cam, cap, cache,
                enable_rag=enable_rag, semantic_pruning=True)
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
    cids = _parse_cids()
    print("=== 4.4.1 multiseed seeds=%s cids=%s rho=%d ===" % (SEEDS, cids, RHO), flush=True)
    detail = []
    for seed in SEEDS:
        detail.extend(_run_seed(seed, cids))
    df = pd.DataFrame(detail)
    summary = (
        df.groupby(["Campaign_ID", "Mode"], as_index=False)
        .agg(F1_mean=("F1", "mean"), F1_std=("F1", "std"),
             Precision_mean=("Precision", "mean"), Recall_mean=("Recall", "mean"))
    )
    summary["F1_std"] = summary["F1_std"].fillna(0.0)
    out = os.path.join(_ROOT, "results_441_multiseed_summary.csv")
    summary.to_csv(out, index=False, encoding="utf-8")
    print("[OK] %s" % out, flush=True)
