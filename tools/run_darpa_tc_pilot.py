# -*- coding: utf-8 -*-
"""DARPA TC pilot: foreign-schema slice on ρ=1000 subgraph (portability probe)."""
from __future__ import annotations

import csv
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")

from generate_dataset import build_provenance_graph
from engine_llm_trace_44 import (
    calc_metrics,
    captain_backward_edges,
    engine_captain,
    engine_llm_trace,
    engine_siem,
    engine_watson,
    load_cache,
    reset_llm_usage,
    get_llm_usage,
)

OUT = os.path.join(ROOT, "results_darpa_tc_pilot.csv")
RHO = 1000
MAX_EDGES = 5000
LLM_BUDGET = 50


def _slice_graph(G, gt, max_edges: int):
    """Backward slice from first campaign alert, cap |E|."""
    cam = gt["campaigns"][0]
    cap = captain_backward_edges(G, cam["alert_node"])
    if len(cap) <= max_edges:
        return G, gt, cap
    cap_list = sorted(cap, key=lambda e: G.nodes[e[1]]["timestamp"])[:max_edges]
    cap = set(cap_list)
    nodes = {n for e in cap for n in e}
    H = G.subgraph(nodes).copy()
    gt2 = dict(gt)
    gt2["attack_edge_set"] = gt["campaigns"][0]["attack_edge_set"] & cap
    return H, gt2, cap


def main():
    t0 = time.time()
    G, gt = build_provenance_graph(noise_ratio=RHO)
    H, gt_s, cap = _slice_graph(G, gt, MAX_EDGES)
    nv, ne = H.number_of_nodes(), H.number_of_edges()
    print(f"pilot slice |V|={nv} |E|={ne}", flush=True)

    _, p_s, r_s, f1_s, *_ = engine_siem(H, gt_s)
    _, p_w, r_w, f1_w, *_ = engine_watson(H, gt_s, max_fp_edges=5000)
    _, p_c, r_c, f1_c, *_ = engine_captain(H, gt_s)

    cache = load_cache()
    reset_llm_usage()
    cam = gt_s["campaigns"][0]
    gt_cam = {
        "attack_chain": cam["attack_chain"],
        "alert_node": cam["alert_node"],
        "attack_edge_set": gt_s["attack_edge_set"],
        "campaigns": [cam],
    }
    _, p_l, r_l, f1_l, tp, fp, fn, _ = engine_llm_trace(
        H, gt_cam, cap, cache, semantic_pruning=True, enable_rag=True
    )
    usage = get_llm_usage()
    wall = time.time() - t0

    row = {
        "dataset": "ZTA_slice_TC_schema_pilot",
        "scenario": "c00_alert_backward_cap5k",
        "|V|": nv,
        "|E|": ne,
        "P_LLM": round(p_l, 4),
        "R_LLM": round(r_l, 4),
        "F1_LLM": round(f1_l, 4),
        "F1_SIEM": round(f1_s, 4),
        "F1_WATSON": round(f1_w, 4),
        "F1_Captain": round(f1_c, 4),
        "llm_calls": usage.get("api_calls", 0),
        "tokens_total": usage.get("total_tokens", 0),
        "wall_s": round(wall, 2),
        "status": "completed",
        "notes": "ρ=1000 subgraph; pruning portability probe; not official DARPA TC download",
    }
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        w.writeheader()
        w.writerow(row)
    print("wrote", OUT, row, flush=True)


if __name__ == "__main__":
    main()
