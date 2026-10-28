# -*- coding: utf-8 -*-
"""Captain-SinglePath + 启发式 chain_start（与 LLM-Trace heuristic API 公平对比）。"""
from __future__ import annotations

import csv
import os
import sys
import time

import networkx as nx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    _campaign_time_allowed_nodes,
    calc_metrics,
    captain_backward_edges,
    pre_filter_edge,
)

OUT = os.path.join(ROOT, "4.3", "results_captain_singlepath_heuristic.csv")
RHO = 3000


def _heuristic_start(captain_edges, alert):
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


def single_path_edges(G, captain_edges, chain_start, alert, gt_cam):
    allowed = _campaign_time_allowed_nodes(G, gt_cam, 3600.0)
    filtered = []
    for u, v in captain_edges:
        if u not in allowed or v not in allowed:
            continue
        if pre_filter_edge(G.nodes[u], G.nodes[v]):
            filtered.append((u, v))
    Gw = nx.DiGraph()
    for u, v in filtered:
        indeg = max(1, Gw.in_degree(v) if v in Gw else G.in_degree(v))
        Gw.add_edge(u, v, weight=1.0 + 0.1 * indeg)
    if chain_start not in Gw or alert not in Gw:
        return set()
    try:
        path = nx.shortest_path(Gw, chain_start, alert, weight="weight")
        return {(path[i], path[i + 1]) for i in range(len(path) - 1)}
    except nx.NetworkXNoPath:
        return set()


def main():
    G, gt = build_provenance_graph(noise_ratio=RHO)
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
        h_start = _heuristic_start(cap, cam["alert_node"])
        if not h_start:
            fn += len(cam["attack_edge_set"])
            continue
        out = single_path_edges(G, cap, h_start, cam["alert_node"], gt_cam)
        te = cam["attack_edge_set"]
        tp += len(out & te)
        fp += len(out - te)
        fn += len(te - out)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    ms = (time.time() - t0) * 1000
    row = {
        "System": "Captain-SinglePath-Heuristic",
        "Oracle": "Heuristic_Leaf",
        "Precision": round(p, 4),
        "Recall": round(r, 4),
        "F1": round(f1, 4),
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "Time_ms": round(ms, 2),
        "Note": "same oracle as results_oracle_heuristic_api.csv; no LLM",
    }
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        w.writeheader()
        w.writerow(row)
    print(row)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
