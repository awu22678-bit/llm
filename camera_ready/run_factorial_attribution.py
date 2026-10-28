"""Reviewer 1.3 factorial: upstream candidate scope x semantic ranking.

The experiment is deliberately offline.  It uses only a frozen binary score
table derived from the legacy cache after a 100% full-closure coverage gate;
missing fingerprints fail closed.  Ground-truth annotations are loaded only
by the evaluator after label-free prediction has completed.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import random
import sys
from pathlib import Path
from statistics import mean

import networkx as nx

from camera_ready.artifacts import ImmutableRun, canonical_json_bytes, sha256_bytes, sha256_file
from camera_ready.canonical_prediction import predict_single_path
from camera_ready.canonical_prediction import deterministic_shortest_path
from camera_ready.evaluation import evaluate_edges
from camera_ready.experiments import (
    campaign_bootstrap_interval,
    event_type_ip_rule_path,
    topology_path,
    uniform_path,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "4.4"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from engine_llm_trace_44 import (  # noqa: E402
    BATCH_COARSE_NO,
    BATCH_COARSE_YES,
    _alert_time_allowed_nodes,
    captain_backward_edges,
    edge_neg_log_weight,
    filter_label_free_candidates,
    semantic_fingerprint_key,
    strip_supervision_labels,
    x_comp_hash,
)
from generate_dataset import build_provenance_graph  # noqa: E402


RUNS_ROOT = REPO_ROOT / "camera_ready" / "artifacts" / "runs"
DEFAULT_LEGACY = REPO_ROOT / "4.3" / "llm_trace_cache.json"


def _csv_text(rows: list[dict]) -> str:
    if not rows:
        return ""
    output = io.StringIO(newline="")
    fieldnames = list(rows[0])
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def _aggregate(records: list[dict]) -> dict:
    tp = sum(int(row["tp"]) for row in records)
    fp = sum(int(row["fp"]) for row in records)
    fn = sum(int(row["fn"]) for row in records)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision_micro": precision,
        "recall_micro": recall,
        "f1_micro": f1,
        "f1_campaign_mean": mean(float(row["f1"]) for row in records),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "exact_match_count": sum(bool(row["exact_match"]) for row in records),
        "campaign_count": len(records),
        "candidate_recall_micro": (
            sum(int(row["truth_edges_retained"]) for row in records)
            / sum(int(row["truth_edges"]) for row in records)
        ),
        "path_exists_count": sum(bool(row["scope_path_exists"]) for row in records),
    }


def _normalise_legacy(value: float, *, threshold: float = 0.5) -> float:
    probability = float(value)
    if not math.isfinite(probability) or not 0.0 <= probability <= 1.0:
        raise ValueError(f"legacy score outside [0,1]: {value!r}")
    return BATCH_COARSE_YES if probability >= threshold else BATCH_COARSE_NO


def _scope_edges(graph: nx.DiGraph, alert_node: str, lookback_seconds: float) -> dict[str, set[tuple[str, str]]]:
    c_e = captain_backward_edges(graph, alert_node)
    allowed_nodes = _alert_time_allowed_nodes(graph, alert_node, lookback_seconds)
    c_w = {edge for edge in c_e if edge[0] in allowed_nodes and edge[1] in allowed_nodes}
    c_i_list, _window_drop, _causal_drop = filter_label_free_candidates(
        graph, c_e, alert_node, lookback_seconds
    )
    return {"C_E": set(c_e), "C_W": c_w, "C_I": set(c_i_list)}


def _required_fingerprints(graph: nx.DiGraph, edges: set[tuple[str, str]], policy_hash: str) -> set[str]:
    return {
        semantic_fingerprint_key(graph.nodes[u_id], graph.nodes[v_id], policy_hash)
        for u_id, v_id in edges
    }


def _metric_record(
    *,
    scope: str,
    method: str,
    campaign_id: int,
    path_nodes: tuple[str, ...],
    path_edges: frozenset[tuple[str, str]],
    truth: set[tuple[str, str]],
    scope_edges: set[tuple[str, str]],
    scope_path_exists: bool,
) -> dict:
    metrics = evaluate_edges(path_edges, truth).to_dict()
    return {
        "scope": scope,
        "method": method,
        "campaign_id": campaign_id,
        "truth_edges": len(truth),
        "truth_edges_retained": len(truth & scope_edges),
        "candidate_recall": len(truth & scope_edges) / len(truth) if truth else 1.0,
        "scope_edges": len(scope_edges),
        "scope_path_exists": bool(scope_path_exists),
        "path_nodes": list(path_nodes),
        "path_edges": len(path_edges),
        "exact_match": set(zip(path_nodes, path_nodes[1:])) == truth,
        **metrics,
    }


def _run_scope_campaign(
    graph: nx.DiGraph,
    campaign: dict,
    scope: str,
    scope_edges: set[tuple[str, str]],
    all_candidates: set[tuple[str, str]],
    score_table: dict[str, float],
    *,
    lookback_seconds: float,
) -> dict[str, dict]:
    alert_node = str(campaign["alert_node"])
    start_node = str(campaign["chain_start"])
    truth = set(campaign["attack_edge_set"])
    scope_graph = nx.DiGraph()
    scope_graph.add_edges_from(scope_edges)
    scope_path_exists = start_node in scope_graph and alert_node in scope_graph and nx.has_path(
        scope_graph, start_node, alert_node
    )
    uniform_nodes, uniform_edges = uniform_path(graph, scope_edges, start_node, alert_node)
    topology_nodes, topology_edges = topology_path(graph, scope_edges, start_node, alert_node)
    rule_nodes, rule_edges = event_type_ip_rule_path(graph, scope_edges, start_node, alert_node)
    llm_prediction = predict_single_path(
        graph,
        alert_node,
        start_node,
        all_candidates,
        dict(score_table),
        enable_policy_context=True,
        semantic_ranking=True,
        lookback_seconds=lookback_seconds,
        allow_model_calls=False,
        preselected_edges=scope_edges,
    )
    outputs = {
        "Uniform": (uniform_nodes, uniform_edges),
        "Topology-HubPenalty": (topology_nodes, topology_edges),
        "EventTypeIP-Rule": (rule_nodes, rule_edges),
        "LLM-FrozenScores": (llm_prediction.path_nodes, llm_prediction.edges),
    }
    return {
        method: _metric_record(
            scope=scope,
            method=method,
            campaign_id=int(campaign["campaign_id"]),
            path_nodes=tuple(path_nodes),
            path_edges=frozenset(path_edges),
            truth=truth,
            scope_edges=scope_edges,
            scope_path_exists=scope_path_exists,
        )
        for method, (path_nodes, path_edges) in outputs.items()
    }


def _shuffle_scores(required: set[str], source: dict[str, float], seed: int) -> dict[str, float]:
    keys = sorted(required)
    values = [float(source[key]) for key in keys]
    random.Random(seed).shuffle(values)
    return dict(zip(keys, values))


def _build_frozen_template(
    graph: nx.DiGraph,
    edges: set[tuple[str, str]],
    policy_hash: str,
) -> tuple[nx.DiGraph, dict[str, list[tuple[str, str]]]]:
    weighted = nx.DiGraph()
    fp_to_pairs: dict[str, list[tuple[str, str]]] = {}
    for edge in sorted(edges):
        fingerprint = semantic_fingerprint_key(
            graph.nodes[edge[0]], graph.nodes[edge[1]], policy_hash
        )
        fp_to_pairs.setdefault(fingerprint, []).append(edge)
        weighted.add_edge(edge[0], edge[1], fingerprint=fingerprint, weight=0.0)
    return weighted, fp_to_pairs


def _frozen_path(
    graph: nx.DiGraph,
    start_node: str,
    alert_node: str,
    weighted: nx.DiGraph,
    scores: dict[str, float],
) -> tuple[str, ...]:
    """Fast path-only replay for shuffle trials.

    ``predict_single_path`` and this helper use the same weighted candidate
    construction and deterministic Dijkstra routine.  Avoiding repeated
    fingerprint extraction and dataclass allocation keeps the 1,000-trial
    permutation test bounded without changing the estimator.
    """
    for _u_id, _v_id, data in weighted.edges(data=True):
        data["weight"] = edge_neg_log_weight(scores[data["fingerprint"]])
    if start_node not in weighted or alert_node not in weighted:
        return tuple()
    try:
        return tuple(
            deterministic_shortest_path(
                weighted,
                start_node,
                alert_node,
                weight="weight",
                tie_graph=graph,
            )
        )
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return tuple()


def run_factorial(
    *,
    legacy_cache_path: Path,
    noise_ratio: int = 3000,
    lookback_seconds: float = 3600.0,
    shuffle_trials: int = 1000,
    shuffle_seed: int = 42000,
) -> dict:
    legacy_cache_path = legacy_cache_path.resolve()
    legacy_hash_before = sha256_file(legacy_cache_path)
    legacy = json.loads(legacy_cache_path.read_text(encoding="utf-8"))
    if not isinstance(legacy, dict):
        raise TypeError("legacy cache must be a JSON object")
    labelled_graph, annotations = build_provenance_graph(
        noise_ratio=noise_ratio,
        write_raw_logs=False,
    )
    graph = strip_supervision_labels(labelled_graph)
    policy_hash = x_comp_hash(True)
    campaign_scopes = {}
    required_by_scope: dict[str, set[str]] = {"C_E": set(), "C_W": set(), "C_I": set()}
    total_window_drop = 0
    total_causal_drop = 0
    for campaign in annotations["campaigns"]:
        scopes = _scope_edges(graph, str(campaign["alert_node"]), lookback_seconds)
        campaign_scopes[int(campaign["campaign_id"])] = scopes
        for scope, edges in scopes.items():
            required_by_scope[scope].update(_required_fingerprints(graph, edges, policy_hash))
        c_e = scopes["C_E"]
        _filtered, window_drop, causal_drop = filter_label_free_candidates(
            graph, c_e, str(campaign["alert_node"]), lookback_seconds
        )
        total_window_drop += window_drop
        total_causal_drop += causal_drop

    missing = {
        scope: sorted(required - set(legacy))
        for scope, required in required_by_scope.items()
    }
    if missing["C_E"]:
        raise RuntimeError(
            "full-closure frozen run blocked: legacy cache is missing "
            f"{len(missing['C_E'])} fingerprints"
        )
    score_table = {
        fingerprint: _normalise_legacy(legacy[fingerprint])
        for fingerprint in sorted(required_by_scope["C_E"])
    }
    legacy_hash_after = sha256_file(legacy_cache_path)
    if legacy_hash_before != legacy_hash_after:
        raise RuntimeError("legacy cache changed during factorial evaluation")

    records_by_scope_method: dict[str, dict[str, list[dict]]] = {
        scope: {method: [] for method in ("Uniform", "Topology-HubPenalty", "EventTypeIP-Rule", "LLM-FrozenScores")}
        for scope in ("C_E", "C_W", "C_I")
    }
    per_campaign = []
    for campaign in annotations["campaigns"]:
        campaign_id = int(campaign["campaign_id"])
        all_candidates = campaign_scopes[campaign_id]["C_E"]
        campaign_row = {
            "campaign_id": campaign_id,
            "alert_node": str(campaign["alert_node"]),
            "start_node": str(campaign["chain_start"]),
            "truth_edges": len(campaign["attack_edge_set"]),
            "scopes": {},
        }
        for scope in ("C_E", "C_W", "C_I"):
            scope_edges = campaign_scopes[campaign_id][scope]
            method_rows = _run_scope_campaign(
                graph,
                campaign,
                scope,
                scope_edges,
                all_candidates,
                score_table,
                lookback_seconds=lookback_seconds,
            )
            campaign_row["scopes"][scope] = {
                "edge_count": len(scope_edges),
                "fingerprint_count": len(_required_fingerprints(graph, scope_edges, policy_hash)),
                "candidate_recall": (
                    len(set(campaign["attack_edge_set"]) & scope_edges)
                    / len(campaign["attack_edge_set"])
                ),
                "path_exists": next(iter(method_rows.values()))["scope_path_exists"],
                "methods": {method: {k: v for k, v in row.items() if k not in {"path_nodes"}} for method, row in method_rows.items()},
            }
            for method, row in method_rows.items():
                records_by_scope_method[scope][method].append(row)
        per_campaign.append(campaign_row)

    summary = {}
    for scope, methods in records_by_scope_method.items():
        summary[scope] = {}
        for method, records in methods.items():
            aggregate = _aggregate(records)
            aggregate["f1_campaign_bootstrap_95"] = campaign_bootstrap_interval(
                [float(row["f1"]) for row in records]
            )
            summary[scope][method] = aggregate

    shuffle_rows = []
    shuffle_summary = {}
    if shuffle_trials <= 0:
        raise ValueError("shuffle_trials must be positive")
    # Fingerprint-to-edge maps are immutable across permutation trials.  Build
    # them once so the shuffle tests only vary score assignments.
    scope_templates: dict[tuple[int, str], tuple[nx.DiGraph, dict[str, list[tuple[str, str]]]]] = {}
    for campaign in annotations["campaigns"]:
        campaign_id = int(campaign["campaign_id"])
        for scope in ("C_E", "C_W", "C_I"):
            scope_templates[(campaign_id, scope)] = _build_frozen_template(
                graph, campaign_scopes[campaign_id][scope], policy_hash
            )
    for scope in ("C_E", "C_W", "C_I"):
        scope_trial_rows = []
        for trial in range(shuffle_trials):
            trial_records = []
            for campaign in annotations["campaigns"]:
                campaign_id = int(campaign["campaign_id"])
                edges = campaign_scopes[campaign_id][scope]
                weighted_template, fp_to_pairs = scope_templates[(campaign_id, scope)]
                required = set(fp_to_pairs)
                shuffled = _shuffle_scores(
                    required,
                    score_table,
                    shuffle_seed + trial * 1009 + campaign_id,
                )
                path_nodes = _frozen_path(
                    graph,
                    str(campaign["chain_start"]),
                    str(campaign["alert_node"]),
                    weighted_template,
                    shuffled,
                )
                truth = set(campaign["attack_edge_set"])
                trial_records.append(
                    _metric_record(
                        scope=scope,
                        method="LLM-ShuffledScores",
                        campaign_id=campaign_id,
                        path_nodes=path_nodes,
                        path_edges=frozenset(zip(path_nodes, path_nodes[1:])),
                        truth=truth,
                        scope_edges=edges,
                        scope_path_exists=True,
                    )
                )
            aggregate = _aggregate(trial_records)
            row = {"scope": scope, "trial": trial, "seed": shuffle_seed + trial * 1009, **aggregate}
            shuffle_rows.append(row)
            scope_trial_rows.append(row)
        original = summary[scope]["LLM-FrozenScores"]["f1_micro"]
        values = [float(row["f1_micro"]) for row in scope_trial_rows]
        at_or_above = sum(value >= original for value in values)
        ordered = sorted(values)
        shuffle_summary[scope] = {
            "trials": shuffle_trials,
            "seed_scheme": "shuffle_seed + trial*1009 + campaign_id",
            "f1_micro_mean": mean(values),
            "f1_micro_lower_95": ordered[int(0.025 * (len(ordered) - 1))],
            "f1_micro_upper_95": ordered[int(0.975 * (len(ordered) - 1))],
            "original_f1_micro": original,
            "delta_from_shuffle_mean": original - mean(values),
            "trials_at_or_above_original": at_or_above,
            "empirical_one_sided_p_plus_one": (at_or_above + 1) / (shuffle_trials + 1),
        }

    paired = {}
    for scope in ("C_E", "C_W", "C_I"):
        llm = summary[scope]["LLM-FrozenScores"]
        rule = summary[scope]["EventTypeIP-Rule"]
        paired[scope] = {
            "llm_minus_event_rule_f1_micro": llm["f1_micro"] - rule["f1_micro"],
            "llm_minus_event_rule_exact_matches": llm["exact_match_count"] - rule["exact_match_count"],
        }
    interaction = {
        "C_E_vs_C_I_llm_f1_delta": summary["C_E"]["LLM-FrozenScores"]["f1_micro"] - summary["C_I"]["LLM-FrozenScores"]["f1_micro"],
        "C_E_vs_C_I_event_rule_f1_delta": summary["C_E"]["EventTypeIP-Rule"]["f1_micro"] - summary["C_I"]["EventTypeIP-Rule"]["f1_micro"],
    }
    interaction["difference_in_differences_llm_minus_event_rule"] = (
        interaction["C_E_vs_C_I_llm_f1_delta"] - interaction["C_E_vs_C_I_event_rule_f1_delta"]
    )

    return {
        "scope": "synthetic-preconstructed-event-graph",
        "start_protocol": "oracle-upper-bound",
        "noise_ratio": noise_ratio,
        "lookback_seconds": lookback_seconds,
        "candidate_scope_definitions": {
            "C_E": "full reverse closure from each alert",
            "C_W": "C_E restricted only by alert-relative time window",
            "C_I": "deployed label-free filter (time window plus entity anchor)",
        },
        "graph": {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges()},
        "cache_gate": {
            "legacy_cache_entries": len(legacy),
            "required_fingerprints_by_scope": {scope: len(values) for scope, values in required_by_scope.items()},
            "missing_fingerprints_by_scope": {scope: len(values) for scope, values in missing.items()},
            "full_closure_coverage_100pct": not missing["C_E"],
            "score_table_entries": len(score_table),
            "legacy_sha256": legacy_hash_before,
        },
        "filter_diagnostics": {
            "window_drop_total": total_window_drop,
            "causal_drop_total": total_causal_drop,
            "truth_edge_recall_by_scope": {
                scope: summary[scope]["Uniform"]["candidate_recall_micro"] for scope in ("C_E", "C_W", "C_I")
            },
        },
        "summary": summary,
        "paired_deltas": paired,
        "difference_in_differences": interaction,
        "shuffle_summary": shuffle_summary,
        "shuffle_trials": shuffle_rows,
        "campaigns": per_campaign,
        "api_calls": 0,
        "score_table": score_table,
    }


def publish(
    run_id: str,
    legacy_cache_path: Path,
    *,
    noise_ratio: int,
    lookback_seconds: float,
    shuffle_trials: int,
) -> Path:
    legacy_cache_path = legacy_cache_path.resolve()
    result = run_factorial(
        legacy_cache_path=legacy_cache_path,
        noise_ratio=noise_ratio,
        lookback_seconds=lookback_seconds,
        shuffle_trials=shuffle_trials,
    )
    summary_rows = []
    for scope, methods in result["summary"].items():
        for method, values in methods.items():
            interval = values["f1_campaign_bootstrap_95"]
            summary_rows.append({
                "scope": scope,
                "method": method,
                "precision_micro": values["precision_micro"],
                "recall_micro": values["recall_micro"],
                "f1_micro": values["f1_micro"],
                "f1_campaign_mean": values["f1_campaign_mean"],
                "f1_campaign_ci95_lower": interval["lower_95"],
                "f1_campaign_ci95_upper": interval["upper_95"],
                "candidate_recall_micro": values["candidate_recall_micro"],
                "path_exists_count": values["path_exists_count"],
                "tp": values["tp"],
                "fp": values["fp"],
                "fn": values["fn"],
                "exact_match_count": values["exact_match_count"],
                "campaign_count": values["campaign_count"],
            })
    campaign_rows = []
    for campaign in result["campaigns"]:
        for scope, scope_row in campaign["scopes"].items():
            for method, row in scope_row["methods"].items():
                campaign_rows.append({
                    "campaign_id": campaign["campaign_id"],
                    "scope": scope,
                    "method": method,
                    "scope_edges": scope_row["edge_count"],
                    "scope_fingerprints": scope_row["fingerprint_count"],
                    "candidate_recall": scope_row["candidate_recall"],
                    "scope_path_exists": scope_row["path_exists"],
                    "precision": row["precision"],
                    "recall": row["recall"],
                    "f1": row["f1"],
                    "tp": row["tp"],
                    "fp": row["fp"],
                    "fn": row["fn"],
                    "exact_match": row["exact_match"],
                })
    source_files = [
        Path(__file__),
        REPO_ROOT / "camera_ready" / "canonical_prediction.py",
        REPO_ROOT / "camera_ready" / "experiments.py",
        REPO_ROOT / "camera_ready" / "evaluation.py",
        REPO_ROOT / "camera_ready" / "artifacts.py",
        REPO_ROOT / "camera_ready" / "preflight_factorial_coverage.py",
        REPO_ROOT / "4.4" / "engine_llm_trace_44.py",
        REPO_ROOT / "4.4" / "generate_dataset.py",
    ]
    truth_payload = [
        {"campaign_id": int(campaign["campaign_id"]), "truth_edges": campaign["truth_edges"]}
        for campaign in result["campaigns"]
    ]
    secret = __import__("os").getenv("LLM_API_KEY", "")
    with ImmutableRun(RUNS_ROOT, run_id, secret_values=(secret,)) as run:
        run.write_json("results/factorial_result.json", result)
        run.write_json("results/summary.json", result["summary"])
        run.write_text("results/summary.csv", _csv_text(summary_rows))
        run.write_text("results/per_campaign.csv", _csv_text(campaign_rows))
        run.write_json("results/shuffle_summary.json", result["shuffle_summary"])
        run.write_text("results/shuffle_trials.csv", _csv_text(result["shuffle_trials"]))
        run.write_json("score_table_full_closure.json", result["score_table"])
        run.write_json(
            "score_table_derivation.json",
            {
                "source": "4.3/llm_trace_cache.json",
                "threshold": 0.5,
                "negative_score": BATCH_COARSE_NO,
                "positive_score": BATCH_COARSE_YES,
                "scope": "C_E full reverse closure",
                "required_fingerprints_by_scope": result["cache_gate"]["required_fingerprints_by_scope"],
                "missing_fingerprints_by_scope": result["cache_gate"]["missing_fingerprints_by_scope"],
                "api_calls": 0,
            },
        )
        return run.finalize(
            mode="reviewer-r13-candidate-scope-factorial",
            configuration={
                "noise_ratio": noise_ratio,
                "lookback_seconds": lookback_seconds,
                "shuffle_trials": shuffle_trials,
                "shuffle_seed": 42000,
                "scopes": ["C_E", "C_W", "C_I"],
                "semantic_context": "X_COMP",
                "score_role": "legacy-frozen-binary-input",
                "start_protocol": "oracle-upper-bound",
            },
            source_files=source_files,
            input_files=[legacy_cache_path],
            metadata={
                "api_calls": 0,
                "full_closure_coverage_100pct": result["cache_gate"]["full_closure_coverage_100pct"],
                "evaluation_ground_truth_sha256": sha256_bytes(canonical_json_bytes(truth_payload)),
                "legacy_sha256": result["cache_gate"]["legacy_sha256"],
                "filter_diagnostics": result["filter_diagnostics"],
            },
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--legacy-cache", type=Path, default=DEFAULT_LEGACY)
    parser.add_argument("--noise-ratio", type=int, default=3000)
    parser.add_argument("--lookback-seconds", type=float, default=3600.0)
    parser.add_argument("--shuffle-trials", type=int, default=1000)
    args = parser.parse_args()
    print(
        publish(
            args.run_id,
            args.legacy_cache,
            noise_ratio=args.noise_ratio,
            lookback_seconds=args.lookback_seconds,
            shuffle_trials=args.shuffle_trials,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
