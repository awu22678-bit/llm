"""Derive a uniform binary score table from legacy cached LLM judgments."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

from camera_ready.artifacts import ImmutableRun, sha256_file


REPO_ROOT = Path(__file__).resolve().parents[1]
SCORE_TABLE_ROOT = REPO_ROOT / "camera_ready" / "artifacts" / "score_tables"
ENGINE_DIR = REPO_ROOT / "4.4"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from engine_llm_trace_44 import (
    BATCH_COARSE_NO,
    BATCH_COARSE_YES,
    captain_backward_edges,
    filter_label_free_candidates,
    semantic_fingerprint_key,
    strip_supervision_labels,
    x_comp_hash,
)
from generate_dataset import build_provenance_graph


def normalize_binary_judgment(value: float, *, threshold: float = 0.5) -> float:
    probability = float(value)
    if not 0.0 <= probability <= 1.0:
        raise ValueError(f"legacy score outside [0,1]: {value!r}")
    return BATCH_COARSE_YES if probability >= threshold else BATCH_COARSE_NO


def build_required_fingerprints(noise_ratio: int, lookback_seconds: float) -> set[str]:
    labelled_graph, metadata = build_provenance_graph(
        noise_ratio=noise_ratio,
        write_raw_logs=False,
    )
    graph = strip_supervision_labels(labelled_graph)
    policy_hash = x_comp_hash(True)
    required = set()
    for campaign in metadata["campaigns"]:
        alert_node = campaign["alert_node"]
        candidates = captain_backward_edges(graph, alert_node)
        filtered, _, _ = filter_label_free_candidates(
            graph,
            candidates,
            alert_node,
            lookback_seconds,
        )
        required.update(
            semantic_fingerprint_key(graph.nodes[u_id], graph.nodes[v_id], policy_hash)
            for u_id, v_id in filtered
        )
    return required


def publish_score_table(
    table_id: str,
    legacy_cache_path: Path,
    *,
    noise_ratio: int = 3000,
    lookback_seconds: float = 3600.0,
    threshold: float = 0.5,
) -> Path:
    legacy_cache_path = legacy_cache_path.resolve()
    legacy_hash_before = sha256_file(legacy_cache_path)
    legacy = json.loads(legacy_cache_path.read_text(encoding="utf-8"))
    if not isinstance(legacy, dict):
        raise TypeError("legacy cache must be a JSON object")
    required = build_required_fingerprints(noise_ratio, lookback_seconds)
    missing = sorted(required - set(legacy))
    if missing:
        raise KeyError(f"legacy cache is missing {len(missing)} required fingerprints")
    derived = {
        fingerprint: normalize_binary_judgment(legacy[fingerprint], threshold=threshold)
        for fingerprint in sorted(required)
    }
    before_distribution = Counter(str(float(legacy[key])) for key in required)
    after_distribution = Counter(str(value) for value in derived.values())
    legacy_hash_after = sha256_file(legacy_cache_path)
    if legacy_hash_before != legacy_hash_after:
        raise RuntimeError("legacy cache changed while deriving the score table")

    sources = [
        Path(__file__),
        REPO_ROOT / "camera_ready" / "artifacts.py",
        REPO_ROOT / "4.4" / "engine_llm_trace_44.py",
        REPO_ROOT / "4.4" / "generate_dataset.py",
    ]
    secret = os.getenv("LLM_API_KEY", "")
    with ImmutableRun(SCORE_TABLE_ROOT, table_id, secret_values=(secret,)) as run:
        run.write_json("score_table.json", derived)
        run.write_json(
            "derivation.json",
            {
                "required_fingerprints": len(required),
                "missing_fingerprints": len(missing),
                "threshold": threshold,
                "negative_score": BATCH_COARSE_NO,
                "positive_score": BATCH_COARSE_YES,
                "source_distribution": dict(sorted(before_distribution.items())),
                "derived_distribution": dict(sorted(after_distribution.items())),
                "api_calls": 0,
                "interpretation": "binary cached LLM judgments, not calibrated probabilities",
            },
        )
        return run.finalize(
            mode="derive-frozen-binary-score-table",
            configuration={
                "noise_ratio": noise_ratio,
                "lookback_seconds": lookback_seconds,
                "threshold": threshold,
                "negative_score": BATCH_COARSE_NO,
                "positive_score": BATCH_COARSE_YES,
                "semantic_context": "X_COMP",
            },
            source_files=sources,
            input_files=[legacy_cache_path],
            metadata={
                "api_calls": 0,
                "legacy_input_role": "legacy-provisional-cache",
                "legacy_sha256_before": legacy_hash_before,
                "legacy_sha256_after": legacy_hash_after,
                "required_fingerprints": len(required),
                "missing_fingerprints": len(missing),
            },
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--table-id", required=True)
    parser.add_argument("--legacy-cache", required=True, type=Path)
    parser.add_argument("--noise-ratio", type=int, default=3000)
    parser.add_argument("--lookback-seconds", type=float, default=3600.0)
    args = parser.parse_args()
    path = publish_score_table(
        args.table_id,
        args.legacy_cache,
        noise_ratio=args.noise_ratio,
        lookback_seconds=args.lookback_seconds,
    )
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
