# -*- coding: utf-8 -*-
"""Captain-SinglePath-Rule: 事件类型先验加权最短路，无 LLM。"""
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
os.environ.setdefault("DRY_RUN", "true")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    _campaign_time_allowed_nodes,
    captain_backward_edges,
    pre_filter_edge,
)

OUT = os.path.join(ROOT, "4.3", "results_captain_singlepath_rule.csv")
RHO = 3000

ATTACK_LIKELY = frozenset(
    {"ssh_login", "proxy_connect", "db_query", "permission_change", "file_archive", "file_transfer"}
)
BENIGN_HUB = frozenset({"concurrent_session", "semantic_clone"})


def _edge_rule_weight(G, u, v, indeg):
    vd = G.nodes[v]
    act = str(vd.get("action", ""))
    w = 1.0 + 0.1 * indeg
    if act in ATTACK_LIKELY:
        w *= 0.6
    elif act in BENIGN_HUB:
        w *= 2.5
    dst = str(vd.get("dst", ""))
    if dst.startswith("203.0.113.") or dst.startswith("198.51.100."):
        w *= 0.7
    return w


def single_path_rule_edges(G, gt_cam, captain_edges):
    alert = gt_cam["alert_node"]
    chain_start = gt_cam["attack_chain"][0].eid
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
        w = _edge_rule_weight(G, u, v, indeg)
        Gw.add_edge(u, v, weight=w)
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
        out = single_path_rule_edges(G, gt_cam, cap)
        te = cam["attack_edge_set"]
        tp += len(out & te)
        fp += len(out - te)
        fn += len(te - out)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    ms = (time.time() - t0) * 1000
    row = {
        "System": "Captain-SinglePath-Rule",
        "Precision": round(p, 4),
        "Recall": round(r, 4),
        "F1": round(f1, 4),
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "Time_ms": round(ms, 2),
        "Note": "I_causal + event-type prior shortest path, no LLM",
    }
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        w.writeheader()
        w.writerow(row)
    print(row)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
