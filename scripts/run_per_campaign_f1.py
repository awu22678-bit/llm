# -*- coding: utf-8 -*-
"""逐战役 LLM-Trace F1（GT chain_start，ρ=3000，DRY_RUN 缓存）。"""
from __future__ import annotations

import csv
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")
os.environ.setdefault("DRY_RUN", "true")
os.environ["LLM_CACHE_FILE"] = os.path.join("..", "4.3", "llm_trace_cache.json")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    captain_backward_edges,
    engine_llm_trace,
    load_cache,
)

OUT = os.path.join(ROOT, "4.3", "results_per_campaign_f1.csv")
RHO = 3000


def main():
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()
    rows = []
    for cam in gt["campaigns"]:
        cid = cam["campaign_id"]
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        _, p, r, f1, tp, fp, fn, _ = engine_llm_trace(G, gt_cam, cap, cache)
        rows.append(
            {
                "Campaign": cid,
                "Precision": round(p, 4),
                "Recall": round(r, 4),
                "F1": round(f1, 4),
                "TP": tp,
                "FP": fp,
                "FN": fn,
            }
        )
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT, "rows", len(rows))


if __name__ == "__main__":
    main()
