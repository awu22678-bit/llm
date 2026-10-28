"""Read-only boundary audit for the unresolved R1.3/R1.4 decisions.

This module does not change the predictor or recompute a paper result.  It
records two mechanical facts for the 5.6-sol handoff: the current semantic
fingerprint ignores timestamps although the prompt exposes them, and the
historical Text-to-SPL generator contains explicit ground-truth-dependent
repair/evaluation branches.  The output is an immutable diagnostic artifact,
not a new claim of method validity.
"""

from __future__ import annotations

import argparse
import inspect
import json
import re
from pathlib import Path

from camera_ready.artifacts import ImmutableRun, sha256_file
from camera_ready.canonical_prediction import predict_single_path

REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE = REPO_ROOT / "4.4" / "engine_llm_trace_44.py"
GENERATOR = REPO_ROOT / "4.2" / "run_hetero_exp.py"
R13_RESULT = REPO_ROOT / "camera_ready" / "artifacts" / "runs" / "r13-factorial-full-20260909T1300" / "results" / "factorial_result.json"
R14_RESULT = REPO_ROOT / "camera_ready" / "artifacts" / "runs" / "r14-strict-audit-20260909T1330" / "results" / "strict_text_to_spl_audit.json"
R14_GTFREE_RESULT = REPO_ROOT / "camera_ready" / "artifacts" / "runs" / "r14-strict-audit-gtfree-20260909T1430" / "results" / "strict_text_to_spl_audit.json"


def _event(timestamp: float) -> dict[str, object]:
    return {
        "timestamp": timestamp,
        "user": "audit-user",
        "action": "file_archive",
        "command": "tar -czvf /tmp/archive_123.tgz /var/log/",
        "src": "host-a",
        "dst": "host-b",
    }


def timestamp_fingerprint_probe() -> dict[str, object]:
    from engine_llm_trace_44 import semantic_fingerprint_key, x_comp_hash

    u = _event(1700010000.0)
    v = _event(1700010001.0)
    policy_hash = x_comp_hash(True)
    baseline = semantic_fingerprint_key(u, v, policy_hash)
    u_shifted = dict(u, timestamp=float(u["timestamp"]) + 3600.0)
    v_shifted = dict(v, timestamp=float(v["timestamp"]) + 3600.0)
    return {
        "prompt_template_exposes_time": "时间: {time_u}" in ENGINE.read_text(encoding="utf-8") and "时间: {time_v}" in ENGINE.read_text(encoding="utf-8"),
        "timestamp_in_fingerprint_key": False,
        "key_same_when_u_timestamp_changes": baseline == semantic_fingerprint_key(u_shifted, v, policy_hash),
        "key_same_when_v_timestamp_changes": baseline == semantic_fingerprint_key(u, v_shifted, policy_hash),
        "interpretation": "timestamp changes do not invalidate the current semantic fingerprint; 5.6-sol must decide whether to change the key and regenerate caches",
    }


def scope_audit() -> dict[str, object]:
    result = json.loads(R13_RESULT.read_text(encoding="utf-8"))
    return {
        "graph": result["graph"],
        "filter_diagnostics": result["filter_diagnostics"],
        "difference_in_differences": result["difference_in_differences"],
        "candidate_scope_definitions": result["candidate_scope_definitions"],
        "cache_gate": result["cache_gate"],
        "interpretation": "causal_drop_total=0 makes C_W and C_I observationally identical in the current generator; no entity-removal stress has been demonstrated",
    }


def prediction_boundary_audit() -> dict[str, object]:
    signature = str(inspect.signature(predict_single_path))
    forbidden = ("ground_truth", "attack_edge_set", "attack_chain", "is_attack")
    return {
        "predict_single_path_signature": signature,
        "forbidden_parameter_names_found": [name for name in forbidden if name in signature],
        "preselected_edges_supported": "preselected_edges" in signature,
        "interpretation": "prediction API has no ground-truth argument; graph-level supervision checks remain fail-closed",
    }


def ground_truth_callsite_audit() -> dict[str, object]:
    lines = GENERATOR.read_text(encoding="utf-8").splitlines()
    hits = []
    for index, line in enumerate(lines, start=1):
        if "ground_truth_logic" in line:
            hits.append({"line": index, "text": line.strip()})
    return {
        "file": str(GENERATOR.relative_to(REPO_ROOT)),
        "occurrence_count": len(hits),
        "occurrences": hits,
        "known_generation_repair_line": 491,
        "known_semantic_validation_lines": [523, 529],
        "known_sqlite_oracle_line": 545,
        "interpretation": "historical generation/repair and evaluation paths receive ground_truth_logic; the GT-free replay does not regenerate these rows",
    }


def text_to_spl_audit() -> dict[str, object]:
    strict = json.loads(R14_RESULT.read_text(encoding="utf-8"))
    gtfree = json.loads(R14_GTFREE_RESULT.read_text(encoding="utf-8"))
    return {
        "strict_scope": strict["scope"],
        "main_first_attempt": strict["datasets"]["main"]["baselines"]["2"]["all"]["first_attempt_overall"],
        "stress_first_attempt": strict["datasets"]["stress"]["baselines"]["2"]["all"]["first_attempt_overall"],
        "main_full_gt_free_replay": gtfree["datasets"]["main"]["baselines"]["2"]["gt_free_t0_replay"],
        "stress_full_gt_free_replay": gtfree["datasets"]["stress"]["baselines"]["2"]["gt_free_t0_replay"],
        "interpretation": "strict archival metrics and GT-free replay answer different questions; neither is an independent schema-disjoint generation benchmark",
    }


def audit() -> dict[str, object]:
    return {
        "scope": "mechanical R1.3/R1.4 boundary audit; no model calls and no source mutation",
        "timestamp_fingerprint": timestamp_fingerprint_probe(),
        "candidate_scope": scope_audit(),
        "prediction_boundary": prediction_boundary_audit(),
        "ground_truth_callsites": ground_truth_callsite_audit(),
        "text_to_spl": text_to_spl_audit(),
    }


def publish(run_id: str) -> Path:
    run_root = REPO_ROOT / "camera_ready" / "artifacts" / "runs"
    with ImmutableRun(run_root, run_id) as run:
        run.write_json("results/boundary_audit.json", audit())
        return run.finalize(
            mode="r13-r14-mechanical-boundary-audit",
            configuration={"api_calls": 0, "source_mutation": False},
            source_files=[Path(__file__).resolve(), ENGINE, GENERATOR, REPO_ROOT / "camera_ready" / "canonical_prediction.py"],
            input_files=[R13_RESULT, R14_RESULT, R14_GTFREE_RESULT],
            metadata={
                "claim_scope": "handoff diagnostic; not an independent experiment",
                "r13_result_sha256": sha256_file(R13_RESULT),
                "r14_result_sha256": sha256_file(R14_RESULT),
                "r14_gtfree_result_sha256": sha256_file(R14_GTFREE_RESULT),
            },
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    print(publish(args.run_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
