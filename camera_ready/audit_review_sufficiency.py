"""Zero-API sufficiency audit for Reviewer 1.3 and Reviewer 1.4.

The output deliberately separates three questions that the earlier artifacts
could not answer cleanly:

* an observable-only entity-disconnect fixture verifies that the entity
  predicate can remove edges, but is not a dataset-level attribution result;
* a hypothetical timestamp-sensitive fingerprint is used only as a cache
  migration coverage gate, never with copied legacy scores; and
* the archived SQLite field is decomposed into weak witness outcomes, harness
  failures, and explicit skips.  Small negative controls probe the oracle's
  decision boundary; they are not benchmark rows.

No model client is called and no historical artifact is mutated.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

import networkx as nx

from camera_ready.artifacts import ImmutableRun, sha256_file


REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "4.4"
TEXT_TO_SPL_DIR = REPO_ROOT / "4.2"
for import_dir in (ENGINE_DIR, TEXT_TO_SPL_DIR):
    if str(import_dir) not in sys.path:
        sys.path.insert(0, str(import_dir))

from engine_llm_trace_44 import (  # noqa: E402
    _alert_time_allowed_nodes,
    _command_object_factor,
    captain_backward_edges,
    filter_label_free_candidates,
    semantic_fingerprint_key,
    strip_supervision_labels,
    x_comp_hash,
)
from generate_dataset import build_provenance_graph  # noqa: E402
from run_hetero_exp import execute_in_sqlite_with_oracle  # noqa: E402


DEFAULT_LEGACY = REPO_ROOT / "4.3" / "llm_trace_cache.json"
DEFAULT_MAIN = TEXT_TO_SPL_DIR / "experiment_results_v2.csv"
DEFAULT_STRESS = TEXT_TO_SPL_DIR / "experiment_results_stress.csv"
ENGINE_SOURCE = ENGINE_DIR / "engine_llm_trace_44.py"
R13_RESULT = (
    REPO_ROOT
    / "camera_ready"
    / "artifacts"
    / "runs"
    / "r13-factorial-full-20260909T1300"
    / "results"
    / "factorial_result.json"
)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _prompt_time(value: object) -> str:
    timestamp = float(value)
    return dt.datetime.fromtimestamp(timestamp, tz=dt.timezone.utc).strftime("%H:%M:%S")


def _normalise_command(command: object) -> str:
    return re.sub(r"\d+", "#", str(command or "")[:120])


def timestamp_sensitive_fingerprint_key(
    u_data: dict,
    v_data: dict,
    policy_hash: str,
) -> str:
    """Hypothetical v2 key matching the displayed single-edge prompt time.

    This function is a migration probe only.  The production v1 key remains
    unchanged so the frozen paper run stays reproducible.
    """

    def pack(data: dict) -> str:
        command = data.get("command", "")
        return (
            f"{data.get('user')}|{data.get('action')}|{_normalise_command(command)}"
            f"|{_command_object_factor(command)}|{data.get('src')}|{data.get('dst')}"
            f"|prompt_time={_prompt_time(data.get('timestamp', 0))}"
        )

    raw = f"v2-time|{pack(u_data)}||{pack(v_data)}||{policy_hash}"
    return "fp2|" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _full_closure_edges(
    graph: nx.DiGraph,
    campaigns: Iterable[dict],
) -> list[tuple[int, str, str]]:
    rows: list[tuple[int, str, str]] = []
    for campaign in campaigns:
        campaign_id = int(campaign["campaign_id"])
        alert = str(campaign["alert_node"])
        rows.extend(
            (campaign_id, u_id, v_id)
            for u_id, v_id in sorted(captain_backward_edges(graph, alert))
        )
    return rows


def timestamp_migration_gate(
    graph: nx.DiGraph,
    campaigns: list[dict],
    legacy_keys: set[str],
) -> dict:
    policy_hash = x_comp_hash(True)
    v1_to_time_pairs: dict[str, set[tuple[str, str]]] = defaultdict(set)
    v1_to_deltas: dict[str, set[float]] = defaultdict(set)
    v2_keys: set[str] = set()
    closure_rows = _full_closure_edges(graph, campaigns)
    for _campaign_id, u_id, v_id in closure_rows:
        u_data = graph.nodes[u_id]
        v_data = graph.nodes[v_id]
        v1_key = semantic_fingerprint_key(u_data, v_data, policy_hash)
        v1_to_time_pairs[v1_key].add(
            (_prompt_time(u_data.get("timestamp", 0)), _prompt_time(v_data.get("timestamp", 0)))
        )
        v1_to_deltas[v1_key].add(
            round(float(v_data.get("timestamp", 0)) - float(u_data.get("timestamp", 0)), 6)
        )
        v2_keys.add(timestamp_sensitive_fingerprint_key(u_data, v_data, policy_hash))

    multi_time_keys = {key for key, values in v1_to_time_pairs.items() if len(values) > 1}
    multi_delta_keys = {key for key, values in v1_to_deltas.items() if len(values) > 1}
    edges_in_multi_time_keys = sum(
        1
        for _campaign_id, u_id, v_id in closure_rows
        if semantic_fingerprint_key(graph.nodes[u_id], graph.nodes[v_id], policy_hash)
        in multi_time_keys
    )
    engine_text = ENGINE_SOURCE.read_text(encoding="utf-8")
    batch_body = engine_text.split("def call_llm_batch_fingerprint", 1)[1].split(
        "# ─────────────────────────────────────────────────────────────────────", 1
    )[0]
    return {
        "scope": "migration coverage gate; no scores are generated or copied",
        "full_closure_edge_occurrences": len(closure_rows),
        "v1_required_keys": len(v1_to_time_pairs),
        "v1_keys_with_multiple_prompt_time_pairs": len(multi_time_keys),
        "edge_occurrences_in_multi_time_v1_keys": edges_in_multi_time_keys,
        "v1_keys_with_multiple_time_deltas": len(multi_delta_keys),
        "v2_required_keys": len(v2_keys),
        "v2_legacy_cache_hits": len(v2_keys & legacy_keys),
        "v2_legacy_cache_missing": len(v2_keys - legacy_keys),
        "single_edge_prompt_exposes_time": "时间: {time_u}" in engine_text
        and "时间: {time_v}" in engine_text,
        "batch_fingerprint_prompt_exposes_time": "timestamp" in batch_body
        or "_fmt_time" in batch_body
        or "time_u" in batch_body
        or "time_v" in batch_body,
        "decision": "NO_GO_WITHOUT_RESCORING",
        "reason": (
            "A v2 key changes the semantic input identity and has no frozen-cache coverage. "
            "Copying v1 values into v2 keys would not be a model rerun."
        ),
    }


def _entity_fixture_selection_key(graph: nx.DiGraph, edge: tuple[str, str]) -> str:
    u_id, v_id = edge
    policy_hash = x_comp_hash(True)
    return timestamp_sensitive_fingerprint_key(graph.nodes[u_id], graph.nodes[v_id], policy_hash)


def build_entity_disconnect_fixture(
    graph: nx.DiGraph,
    alert_inputs: list[tuple[int, str]],
    *,
    lookback_seconds: float = 3600.0,
) -> tuple[nx.DiGraph, list[dict]]:
    """Mutate one deterministically selected candidate source per alert.

    Selection uses only the clean observed graph and alert identifiers.  It
    does not receive campaign truth, attack labels, or semantic scores.
    """

    stressed = graph.copy()
    mutations: list[dict] = []
    for campaign_id, alert_node in alert_inputs:
        closure = captain_backward_edges(graph, alert_node)
        allowed_nodes = _alert_time_allowed_nodes(graph, alert_node, lookback_seconds)
        allowed = {
            edge
            for edge in closure
            if edge[0] in allowed_nodes and edge[1] in allowed_nodes
        }
        if not allowed:
            raise RuntimeError(f"fixture has no time-valid edge for alert {alert_node!r}")
        selected = min(allowed, key=lambda edge: _entity_fixture_selection_key(graph, edge))
        u_id, v_id = selected
        token = hashlib.sha256(
            _entity_fixture_selection_key(graph, selected).encode("ascii")
        ).hexdigest()[:12]
        for field in ("user", "src", "dst"):
            stressed.nodes[u_id][field] = f"fixture-disconnected-{field}-{token}"
        mutations.append(
            {
                "campaign_id": campaign_id,
                "alert_node": alert_node,
                "mutated_node": u_id,
                "selected_edge": [u_id, v_id],
                "selection_key_sha256_12": token,
            }
        )
    return stressed, mutations


def entity_disconnect_mechanism_audit(
    graph: nx.DiGraph,
    campaigns: list[dict],
    *,
    lookback_seconds: float = 3600.0,
) -> dict:
    alert_inputs = [
        (int(campaign["campaign_id"]), str(campaign["alert_node"]))
        for campaign in campaigns
    ]
    stressed, mutations = build_entity_disconnect_fixture(
        graph,
        alert_inputs,
        lookback_seconds=lookback_seconds,
    )
    per_campaign = []
    total_c_w = 0
    total_c_i = 0
    total_window_drop = 0
    total_causal_drop = 0
    truth_total = 0
    truth_retained = 0
    mutated_selected_edges_dropped = 0
    mutation_by_campaign = {row["campaign_id"]: row for row in mutations}
    for campaign in campaigns:
        campaign_id = int(campaign["campaign_id"])
        alert_node = str(campaign["alert_node"])
        closure = captain_backward_edges(stressed, alert_node)
        filtered, window_drop, causal_drop = filter_label_free_candidates(
            stressed,
            closure,
            alert_node,
            lookback_seconds,
        )
        c_i = set(filtered)
        allowed_nodes = _alert_time_allowed_nodes(stressed, alert_node, lookback_seconds)
        c_w = {
            edge
            for edge in closure
            if edge[0] in allowed_nodes and edge[1] in allowed_nodes
        }
        truth = set(campaign["attack_edge_set"])
        selected_edge = tuple(mutation_by_campaign[campaign_id]["selected_edge"])
        selected_dropped = selected_edge in c_w and selected_edge not in c_i
        mutated_selected_edges_dropped += int(selected_dropped)
        total_c_w += len(c_w)
        total_c_i += len(c_i)
        total_window_drop += window_drop
        total_causal_drop += causal_drop
        truth_total += len(truth)
        truth_retained += len(truth & c_i)
        per_campaign.append(
            {
                "campaign_id": campaign_id,
                "C_W_edges": len(c_w),
                "C_I_edges": len(c_i),
                "window_drop": window_drop,
                "causal_drop": causal_drop,
                "selected_edge_dropped": selected_dropped,
                "truth_edges": len(truth),
                "truth_edges_retained_C_I": len(truth & c_i),
                "candidate_recall_C_I": len(truth & c_i) / len(truth) if truth else 1.0,
            }
        )
    return {
        "scope": "mechanism/regression fixture only; not a dataset-level attribution result",
        "selection_boundary": (
            "one minimum timestamp-sensitive observable key per alert; mutation receives no truth or scores"
        ),
        "mutation": "replace selected source user/src/dst with deterministic disjoint fixture values",
        "campaigns": len(campaigns),
        "mutated_nodes": len(mutations),
        "selected_edges_dropped": mutated_selected_edges_dropped,
        "C_W_edges_total": total_c_w,
        "C_I_edges_total": total_c_i,
        "window_drop_total": total_window_drop,
        "causal_drop_total": total_causal_drop,
        "truth_edges_total": truth_total,
        "truth_edges_retained_C_I": truth_retained,
        "candidate_recall_C_I": truth_retained / truth_total if truth_total else 1.0,
        "llm_scores_used": False,
        "api_calls": 0,
        "interpretation": (
            "The predicate is executable under entity-disjoint perturbations. This fixture neither "
            "estimates the filter distribution nor identifies a filter-by-LLM interaction."
        ),
        "mutations": mutations,
        "per_campaign": per_campaign,
    }


def _oracle_category(message: str, oracle_value: str) -> str:
    if message.startswith("ORACLE_PASS"):
        return "weak_witness_pass"
    if message.startswith("ORACLE_SKIP"):
        return "complex_skip"
    if "no such table: bastion_log" in message:
        return "harness_missing_bastion_table"
    if message.startswith("ORACLE_FAIL") and "返回空结果" in message:
        return "seeded_empty_result"
    if message.startswith("ORACLE_SYNTAX_FAIL"):
        return "execution_or_syntax_failure"
    if str(oracle_value).strip() not in {"True", "False"}:
        return "unknown_or_unrecorded"
    return "other_recorded_outcome"


def _archived_oracle_breakdown(rows: list[dict[str, str]], dataset: str) -> dict:
    selected = [
        row
        for row in rows
        if str(row.get("baseline", "")) == "2"
        and str(row.get("markov_iters", "")) == "0"
        and str(row.get("target_type", "")).lower() == "sql"
    ]
    categories = Counter(
        _oracle_category(str(row.get("oracle_message", "")), str(row.get("oracle_valid", "")))
        for row in selected
    )
    overall_true = Counter(
        _oracle_category(str(row.get("oracle_message", "")), str(row.get("oracle_valid", "")))
        for row in selected
        if str(row.get("overall_valid", "")).strip().lower() == "true"
    )
    return {
        "dataset": dataset,
        "scope": "archived Full-prototype SQL rows with markov_iters=0",
        "rows": len(selected),
        "categories": dict(sorted(categories.items())),
        "overall_valid_true_by_category": dict(sorted(overall_true.items())),
        "interpretation": (
            "weak_witness_pass is not denotation accuracy; seeded_empty_result is not by itself "
            "proof of semantic error; harness_missing_bastion_table is an evaluator failure; "
            "complex_skip is unscored."
        ),
    }


def _oracle_probe(name: str, query: str, ground_truth: str, expected_scope: str) -> dict:
    value, message = execute_in_sqlite_with_oracle(query, ground_truth)
    return {
        "name": name,
        "query": query,
        "ground_truth_logic": ground_truth,
        "expected_scope": expected_scope,
        "oracle_valid": value,
        "oracle_message": message,
        "category": _oracle_category(message, str(value)),
    }


def sqlite_oracle_scope_audit(
    main_rows: list[dict[str, str]],
    stress_rows: list[dict[str, str]],
) -> dict:
    simple_gt = "STATUS=过期 AND DEPT=研发部"
    complex_gt = "STATUS=过期 | JOIN_WITH_BASTION | COMPLEX_CORRELATION"
    probes = [
        _oracle_probe(
            "simple_reference",
            "SELECT account_id FROM auth_4a_log WHERE status IN ('expired','过期') AND department='研发部'",
            simple_gt,
            "reference query for the weak witness",
        ),
        _oracle_probe(
            "missing_requested_predicates_limit",
            "SELECT account_id FROM auth_4a_log LIMIT 1",
            simple_gt,
            "semantically invalid negative control; must not count as denotation-correct",
        ),
        _oracle_probe(
            "irrelevant_negative_exclusion",
            "SELECT account_id FROM auth_4a_log WHERE account_id <> 'neg_001'",
            simple_gt,
            "semantically invalid negative control; must not count as denotation-correct",
        ),
        _oracle_probe(
            "complex_reference_join",
            "SELECT a.account_id FROM auth_4a_log a JOIN bastion_log b ON a.account_id=b.user",
            complex_gt,
            "syntactically executable complex query; current oracle deliberately skips denotation",
        ),
        _oracle_probe(
            "complex_cartesian_negative_control",
            "SELECT a.account_id FROM auth_4a_log a JOIN bastion_log b ON 1=1",
            complex_gt,
            "semantically invalid complex negative control; current oracle also skips it",
        ),
        _oracle_probe(
            "simple_gt_join_harness_probe",
            (
                "SELECT a.account_id FROM auth_4a_log a JOIN bastion_log b "
                "ON a.account_id=b.user WHERE a.status='过期' AND a.department='研发部'"
            ),
            simple_gt,
            "valid SQLite shape exposed to the simple branch's missing-table harness failure",
        ),
    ]
    invalid_simple = {
        "missing_requested_predicates_limit",
        "irrelevant_negative_exclusion",
    }
    return {
        "scope": "oracle validity audit; no benchmark denotation labels are available",
        "archived": {
            "main": _archived_oracle_breakdown(main_rows, "main"),
            "stress": _archived_oracle_breakdown(stress_rows, "stress"),
        },
        "negative_controls": probes,
        "invalid_simple_controls_accepted": sum(
            probe["name"] in invalid_simple and probe["oracle_valid"] is True for probe in probes
        ),
        "invalid_simple_controls_total": len(invalid_simple),
        "decision": "NO_DENOTATION_CLAIM",
        "reason": (
            "The benchmark has no executable database instances or expected result sets. The current "
            "oracle skips complex queries, can accept predicate-free/irrelevant simple queries, and "
            "can reject JOIN SQL because its simple branch omits bastion_log."
        ),
    }


def audit(
    legacy_cache_path: Path,
    main_csv: Path,
    stress_csv: Path,
) -> dict:
    legacy = json.loads(legacy_cache_path.read_text(encoding="utf-8"))
    if not isinstance(legacy, dict):
        raise TypeError("legacy cache must be a JSON object")
    labelled_graph, annotations = build_provenance_graph(
        noise_ratio=3000,
        write_raw_logs=False,
    )
    graph = strip_supervision_labels(labelled_graph)
    main_rows = _read_csv(main_csv)
    stress_rows = _read_csv(stress_csv)
    return {
        "scope": "zero-API sufficiency audit; mechanism and migration diagnostics only",
        "r13": {
            "timestamp_migration_gate": timestamp_migration_gate(
                graph,
                list(annotations["campaigns"]),
                set(legacy),
            ),
            "entity_disconnect_fixture": entity_disconnect_mechanism_audit(
                graph,
                list(annotations["campaigns"]),
            ),
            "scientific_decision": {
                "existing_factorial_sufficient_for": (
                    "conditional downstream ranking on the fixed graph and the time-window scope expansion"
                ),
                "existing_factorial_not_sufficient_for": (
                    "entity-filter interaction, timestamp-sensitive semantic reuse, graph construction, or start inference"
                ),
                "timestamp_fingerprint_change": "NO_GO_WITHOUT_NEW_MODEL_SCORING",
                "entity_llm_factorial": "NO_GO_WITHOUT_PREDECLARED_SCORED_ENTITY_DISJOINT_EDGES",
            },
        },
        "r14": {
            "sqlite_oracle": sqlite_oracle_scope_audit(main_rows, stress_rows),
            "scientific_decision": {
                "current_artifacts_sufficient_for": (
                    "withdrawing the historical 100% claim and reporting repository-local first-attempt and rule-replay diagnostics"
                ),
                "current_artifacts_not_sufficient_for": (
                    "independent generation reproducibility, schema generalization, or denotation accuracy"
                ),
                "new_schema_disjoint_run": "NO_GO_NO_FROZEN_UNSEEN_SCHEMA_OR_EXPECTED_DENOTATIONS_IN_REPOSITORY",
                "same_data_api_rerun": "NO_GO_DOES_NOT_CLOSE_THE_SCHEMA_OR_EVALUATOR_GAP",
            },
        },
        "api_calls": 0,
    }


def publish(
    run_id: str,
    legacy_cache_path: Path = DEFAULT_LEGACY,
    main_csv: Path = DEFAULT_MAIN,
    stress_csv: Path = DEFAULT_STRESS,
) -> Path:
    inputs = [legacy_cache_path.resolve(), main_csv.resolve(), stress_csv.resolve(), R13_RESULT]
    result = audit(*inputs[:3])
    result["input_sha256"] = {
        path.name: sha256_file(path) for path in inputs
    }
    run_root = REPO_ROOT / "camera_ready" / "artifacts" / "runs"
    source_files = [
        Path(__file__).resolve(),
        REPO_ROOT / "camera_ready" / "strict_text_to_spl_audit.py",
        ENGINE_SOURCE,
        ENGINE_DIR / "generate_dataset.py",
        TEXT_TO_SPL_DIR / "run_hetero_exp.py",
    ]
    with ImmutableRun(run_root, run_id) as run:
        run.write_json("results/review_sufficiency_audit.json", result)
        return run.finalize(
            mode="reviewer-r13-r14-zero-api-sufficiency-audit",
            configuration={
                "noise_ratio": 3000,
                "lookback_seconds": 3600.0,
                "api_calls": 0,
                "entity_fixture_role": "mechanism-regression-only",
                "timestamp_v2_role": "coverage-gate-only",
                "sqlite_role": "weak-oracle-scope-audit",
            },
            source_files=source_files,
            input_files=inputs,
            metadata={
                "claim_scope": "no new LLM accuracy or external-generalization result",
                "api_calls": 0,
                "r13_timestamp_decision": result["r13"]["scientific_decision"]["timestamp_fingerprint_change"],
                "r14_schema_decision": result["r14"]["scientific_decision"]["new_schema_disjoint_run"],
            },
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--legacy-cache", type=Path, default=DEFAULT_LEGACY)
    parser.add_argument("--main-csv", type=Path, default=DEFAULT_MAIN)
    parser.add_argument("--stress-csv", type=Path, default=DEFAULT_STRESS)
    args = parser.parse_args()
    print(publish(args.run_id, args.legacy_cache, args.main_csv, args.stress_csv))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
