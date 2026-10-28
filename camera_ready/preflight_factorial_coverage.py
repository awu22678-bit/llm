"""Read-only coverage audit for the Reviewer 1.3 candidate-scope factorial.

This script deliberately does not call an LLM and does not write a score table.
It computes the full reverse-closure candidate set (``C_E``), the deployed
label-free filtered set (``C_I``), and the alert-relative time-window set
(``C_W``).  The audit is a hard gate: a full-closure frozen semantic run is
valid only when every ``C_E`` fingerprint is present in the legacy cache.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "4.4"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from engine_llm_trace_44 import (
    _alert_time_allowed_nodes,
    captain_backward_edges,
    filter_label_free_candidates,
    semantic_fingerprint_key,
    strip_supervision_labels,
    x_comp_hash,
)
from generate_dataset import build_provenance_graph


DEFAULT_LEGACY = REPO_ROOT / "4.3" / "llm_trace_cache.json"
DEFAULT_CURRENT = (
    REPO_ROOT
    / "camera_ready"
    / "artifacts"
    / "score_tables"
    / "binary-rho3000-from-legacy-20260908T0940"
    / "score_table.json"
)


def _load_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"{path} must contain a JSON object")
    return value


def _fingerprints(graph, edges, policy_hash: str) -> set[str]:
    return {
        semantic_fingerprint_key(graph.nodes[u_id], graph.nodes[v_id], policy_hash)
        for u_id, v_id in edges
    }


def run(*, noise_ratio: int, lookback_seconds: float, legacy_path: Path, current_path: Path) -> dict:
    labelled_graph, annotations = build_provenance_graph(
        noise_ratio=noise_ratio,
        write_raw_logs=False,
    )
    graph = strip_supervision_labels(labelled_graph)
    policy_hash = x_comp_hash(True)
    legacy = _load_object(legacy_path)
    current = _load_object(current_path)

    totals = {
        scope: {"edges": 0, "fingerprints": set(), "truth_edges": 0, "truth_edges_retained": 0}
        for scope in ("C_E", "C_W", "C_I")
    }
    campaigns = []
    for campaign in annotations["campaigns"]:
        alert_node = str(campaign["alert_node"])
        truth = set(campaign["attack_edge_set"])
        c_e = captain_backward_edges(graph, alert_node)
        allowed_nodes = _alert_time_allowed_nodes(graph, alert_node, lookback_seconds)
        c_w = {
            edge for edge in c_e if edge[0] in allowed_nodes and edge[1] in allowed_nodes
        }
        c_i_list, window_drop, causal_drop = filter_label_free_candidates(
            graph, c_e, alert_node, lookback_seconds
        )
        c_i = set(c_i_list)
        scopes = {"C_E": c_e, "C_W": c_w, "C_I": c_i}
        row = {
            "campaign_id": int(campaign["campaign_id"]),
            "alert_node": alert_node,
            "truth_edges": len(truth),
            "scopes": {},
            "window_drop": int(window_drop),
            "causal_drop": int(causal_drop),
        }
        for name, edges in scopes.items():
            fps = _fingerprints(graph, edges, policy_hash)
            totals[name]["edges"] += len(edges)
            totals[name]["fingerprints"].update(fps)
            totals[name]["truth_edges"] += len(truth)
            totals[name]["truth_edges_retained"] += len(truth & edges)
            row["scopes"][name] = {
                "edges": len(edges),
                "fingerprints": len(fps),
                "truth_edges_retained": len(truth & edges),
                "truth_recall": len(truth & edges) / len(truth) if truth else 1.0,
                "missing_legacy": len(fps - set(legacy)),
                "missing_current": len(fps - set(current)),
            }
        campaigns.append(row)

    out_totals = {}
    for name, value in totals.items():
        fps = value["fingerprints"]
        out_totals[name] = {
            "edges_sum_across_campaigns": value["edges"],
            "unique_fingerprints_union": len(fps),
            "missing_legacy_union": len(fps - set(legacy)),
            "missing_current_union": len(fps - set(current)),
            "truth_edge_recall_micro": (
                value["truth_edges_retained"] / value["truth_edges"]
                if value["truth_edges"]
                else 1.0
            ),
        }
    return {
        "configuration": {
            "noise_ratio": noise_ratio,
            "lookback_seconds": lookback_seconds,
            "semantic_context": "X_COMP",
            "candidate_scope_definitions": {
                "C_E": "full reverse closure from each alert",
                "C_W": "C_E restricted only by alert-relative time window",
                "C_I": "deployed label-free filter (time window plus entity anchor)",
            },
        },
        "graph": {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges()},
        "cache_sizes": {
            "legacy_entries": len(legacy),
            "legacy_fp_entries": sum(str(key).startswith("fp|") for key in legacy),
            "current_score_table_entries": len(current),
        },
        "totals": out_totals,
        "campaigns": campaigns,
        "gate": {
            "full_closure_legacy_coverage_100pct": out_totals["C_E"]["missing_legacy_union"] == 0,
            "full_closure_current_table_coverage_100pct": out_totals["C_E"]["missing_current_union"] == 0,
            "causal_drop_total": sum(row["causal_drop"] for row in campaigns),
            "window_drop_total": sum(row["window_drop"] for row in campaigns),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--noise-ratio", type=int, default=3000)
    parser.add_argument("--lookback-seconds", type=float, default=3600.0)
    parser.add_argument("--legacy-cache", type=Path, default=DEFAULT_LEGACY)
    parser.add_argument("--current-score-table", type=Path, default=DEFAULT_CURRENT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(
        noise_ratio=args.noise_ratio,
        lookback_seconds=args.lookback_seconds,
        legacy_path=args.legacy_cache,
        current_path=args.current_score_table,
    )
    payload = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
