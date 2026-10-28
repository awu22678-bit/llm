# -*- coding: utf-8 -*-
"""
4.5.1  BFS 层上波前。Root=cXX_v1；无向层划分与 4.4.2 导出 GML 一致。
run_exp1_complexity_validation 中主文图仅导出 FIG_451_PAPER_CAMPAIGN（默认 C_08）；其余战役写入 CSV 供正文引用。
"""
import ast
import csv
import os
from collections import deque

import networkx as nx

_ROOT = os.path.dirname(os.path.abspath(__file__))
_BASE44 = os.path.join(_ROOT, "..", "4.4")
OUT = os.path.join(_ROOT, "results_451_bfs_frontier.csv")

GRAPH_JOBS = [
    ("C_08", "graph_wo_pruning_c08.graphml", "graph_w_pruning_c08.graphml", "c08_v1"),
    ("C_05", "graph_wo_pruning_c05.graphml", "graph_w_pruning_c05.graphml", "c05_v1"),
]


def bfs_layer_sizes_directed(G: nx.DiGraph, root: str) -> list:
    if root not in G:
        return []
    seen = {root}
    cur = [root]
    out = []
    while cur:
        out.append(len(cur))
        nxt = []
        for u in cur:
            for v in G.successors(u):
                if v not in seen:
                    seen.add(v)
                    nxt.append(v)
        cur = nxt
    return out


def bfs_layer_sizes_undirected(G: nx.DiGraph, root: str) -> list:
    G_u = G.to_undirected()
    if root not in G_u:
        return []
    dist = {root: 0}
    q = deque([root])
    while q:
        u = q.popleft()
        for v in G_u.neighbors(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    m = max(dist.values()) if dist else 0
    layer = [0] * (m + 1)
    for d in dist.values():
        layer[d] += 1
    return layer


def k_ratios(layers: list) -> list:
    r = []
    for i in range(1, len(layers)):
        a, b = layers[i - 1], layers[i]
        r.append(b / a if a else float("inf"))
    return r


def run():
    rows = []
    for campaign, wo_name, w_name, root in GRAPH_JOBS:
        for label_tag, rel in (("w/o_Pruning_wo", wo_name), ("w/Pruning_w", w_name)):
            path = os.path.join(_BASE44, rel)
            if not os.path.isfile(path):
                print("[skip]", campaign, rel, flush=True)
                continue
            G = nx.read_graphml(path)
            ld = bfs_layer_sizes_directed(G, root)
            lu = bfs_layer_sizes_undirected(G, root)
            n_v, m_e = G.number_of_nodes(), G.number_of_edges()
            for mode, arr in (("Forward_BFS_Directed", ld), ("Undirected_Physical_Tree", lu)):
                rows.append(
                    {
                        "campaign": campaign,
                        "graph": label_tag,
                        "BFS_mode": mode,
                        "n_nodes": n_v,
                        "n_edges": m_e,
                        "root": root,
                        "num_layers": len(arr),
                        "layer_count_json": repr(arr),
                        "layer_k_json": repr(k_ratios(arr)),
                    }
                )
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        if rows:
            w = csv.DictWriter(
                f,
                fieldnames=[
                    "campaign",
                    "graph",
                    "BFS_mode",
                    "n_nodes",
                    "n_edges",
                    "root",
                    "num_layers",
                    "layer_count_json",
                    "layer_k_json",
                ],
            )
            w.writeheader()
            w.writerows(rows)
    print("[OK]", OUT, "rows", len(rows), flush=True)
    for r in rows:
        if r["BFS_mode"] == "Undirected_Physical_Tree":
            print(" ", r["campaign"], r["graph"], r["layer_count_json"], flush=True)


if __name__ == "__main__":
    run()
