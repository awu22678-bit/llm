"""Ground-truth-free single-path prediction for the camera-ready experiments.

This module is deliberately separate from metric computation.  It accepts an
explicit start protocol output and a clean observed graph, but no attack-chain
labels.  Existing 4.3/4.4 runners remain legacy artifacts and are not used to
produce camera-ready numbers.
"""

from __future__ import annotations

import sys
import time
import heapq
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import networkx as nx


REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "4.4"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from engine_llm_trace_44 import (  # noqa: E402
    BATCH_COARSE_NO,
    BATCH_SIZE,
    ICAUSAL_MAX_DT,
    _build_weighted_candidate,
    call_llm_batch_fingerprint,
    call_llm_single,
    assert_no_supervision_labels,
    filter_label_free_candidates,
    reset_llm_usage,
    semantic_fingerprint_key,
    x_comp_hash,
)


Edge = Tuple[str, str]
COST_TIE_TOLERANCE = 1e-12
OBSERVABLE_NODE_FIELDS = ("user", "action", "command", "src", "dst")


def observable_node_key(graph: nx.DiGraph, node: str) -> tuple:
    """Stable tie key using observed event fields, never supervision labels."""
    data = graph.nodes[node]
    timestamp = float(data.get("timestamp", 0.0))
    if not math.isfinite(timestamp):
        raise ValueError(f"node {node!r} has a non-finite timestamp")
    return (timestamp,) + tuple(str(data.get(field, "")) for field in OBSERVABLE_NODE_FIELDS)


def _node_order_key(graph: nx.DiGraph, node: str) -> tuple:
    # The ID is only a last-resort order for observationally identical events.
    return observable_node_key(graph, node) + (str(node),)


def _edge_order_key(graph: nx.DiGraph, edge: Edge) -> tuple:
    u_id, v_id = edge
    return (_node_order_key(graph, u_id), _node_order_key(graph, v_id))


def deterministic_shortest_path(
    graph: nx.DiGraph,
    source: str,
    target: str,
    *,
    weight: str = "weight",
    tie_tolerance: float = COST_TIE_TOLERANCE,
    tie_graph: nx.DiGraph | None = None,
) -> List[str]:
    """Dijkstra with an explicit observable-event tie-break.

    NetworkX legitimately leaves equal-cost predecessor choice dependent on
    insertion order.  Here equal costs are resolved by the sequence of
    observable event keys.  Node IDs are used only when two events are
    observationally identical, a case in which no label-free method can
    distinguish them.
    """
    if source not in graph or target not in graph:
        raise nx.NodeNotFound(f"missing endpoint: source={source!r}, target={target!r}")
    key_graph = tie_graph if tie_graph is not None else graph
    if source not in key_graph or target not in key_graph:
        raise nx.NodeNotFound("tie_graph is missing a path endpoint")
    if not math.isfinite(float(tie_tolerance)) or tie_tolerance < 0:
        raise ValueError("tie_tolerance must be finite and non-negative")

    source_observed = (observable_node_key(key_graph, source),)
    source_ids = (str(source),)
    source_state = (0.0, source_observed, source_ids)
    best = {source: source_state}
    queue = [(0.0, source_observed, source_ids, source)]

    while queue:
        cost, observed_path, id_path, node = heapq.heappop(queue)
        if best.get(node) != (cost, observed_path, id_path):
            continue
        if node == target:
            return list(id_path)

        for successor in sorted(
            graph.successors(node),
            key=lambda n: _node_order_key(key_graph, n),
        ):
            edge_weight = float(graph.edges[node, successor].get(weight, 1.0))
            if not math.isfinite(edge_weight) or edge_weight < 0:
                raise ValueError(
                    f"edge {(node, successor)!r} has invalid non-negative weight "
                    f"{edge_weight!r}"
                )
            next_cost = cost + edge_weight
            next_observed = observed_path + (observable_node_key(key_graph, successor),)
            next_ids = id_path + (str(successor),)
            old = best.get(successor)
            is_better = old is None
            if old is not None:
                old_cost, old_observed, old_ids = old
                if next_cost < old_cost - tie_tolerance:
                    is_better = True
                elif abs(next_cost - old_cost) <= tie_tolerance:
                    is_better = (next_observed, next_ids) < (old_observed, old_ids)
            if is_better:
                state = (next_cost, next_observed, next_ids)
                best[successor] = state
                heapq.heappush(queue, (next_cost, next_observed, next_ids, successor))

    raise nx.NetworkXNoPath(f"no path from {source!r} to {target!r}")


@dataclass(frozen=True)
class TracePrediction:
    """Prediction output with diagnostics, but without evaluation labels."""

    edges: frozenset[Edge]
    path_nodes: Tuple[str, ...]
    filtered_edges: Tuple[Edge, ...]
    candidate_count: int
    window_drop: int
    causal_drop: int
    fingerprint_count: int
    cache_hit_rate: float
    api_calls: int
    refined_fingerprints: int
    elapsed_ms: float


class MissingSemanticScoresError(RuntimeError):
    """Raised when an offline run lacks a required frozen edge score."""


def predict_single_path(
    graph: nx.DiGraph,
    alert_node: str,
    start_node: str,
    candidate_edges: Iterable[Edge],
    score_table: Dict[str, float],
    *,
    enable_policy_context: bool = True,
    semantic_ranking: bool = True,
    lookback_seconds: float = ICAUSAL_MAX_DT,
    allow_model_calls: bool = False,
    preselected_edges: Iterable[Edge] | None = None,
) -> TracePrediction:
    """Return one predicted path without accepting or reading ground truth.

    ``score_table`` is mutated only when uncached fingerprints require a model
    call.  The canonical offline runner will instead require a complete frozen
    score table, so its expected API-call count is zero.
    """
    started = time.perf_counter()
    reset_llm_usage()
    if start_node not in graph:
        raise ValueError(f"start_node is absent from graph: {start_node!r}")
    if alert_node not in graph:
        raise ValueError(f"alert_node is absent from graph: {alert_node!r}")

    candidate_set = set(candidate_edges)
    if preselected_edges is None:
        filtered_raw, window_drop, causal_drop = filter_label_free_candidates(
            graph,
            candidate_set,
            alert_node,
            lookback_seconds,
        )
    else:
        # Factorial candidate-scope experiments must be able to hold the
        # semantic scorer fixed while varying the upstream candidate set.
        # This branch is intentionally explicit and does not re-run I_causal;
        # it still validates the graph and the exact supplied edge set.
        assert_no_supervision_labels(graph)
        selected_set = set(preselected_edges)
        if not selected_set.issubset(candidate_set):
            raise ValueError("preselected_edges must be a subset of candidate_edges")
        for u_id, v_id in selected_set:
            if u_id not in graph or v_id not in graph or not graph.has_edge(u_id, v_id):
                raise ValueError(f"preselected edge is absent from graph: {(u_id, v_id)!r}")
        filtered_raw = list(selected_set)
        window_drop = 0
        causal_drop = 0
    filtered = sorted(filtered_raw, key=lambda edge: _edge_order_key(graph, edge))
    if not semantic_ranking:
        return TracePrediction(
            edges=frozenset(filtered),
            path_nodes=tuple(),
            filtered_edges=tuple(filtered),
            candidate_count=len(candidate_set),
            window_drop=window_drop,
            causal_drop=causal_drop,
            fingerprint_count=0,
            cache_hit_rate=0.0,
            api_calls=0,
            refined_fingerprints=0,
            elapsed_ms=(time.perf_counter() - started) * 1000.0,
        )

    policy_hash = x_comp_hash(enable_policy_context)
    fingerprint_pairs: Dict[str, List[Edge]] = {}
    for u_id, v_id in filtered:
        fingerprint = semantic_fingerprint_key(
            graph.nodes[u_id],
            graph.nodes[v_id],
            policy_hash,
        )
        fingerprint_pairs.setdefault(fingerprint, []).append((u_id, v_id))

    for pairs in fingerprint_pairs.values():
        pairs.sort(key=lambda edge: _edge_order_key(graph, edge))
    fingerprints = sorted(fingerprint_pairs)
    hits = sum(fingerprint in score_table for fingerprint in fingerprints)
    scores = {
        fingerprint: score_table[fingerprint]
        for fingerprint in fingerprints
        if fingerprint in score_table
    }
    uncached = [fingerprint for fingerprint in fingerprints if fingerprint not in score_table]
    uncached_set = set(uncached)
    api_calls = 0
    if uncached and not allow_model_calls:
        raise MissingSemanticScoresError(
            f"offline score table is missing {len(uncached)} of "
            f"{len(fingerprints)} required fingerprints"
        )

    for offset in range(0, len(uncached), BATCH_SIZE):
        chunk = uncached[offset: offset + BATCH_SIZE]
        items = []
        for fingerprint in chunk:
            u_id, v_id = fingerprint_pairs[fingerprint][0]
            items.append(
                (fingerprint, dict(graph.nodes[u_id]), dict(graph.nodes[v_id]))
            )
        coarse = call_llm_batch_fingerprint(
            items,
            enable_rag=enable_policy_context,
        )
        for fingerprint in chunk:
            scores[fingerprint] = coarse.get(fingerprint, BATCH_COARSE_NO)
        api_calls += 1

    weighted = _build_weighted_candidate(fingerprint_pairs, scores)
    coarse_path: List[str] = []
    if start_node in weighted and alert_node in weighted:
        try:
            coarse_path = deterministic_shortest_path(
                weighted,
                start_node,
                alert_node,
                weight="weight",
                tie_graph=graph,
            )
        except nx.NetworkXNoPath:
            pass

    path_fingerprints = {
        semantic_fingerprint_key(
            graph.nodes[coarse_path[index]],
            graph.nodes[coarse_path[index + 1]],
            policy_hash,
        )
        for index in range(max(0, len(coarse_path) - 1))
    }
    refined = 0
    for fingerprint in sorted(path_fingerprints & uncached_set):
        u_id, v_id = fingerprint_pairs[fingerprint][0]
        scores[fingerprint] = call_llm_single(
            dict(graph.nodes[u_id]),
            dict(graph.nodes[v_id]),
            score_table,
            cache_key=fingerprint,
            skip_cache_read=True,
            enable_rag=enable_policy_context,
        )
        score_table[fingerprint] = scores[fingerprint]
        refined += 1
        api_calls += 1
    for fingerprint in sorted(uncached_set - path_fingerprints):
        score_table[fingerprint] = scores[fingerprint]

    weighted = _build_weighted_candidate(fingerprint_pairs, scores)
    final_path: List[str] = []
    if start_node in weighted and alert_node in weighted:
        try:
            final_path = deterministic_shortest_path(
                weighted,
                start_node,
                alert_node,
                weight="weight",
                tie_graph=graph,
            )
        except nx.NetworkXNoPath:
            pass
    edges = frozenset(
        (final_path[index], final_path[index + 1])
        for index in range(max(0, len(final_path) - 1))
    )
    return TracePrediction(
        edges=edges,
        path_nodes=tuple(final_path),
        filtered_edges=tuple(filtered),
        candidate_count=len(candidate_set),
        window_drop=window_drop,
        causal_drop=causal_drop,
        fingerprint_count=len(fingerprints),
        cache_hit_rate=hits / len(fingerprints) if fingerprints else 0.0,
        api_calls=api_calls,
        refined_fingerprints=refined,
        elapsed_ms=(time.perf_counter() - started) * 1000.0,
    )
