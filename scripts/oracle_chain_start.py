# -*- coding: utf-8 -*-
from __future__ import annotations

import networkx as nx

WEAK_LOT_START_ACTIONS = frozenset({"ssh_login", "proxy_connect", "permission_change"})
HUB_SUFFIXES = ("_v2", "_v3", "_v4")
DEFAULT_ALPHA, DEFAULT_BETA, DEFAULT_GAMMA = 0.5, 0.3, 0.2


def _hub_penalty(G, node: str, *, use_suffix: bool = True) -> float:
    if use_suffix and any(node.endswith(h) for h in HUB_SUFFIXES):
        return 0.0
    return 1.0 / (1.0 + G.in_degree(node))


def _sources_subgraph(captain_edges, alert):
    sub = nx.DiGraph()
    sub.add_edges_from(captain_edges)
    sources = [n for n in sub.nodes if sub.in_degree(n) == 0]
    if not sources:
        sources = list(sub.nodes)
    return sub, sources


def _minmax(values: dict[str, float]) -> dict[str, float]:
    if not values:
        return {}
    lo, hi = min(values.values()), max(values.values())
    if hi == lo:
        return {k: 1.0 for k in values}
    return {k: (v - lo) / (hi - lo) for k, v in values.items()}


def heuristic_longest_path_start(captain_edges, alert):
    sub, sources = _sources_subgraph(captain_edges, alert)
    best, best_len = None, -1
    for s in sources:
        try:
            d = nx.shortest_path_length(sub, s, alert)
            if d > best_len:
                best_len, best = d, s
        except nx.NetworkXNoPath:
            continue
    return best


def ueba_1hop_start(G, captain_edges, alert):
    preds = [u for u, v in captain_edges if v == alert]
    if not preds:
        return None
    if len(preds) == 1:
        return preds[0]

    def rank(u):
        atk = 1 if G.has_edge(u, alert) and G.edges[u, alert].get("is_attack") else 0
        ts = float(G.nodes[u].get("timestamp", 0.0))
        return (atk, -ts, u)

    return max(preds, key=rank)


def infer_chain_start(
    G,
    captain_edges,
    alert,
    *,
    alpha: float = DEFAULT_ALPHA,
    beta: float = DEFAULT_BETA,
    gamma: float = DEFAULT_GAMMA,
    use_suffix_hub: bool = True,
):
    sub, sources = _sources_subgraph(captain_edges, alert)
    depths: dict[str, int] = {}
    for s in sources:
        try:
            depths[s] = nx.shortest_path_length(sub, s, alert)
        except nx.NetworkXNoPath:
            depths[s] = -1
    valid = [s for s in sources if depths[s] >= 0]
    if not valid:
        return None

    norm_depth = _minmax({s: float(depths[s]) for s in valid})
    hub_raw = {s: _hub_penalty(G, s, use_suffix=use_suffix_hub) for s in valid}
    norm_hub = _minmax(hub_raw)
    rule_raw = {
        s: 1.0 if G.nodes[s].get("action", "") in WEAK_LOT_START_ACTIONS else 0.0 for s in valid
    }

    def score(s):
        return (
            alpha * norm_depth[s]
            + beta * norm_hub[s]
            + gamma * rule_raw[s]
        )

    return max(
        valid,
        key=lambda s: (
            score(s),
            depths[s],
            norm_hub[s],
            rule_raw[s],
            -float(G.nodes[s].get("timestamp", 0.0)),
            s,
        ),
    )
