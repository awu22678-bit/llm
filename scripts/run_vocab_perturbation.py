# -*- coding: utf-8 -*-
"""词汇表扰动：图节点 action 改名，对比 RAG 桥接 vs 静态规则先验失效。"""
from __future__ import annotations

import copy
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
    _build_weighted_candidate,
    _campaign_time_allowed_nodes,
    captain_backward_edges,
    calc_metrics,
    edge_neg_log_weight,
    load_cache,
    pre_filter_edge,
    semantic_fingerprint_key,
    x_comp_hash,
)

OUT = os.path.join(ROOT, "4.3", "results_vocab_perturbation.csv")
RHO = 3000

ACTION_ALIAS = {
    "file_archive": "data_bundle",
    "file_transfer": "data_export",
    "permission_change": "priv_escalate",
}
REVERSE_ALIAS = {v: k for k, v in ACTION_ALIAS.items()}

ATTACK_LIKELY = frozenset(
    {"ssh_login", "proxy_connect", "db_query", "permission_change", "file_archive", "file_transfer"}
)
BENIGN_HUB = frozenset({"concurrent_session", "semantic_clone"})


def _apply_alias_graph(G: nx.DiGraph) -> nx.DiGraph:
    G2 = copy.deepcopy(G)
    for n in G2.nodes:
        act = str(G2.nodes[n].get("action", ""))
        if act in ACTION_ALIAS:
            G2.nodes[n]["action"] = ACTION_ALIAS[act]
    return G2


def _unmap_node(d: dict) -> dict:
    out = dict(d)
    act = str(out.get("action", ""))
    if act in REVERSE_ALIAS:
        out["action"] = REVERSE_ALIAS[act]
    return out


def _rule_path_edges(G, gt_cam, captain_edges):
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
        vd = G.nodes[v]
        act = str(vd.get("action", ""))
        indeg = max(1, Gw.in_degree(v) if v in Gw else G.in_degree(v))
        w = 1.0 + 0.1 * indeg
        if act in ATTACK_LIKELY:
            w *= 0.6
        elif act in BENIGN_HUB:
            w *= 2.5
        dst = str(vd.get("dst", ""))
        if dst.startswith("203.0.113.") or dst.startswith("198.51.100."):
            w *= 0.7
        Gw.add_edge(u, v, weight=w)
    if chain_start not in Gw or alert not in Gw:
        return set()
    try:
        path = nx.shortest_path(Gw, chain_start, alert, weight="weight")
        return {(path[i], path[i + 1]) for i in range(len(path) - 1)}
    except nx.NetworkXNoPath:
        return set()


def _llm_path_edges(G, gt_cam, captain_edges, cache, bridge_rag: bool):
    alert = gt_cam["alert_node"]
    chain_start = gt_cam["attack_chain"][0].eid
    allowed = _campaign_time_allowed_nodes(G, gt_cam, 3600.0)
    filtered = []
    for u, v in captain_edges:
        if u not in allowed or v not in allowed:
            continue
        if pre_filter_edge(G.nodes[u], G.nodes[v]):
            filtered.append((u, v))
    xch = x_comp_hash(True)
    fp_to_pairs = {}
    h_by_fp = {}
    for u, v in filtered:
        ud = dict(G.nodes[u])
        vd = dict(G.nodes[v])
        if bridge_rag:
            ud, vd = _unmap_node(ud), _unmap_node(vd)
        fpk = semantic_fingerprint_key(ud, vd, xch)
        fp_to_pairs.setdefault(fpk, []).append((u, v))
        if fpk not in h_by_fp:
            h_by_fp[fpk] = cache.get(fpk, 0.12)
    Gw = _build_weighted_candidate(fp_to_pairs, h_by_fp)
    if chain_start not in Gw or alert not in Gw:
        return set()
    try:
        path = nx.shortest_path(Gw, chain_start, alert, weight="weight")
        return {(path[i], path[i + 1]) for i in range(len(path) - 1)}
    except nx.NetworkXNoPath:
        return set()


def _eval_rows(G, gt, label, scorer):
    cache = load_cache()
    tp = fp = fn = 0
    for cam in gt["campaigns"]:
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        out = scorer(G, gt_cam, cap, cache)
        te = cam["attack_edge_set"]
        tp += len(out & te)
        fp += len(out - te)
        fn += len(te - out)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return {
        "Setting": label,
        "Precision": round(p, 4),
        "Recall": round(r, 4),
        "F1": round(f1, 4),
        "TP": tp,
        "FP": fp,
        "FN": fn,
    }


def main():
    print(f"[vocab] cache={CACHE_FILE}", flush=True)
    G, gt = build_provenance_graph(noise_ratio=RHO)
    G_alias = _apply_alias_graph(G)

    rows = [
        _eval_rows(
            G,
            gt,
            "Baseline (original vocab, LLM+cache)",
            lambda g, gc, cap, cache: _llm_path_edges(g, gc, cap, cache, bridge_rag=False),
        ),
        _eval_rows(
            G_alias,
            gt,
            "Aliased graph + Captain-Rule (no vocab update)",
            lambda g, gc, cap, cache: _rule_path_edges(g, gc, cap),
        ),
        _eval_rows(
            G_alias,
            gt,
            "Aliased graph + LLM + RAG alias bridge",
            lambda g, gc, cap, cache: _llm_path_edges(g, gc, cap, cache, bridge_rag=True),
        ),
        _eval_rows(
            G_alias,
            gt,
            "Aliased graph + LLM (no RAG bridge, cold cache keys)",
            lambda g, gc, cap, cache: _llm_path_edges(g, gc, cap, cache, bridge_rag=False),
        ),
    ]
    for row in rows:
        print(row, flush=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
