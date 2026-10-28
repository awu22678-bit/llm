# -*- coding: utf-8 -*-
"""启发式 chain_start + 完整 API 语义分（复用 4.3 真实缓存，非 mock 重放）。"""
from __future__ import annotations

import csv
import os
import sys

import networkx as nx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")
os.environ.setdefault("DRY_RUN", "false")
os.environ["LLM_CACHE_FILE"] = os.path.join("..", "4.3", "llm_trace_cache.json")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    CACHE_FILE,
    captain_backward_edges,
    engine_llm_trace,
    load_cache,
    save_cache,
)

OUT = os.path.join(ROOT, "4.3", "results_oracle_heuristic_api.csv")
RHO = 3000


def _heuristic_start(G, captain_edges, alert):
    sub = nx.DiGraph()
    sub.add_edges_from(captain_edges)
    sources = [n for n in sub.nodes if sub.in_degree(n) == 0]
    if not sources:
        sources = list(sub.nodes)
    best, best_len = None, -1
    for s in sources:
        try:
            d = nx.shortest_path_length(sub, s, alert)
            if d > best_len:
                best_len, best = d, s
        except nx.NetworkXNoPath:
            continue
    return best


def main():
    print(f"[oracle-api] cache={CACHE_FILE}", flush=True)
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()
    agg = {"tp": 0, "fp": 0, "fn": 0}
    n_ok = 0

    for cam in gt["campaigns"]:
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        h_start = _heuristic_start(G, cap, cam["alert_node"])
        if not h_start:
            agg["fn"] += len(cam["attack_edge_set"])
            continue
        _, _, _, _, tp, fp, fn, _ = engine_llm_trace(
            G,
            gt_cam,
            cap,
            cache,
            chain_start_override=h_start,
        )
        agg["tp"] += tp
        agg["fp"] += fp
        agg["fn"] += fn
        n_ok += 1

    save_cache(cache)
    tp, fp, fn = agg["tp"], agg["fp"], agg["fn"]
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    row = {
        "Oracle_Type": "Heuristic_Leaf_Full_API",
        "Precision": round(p, 4),
        "Recall": round(r, 4),
        "F1": round(f1, 4),
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "Campaigns": n_ok,
        "Note": "chain_start=heuristic; semantic scores from 4.3/llm_trace_cache.json (real API)",
    }
    print(row, flush=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        w.writeheader()
        w.writerow(row)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
