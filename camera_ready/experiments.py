"""Offline synthetic experiments on a fixed, preconstructed event graph."""

from __future__ import annotations

import math
import random
from statistics import mean
from typing import Callable, Iterable, Mapping, Sequence

import networkx as nx

from camera_ready.canonical_prediction import (
    Edge,
    deterministic_shortest_path,
    observable_node_key,
    predict_single_path,
)
from camera_ready.evaluation import EdgeMetrics, evaluate_edges
from engine_llm_trace_44 import (
    captain_backward_edges,
    filter_label_free_candidates,
    semantic_fingerprint_key,
    strip_supervision_labels,
    x_comp_hash,
)
from generate_dataset import build_provenance_graph


ATTACK_LIKELY_ACTIONS = frozenset(
    {
        "ssh_login",
        "proxy_connect",
        "db_query",
        "permission_change",
        "file_archive",
        "file_transfer",
    }
)
BENIGN_HUB_ACTIONS = frozenset({"concurrent_session", "semantic_clone"})


def _edge_key(graph: nx.DiGraph, edge: Edge) -> tuple:
    u_id, v_id = edge
    return (
        observable_node_key(graph, u_id),
        observable_node_key(graph, v_id),
        str(u_id),
        str(v_id),
    )


def _path_from_edge_weights(
    observed_graph: nx.DiGraph,
    filtered_edges: Iterable[Edge],
    start_node: str,
    alert_node: str,
    weight_for_edge: Callable[[str, str], float],
) -> tuple[tuple[str, ...], frozenset[Edge]]:
    weighted = nx.DiGraph()
    for u_id, v_id in sorted(set(filtered_edges), key=lambda edge: _edge_key(observed_graph, edge)):
        weight = float(weight_for_edge(u_id, v_id))
        if not math.isfinite(weight) or weight < 0:
            raise ValueError(f"invalid baseline weight for {(u_id, v_id)!r}: {weight!r}")
        weighted.add_edge(u_id, v_id, weight=weight)
    try:
        path = deterministic_shortest_path(
            weighted,
            start_node,
            alert_node,
            weight="weight",
            tie_graph=observed_graph,
        )
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        path = []
    edges = frozenset(
        (path[index], path[index + 1])
        for index in range(max(0, len(path) - 1))
    )
    return tuple(path), edges


def uniform_path(
    graph: nx.DiGraph,
    filtered_edges: Iterable[Edge],
    start_node: str,
    alert_node: str,
) -> tuple[tuple[str, ...], frozenset[Edge]]:
    return _path_from_edge_weights(
        graph,
        filtered_edges,
        start_node,
        alert_node,
        lambda _u, _v: 1.0,
    )


def topology_path(
    graph: nx.DiGraph,
    filtered_edges: Iterable[Edge],
    start_node: str,
    alert_node: str,
) -> tuple[tuple[str, ...], frozenset[Edge]]:
    """Static hub-penalty baseline computed after full graph construction."""
    edges = sorted(set(filtered_edges), key=lambda edge: _edge_key(graph, edge))
    candidate_graph = nx.DiGraph()
    candidate_graph.add_edges_from(edges)
    indegrees = {node: candidate_graph.in_degree(node) for node in candidate_graph.nodes}
    return _path_from_edge_weights(
        graph,
        edges,
        start_node,
        alert_node,
        lambda _u, v_id: 1.0 + 0.1 * max(1, indegrees[v_id]),
    )


def event_type_ip_rule_path(
    graph: nx.DiGraph,
    filtered_edges: Iterable[Edge],
    start_node: str,
    alert_node: str,
) -> tuple[tuple[str, ...], frozenset[Edge]]:
    """Existing event-type/IP heuristic, made deterministic and label-free."""
    edges = sorted(set(filtered_edges), key=lambda edge: _edge_key(graph, edge))
    candidate_graph = nx.DiGraph()
    candidate_graph.add_edges_from(edges)
    indegrees = {node: candidate_graph.in_degree(node) for node in candidate_graph.nodes}

    def rule_weight(_u_id: str, v_id: str) -> float:
        data = graph.nodes[v_id]
        weight = 1.0 + 0.1 * max(1, indegrees[v_id])
        action = str(data.get("action", ""))
        if action in ATTACK_LIKELY_ACTIONS:
            weight *= 0.6
        elif action in BENIGN_HUB_ACTIONS:
            weight *= 2.5
        destination = str(data.get("dst", ""))
        if destination.startswith("203.0.113.") or destination.startswith("198.51.100."):
            weight *= 0.7
        return weight

    return _path_from_edge_weights(
        graph,
        edges,
        start_node,
        alert_node,
        rule_weight,
    )


def _metric_dict(metrics: EdgeMetrics, path_nodes: Sequence[str], truth: set[Edge]) -> dict:
    record = metrics.to_dict()
    record.update(
        {
            "path_nodes": list(path_nodes),
            "path_edges": max(0, len(path_nodes) - 1),
            "exact_match": set(zip(path_nodes, path_nodes[1:])) == truth,
        }
    )
    return record


def _aggregate(records: Sequence[dict]) -> dict:
    tp = sum(record["tp"] for record in records)
    fp = sum(record["fp"] for record in records)
    fn = sum(record["fn"] for record in records)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision_micro": precision,
        "recall_micro": recall,
        "f1_micro": f1,
        "f1_campaign_mean": mean(record["f1"] for record in records),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "exact_match_count": sum(bool(record["exact_match"]) for record in records),
        "campaign_count": len(records),
    }


def _percentile(values: Sequence[float], probability: float) -> float:
    ordered = sorted(float(value) for value in values)
    if not ordered:
        raise ValueError("cannot take percentile of an empty sequence")
    position = probability * (len(ordered) - 1)
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def campaign_bootstrap_interval(
    f1_values: Sequence[float],
    *,
    seed: int = 20260908,
    resamples: int = 5000,
) -> dict:
    rng = random.Random(seed)
    n_values = len(f1_values)
    if n_values == 0 or resamples <= 0:
        raise ValueError("bootstrap requires values and positive resamples")
    means = [
        mean(f1_values[rng.randrange(n_values)] for _ in range(n_values))
        for _ in range(resamples)
    ]
    return {
        "method": "campaign-percentile-bootstrap",
        "seed": seed,
        "resamples": resamples,
        "lower_95": _percentile(means, 0.025),
        "upper_95": _percentile(means, 0.975),
    }


def _shuffle_required_scores(
    required_fingerprints: Sequence[str],
    source_scores: Mapping[str, float],
    *,
    seed: int,
) -> dict[str, float]:
    fingerprints = sorted(required_fingerprints)
    values = [float(source_scores[fingerprint]) for fingerprint in fingerprints]
    random.Random(seed).shuffle(values)
    return dict(zip(fingerprints, values))


def run_oracle_start_synthetic(
    score_table: Mapping[str, float],
    *,
    noise_ratio: int = 3000,
    lookback_seconds: float = 3600.0,
    shuffle_trials: int = 100,
    shuffle_seed: int = 42000,
) -> dict:
    """Run the fixed-graph, oracle-start upper-bound experiment fully offline."""
    labelled_graph, annotations = build_provenance_graph(
        noise_ratio=noise_ratio,
        write_raw_logs=False,
    )
    graph = strip_supervision_labels(labelled_graph)
    policy_hash = x_comp_hash(True)
    method_records = {
        "Uniform": [],
        "Topology-HubPenalty": [],
        "EventTypeIP-Rule": [],
        "LLM-FrozenScores": [],
    }
    campaign_contexts = []
    api_calls = 0

    for campaign in annotations["campaigns"]:
        campaign_id = int(campaign["campaign_id"])
        alert_node = str(campaign["alert_node"])
        start_node = str(campaign["chain_start"])
        truth = set(campaign["attack_edge_set"])
        candidates = captain_backward_edges(graph, alert_node)
        filtered, window_drop, causal_drop = filter_label_free_candidates(
            graph,
            candidates,
            alert_node,
            lookback_seconds,
        )
        required = sorted(
            {
                semantic_fingerprint_key(graph.nodes[u_id], graph.nodes[v_id], policy_hash)
                for u_id, v_id in filtered
            }
        )
        missing = [fingerprint for fingerprint in required if fingerprint not in score_table]
        if missing:
            raise KeyError(
                f"campaign {campaign_id} missing {len(missing)} frozen semantic scores"
            )

        uniform_nodes, uniform_edges = uniform_path(graph, filtered, start_node, alert_node)
        topology_nodes, topology_edges = topology_path(graph, filtered, start_node, alert_node)
        rule_nodes, rule_edges = event_type_ip_rule_path(graph, filtered, start_node, alert_node)
        llm_prediction = predict_single_path(
            graph,
            alert_node,
            start_node,
            candidates,
            dict(score_table),
            enable_policy_context=True,
            semantic_ranking=True,
            lookback_seconds=lookback_seconds,
            allow_model_calls=False,
        )
        api_calls += llm_prediction.api_calls
        outputs = {
            "Uniform": (uniform_nodes, uniform_edges),
            "Topology-HubPenalty": (topology_nodes, topology_edges),
            "EventTypeIP-Rule": (rule_nodes, rule_edges),
            "LLM-FrozenScores": (llm_prediction.path_nodes, llm_prediction.edges),
        }
        per_method = {}
        for method, (path_nodes, path_edges) in outputs.items():
            record = _metric_dict(evaluate_edges(path_edges, truth), path_nodes, truth)
            record["campaign_id"] = campaign_id
            method_records[method].append(record)
            per_method[method] = record
        campaign_contexts.append(
            {
                "campaign_id": campaign_id,
                "alert_node": alert_node,
                "start_node": start_node,
                "start_protocol": "oracle-upper-bound",
                "candidate_edges": len(candidates),
                "filtered_edges": len(filtered),
                "window_drop": window_drop,
                "causal_drop": causal_drop,
                "required_fingerprints": required,
                "truth_edges": sorted(truth),
                "methods": per_method,
            }
        )

    summary = {}
    for method, records in method_records.items():
        aggregate = _aggregate(records)
        aggregate["f1_campaign_bootstrap_95"] = campaign_bootstrap_interval(
            [record["f1"] for record in records]
        )
        summary[method] = aggregate

    shuffle_rows = []
    if shuffle_trials <= 0:
        raise ValueError("shuffle_trials must be positive")
    for trial in range(shuffle_trials):
        trial_records = []
        for context in campaign_contexts:
            campaign_id = context["campaign_id"]
            shuffled = _shuffle_required_scores(
                context["required_fingerprints"],
                score_table,
                seed=shuffle_seed + trial * 1009 + campaign_id,
            )
            prediction = predict_single_path(
                graph,
                context["alert_node"],
                context["start_node"],
                captain_backward_edges(graph, context["alert_node"]),
                shuffled,
                enable_policy_context=True,
                semantic_ranking=True,
                lookback_seconds=lookback_seconds,
                allow_model_calls=False,
            )
            api_calls += prediction.api_calls
            metrics = evaluate_edges(prediction.edges, set(context["truth_edges"]))
            trial_records.append(
                _metric_dict(metrics, prediction.path_nodes, set(context["truth_edges"]))
            )
        row = {"trial": trial, "seed": shuffle_seed + trial * 1009}
        row.update(_aggregate(trial_records))
        shuffle_rows.append(row)

    shuffle_f1 = [row["f1_micro"] for row in shuffle_rows]
    original_f1 = summary["LLM-FrozenScores"]["f1_micro"]
    trials_at_or_above = sum(value >= original_f1 for value in shuffle_f1)
    shuffle_summary = {
        "trials": shuffle_trials,
        "seed_scheme": "shuffle_seed + trial*1009 + campaign_id",
        "f1_micro_mean": mean(shuffle_f1),
        "f1_micro_lower_95": _percentile(shuffle_f1, 0.025),
        "f1_micro_upper_95": _percentile(shuffle_f1, 0.975),
        "original_f1_micro": original_f1,
        "delta_from_shuffle_mean": original_f1 - mean(shuffle_f1),
        "trials_at_or_above_original": trials_at_or_above,
        "empirical_one_sided_p_plus_one": (
            trials_at_or_above + 1
        ) / (shuffle_trials + 1),
    }

    comparator = "EventTypeIP-Rule"
    wins = ties = losses = 0
    for llm_record, baseline_record in zip(
        method_records["LLM-FrozenScores"],
        method_records[comparator],
    ):
        delta = llm_record["f1"] - baseline_record["f1"]
        if delta > 1e-12:
            wins += 1
        elif delta < -1e-12:
            losses += 1
        else:
            ties += 1

    return {
        "scope": "synthetic-preconstructed-event-graph",
        "start_protocol": "oracle-upper-bound",
        "noise_ratio": noise_ratio,
        "lookback_seconds": lookback_seconds,
        "campaigns": campaign_contexts,
        "summary": summary,
        "llm_vs_event_type_ip_rule": {
            "wins": wins,
            "ties": ties,
            "losses": losses,
        },
        "shuffle_summary": shuffle_summary,
        "shuffle_trials": shuffle_rows,
        "api_calls": api_calls,
        "graph": {
            "nodes": graph.number_of_nodes(),
            "edges": graph.number_of_edges(),
        },
    }
