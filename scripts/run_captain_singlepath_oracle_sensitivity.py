# -*- coding: utf-8 -*-
"""Captain-SinglePath 链起点 Oracle 敏感性：GT / 最远叶 / 随机。"""
from __future__ import annotations

import csv
import os
import random
import sys

import networkx as nx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")
os.environ.setdefault("DRY_RUN", "true")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    _campaign_time_allowed_nodes,
    captain_backward_edges,
    pre_filter_edge,
)

OUT = os.path.join(ROOT, "4.3", "results_captain_singlepath_oracle_sensitivity.csv")
RHO = 3000
SEED = 42


def _path_for_start_captain(G, gt_cam, captain_edges, chain_start):
    alert = gt_cam["alert_node"]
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
        w = 1.0 + 0.1 * indeg
        Gw.add_edge(u, v, weight=w)
    if chain_start not in Gw or alert not in Gw:
        return set()
    try:
        path = nx.shortest_path(Gw, chain_start, alert, weight="weight")
        return {(path[i], path[i + 1]) for i in range(len(path) - 1)}
    except nx.NetworkXNoPath:
        return set()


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


def _random_start(G, captain_edges, alert, rng):
    nodes = {u for u, v in captain_edges} | {v for u, v in captain_edges}
    nodes.discard(alert)
    cand = list(nodes)
    return rng.choice(cand) if cand else None


def main():
    random.seed(SEED)
    G, gt = build_provenance_graph(noise_ratio=RHO)
    modes = ["GT_Oracle", "Heuristic_Leaf", "Random_Start"]
    agg = {m: {"tp": 0, "fp": 0, "fn": 0} for m in modes}

    for cam in gt["campaigns"]:
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        starts = {
            "GT_Oracle": cam["attack_chain"][0].eid,
            "Heuristic_Leaf": _heuristic_start(G, cap, cam["alert_node"]),
            "Random_Start": _random_start(G, cap, cam["alert_node"], random),
        }
        for mode, st in starts.items():
            if not st:
                fn = len(cam["attack_edge_set"])
                agg[mode]["fn"] += fn
                continue
            out = _path_for_start_captain(G, gt_cam, cap, st)
            te = cam["attack_edge_set"]
            agg[mode]["tp"] += len(out & te)
            agg[mode]["fp"] += len(out - te)
            agg[mode]["fn"] += len(te - out)

    rows = []
    for mode in modes:
        tp, fp, fn = agg[mode]["tp"], agg[mode]["fp"], agg[mode]["fn"]
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) else 0.0
        rows.append(
            {
                "Oracle_Type": mode,
                "Precision": round(p, 4),
                "Recall": round(r, 4),
                "F1": round(f1, 4),
                "TP": tp,
                "FP": fp,
                "FN": fn,
            }
        )
        print(rows[-1])

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
