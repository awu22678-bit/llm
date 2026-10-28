"""Canonical, non-overwriting experiment entry point."""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
from pathlib import Path

import networkx as nx

from camera_ready.artifacts import (
    ImmutableRun,
    canonical_json_bytes,
    sha256_bytes,
    sha256_file,
)
from camera_ready.canonical_prediction import predict_single_path
from camera_ready.evaluation import evaluate_edges
from camera_ready.experiments import run_oracle_start_synthetic
from engine_llm_trace_44 import (
    captain_backward_edges,
    semantic_fingerprint_key,
    x_comp_hash,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
RUNS_ROOT = REPO_ROOT / "camera_ready" / "artifacts" / "runs"


def _csv_text(rows: list[dict]) -> str:
    if not rows:
        return ""
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def _event(timestamp: float, command: str) -> dict:
    return {
        "timestamp": timestamp,
        "user": "p0-user",
        "action": "exec",
        "command": command,
        "src": "p0-source",
        "dst": "p0-target",
    }


def run_p0_selfcheck(run_id: str) -> Path:
    """Publish a fully offline toy run proving the artifact contract."""
    graph = nx.DiGraph()
    graph.add_node("start", **_event(10.0, "start"))
    graph.add_node("semantic", **_event(20.0, "semantic-branch"))
    graph.add_node("topology", **_event(20.0, "topology-branch"))
    graph.add_node("alert", **_event(30.0, "alert"))
    graph.add_edges_from(
        [
            ("start", "semantic"),
            ("semantic", "alert"),
            ("start", "topology"),
            ("topology", "alert"),
        ]
    )
    candidates = captain_backward_edges(graph, "alert")
    policy_hash = x_comp_hash(True)
    scores = {}
    for u_id, v_id in candidates:
        probability = 0.9 if "semantic" in (u_id, v_id) else 0.3
        scores[
            semantic_fingerprint_key(graph.nodes[u_id], graph.nodes[v_id], policy_hash)
        ] = probability

    source_files = [
        REPO_ROOT / "4.4" / "engine_llm_trace_44.py",
        Path(__file__),
        REPO_ROOT / "camera_ready" / "canonical_prediction.py",
        REPO_ROOT / "camera_ready" / "evaluation.py",
        REPO_ROOT / "camera_ready" / "artifacts.py",
    ]
    secret = os.getenv("LLM_API_KEY", "")
    with ImmutableRun(RUNS_ROOT, run_id, secret_values=(secret,)) as run:
        prediction = predict_single_path(
            graph,
            "alert",
            "start",
            candidates,
            scores,
            lookback_seconds=100.0,
        )
        truth = {("start", "semantic"), ("semantic", "alert")}
        metrics = evaluate_edges(prediction.edges, truth)
        run.write_json(
            "prediction.json",
            {
                "path_nodes": prediction.path_nodes,
                "edges": sorted(prediction.edges),
                "candidate_count": prediction.candidate_count,
                "window_drop": prediction.window_drop,
                "causal_drop": prediction.causal_drop,
                "api_calls": prediction.api_calls,
            },
        )
        run.write_json("evaluation/metrics.json", metrics.to_dict())
        return run.finalize(
            mode="p0-selfcheck",
            configuration={
                "lookback_seconds": 100.0,
                "semantic_ranking": True,
                "enable_policy_context": True,
                "start_protocol": "explicit-toy",
            },
            source_files=source_files,
            metadata={
                "api_calls": prediction.api_calls,
                "expected_path_observed": ["start", "semantic-branch", "alert"],
                "gate": "P0-D",
            },
        )


def run_synthetic_offline(
    run_id: str,
    score_table_path: Path,
    *,
    noise_ratio: int,
    shuffle_trials: int,
) -> Path:
    """Publish an oracle-start upper-bound run using a frozen legacy score table."""
    score_table_path = score_table_path.resolve()
    if not score_table_path.is_file():
        raise FileNotFoundError(score_table_path)
    score_hash_before = sha256_file(score_table_path)
    score_table = json.loads(score_table_path.read_text(encoding="utf-8"))
    if not isinstance(score_table, dict):
        raise TypeError("score table must be a JSON object")

    result = run_oracle_start_synthetic(
        score_table,
        noise_ratio=noise_ratio,
        lookback_seconds=3600.0,
        shuffle_trials=shuffle_trials,
        shuffle_seed=42000,
    )
    score_hash_after = sha256_file(score_table_path)
    if score_hash_after != score_hash_before:
        raise RuntimeError("frozen score table changed during offline evaluation")
    if result["api_calls"] != 0:
        raise RuntimeError(f"offline run unexpectedly made {result['api_calls']} API calls")

    summary_rows = []
    for method, values in result["summary"].items():
        interval = values["f1_campaign_bootstrap_95"]
        summary_rows.append(
            {
                "method": method,
                "precision_micro": values["precision_micro"],
                "recall_micro": values["recall_micro"],
                "f1_micro": values["f1_micro"],
                "f1_campaign_mean": values["f1_campaign_mean"],
                "f1_campaign_ci95_lower": interval["lower_95"],
                "f1_campaign_ci95_upper": interval["upper_95"],
                "tp": values["tp"],
                "fp": values["fp"],
                "fn": values["fn"],
                "exact_match_count": values["exact_match_count"],
                "campaign_count": values["campaign_count"],
            }
        )
    campaign_rows = []
    for campaign in result["campaigns"]:
        for method, values in campaign["methods"].items():
            campaign_rows.append(
                {
                    "campaign_id": campaign["campaign_id"],
                    "method": method,
                    "start_protocol": campaign["start_protocol"],
                    "candidate_edges": campaign["candidate_edges"],
                    "filtered_edges": campaign["filtered_edges"],
                    "precision": values["precision"],
                    "recall": values["recall"],
                    "f1": values["f1"],
                    "tp": values["tp"],
                    "fp": values["fp"],
                    "fn": values["fn"],
                    "exact_match": values["exact_match"],
                    "path_nodes": " -> ".join(values["path_nodes"]),
                }
            )

    source_files = [
        REPO_ROOT / "4.4" / "engine_llm_trace_44.py",
        REPO_ROOT / "4.4" / "generate_dataset.py",
        Path(__file__),
        REPO_ROOT / "camera_ready" / "canonical_prediction.py",
        REPO_ROOT / "camera_ready" / "evaluation.py",
        REPO_ROOT / "camera_ready" / "experiments.py",
        REPO_ROOT / "camera_ready" / "artifacts.py",
    ]
    truth_payload = [
        {
            "campaign_id": campaign["campaign_id"],
            "truth_edges": campaign["truth_edges"],
        }
        for campaign in result["campaigns"]
    ]
    secret = os.getenv("LLM_API_KEY", "")
    with ImmutableRun(RUNS_ROOT, run_id, secret_values=(secret,)) as run:
        run.write_json("results/full_result.json", result)
        run.write_json("results/summary.json", result["summary"])
        run.write_text("results/summary.csv", _csv_text(summary_rows))
        run.write_text("results/per_campaign.csv", _csv_text(campaign_rows))
        run.write_json("results/shuffle_trials.json", result["shuffle_trials"])
        run.write_text("results/shuffle_trials.csv", _csv_text(result["shuffle_trials"]))
        return run.finalize(
            mode="synthetic-offline-oracle-start",
            configuration={
                "noise_ratio": noise_ratio,
                "lookback_seconds": 3600.0,
                "shuffle_trials": shuffle_trials,
                "shuffle_seed": 42000,
                "start_protocol": "oracle-upper-bound",
                "score_table_role": "legacy-frozen-input",
                "semantic_context": "X_COMP",
            },
            source_files=source_files,
            input_files=[score_table_path],
            metadata={
                "api_calls": result["api_calls"],
                "score_table_sha256_before": score_hash_before,
                "score_table_sha256_after": score_hash_after,
                "evaluation_ground_truth_sha256": sha256_bytes(
                    canonical_json_bytes(truth_payload)
                ),
                "graph": result["graph"],
                "scope": result["scope"],
            },
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument(
        "--mode",
        choices=("p0-selfcheck", "synthetic-offline"),
        default="p0-selfcheck",
    )
    parser.add_argument("--score-table", type=Path)
    parser.add_argument("--noise-ratio", type=int, default=3000)
    parser.add_argument("--shuffle-trials", type=int, default=100)
    args = parser.parse_args()
    if args.mode == "p0-selfcheck":
        run_dir = run_p0_selfcheck(args.run_id)
    else:
        if args.score_table is None:
            parser.error("--score-table is required for synthetic-offline")
        run_dir = run_synthetic_offline(
            args.run_id,
            args.score_table,
            noise_ratio=args.noise_ratio,
            shuffle_trials=args.shuffle_trials,
        )
    print(run_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
