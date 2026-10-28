"""P0-B tests for prediction/evaluation separation and fail-closed inputs."""

from __future__ import annotations

import inspect
import unittest

import networkx as nx

from camera_ready.canonical_prediction import MissingSemanticScoresError, predict_single_path
from engine_llm_trace_44 import (
    captain_backward_edges,
    semantic_fingerprint_key,
    strip_supervision_labels,
    x_comp_hash,
)


def _event(timestamp: float, command: str) -> dict:
    return {
        "timestamp": timestamp,
        "user": "alice",
        "src": "host-a",
        "dst": "host-b",
        "action": "exec",
        "command": command,
    }


def _fixture() -> tuple[nx.DiGraph, set[tuple[str, str]], dict[str, float]]:
    graph = nx.DiGraph()
    graph.add_node("s", **_event(10.0, "start"))
    graph.add_node("good", **_event(20.0, "prepare-approved"))
    graph.add_node("bad", **_event(20.0, "unrelated"))
    graph.add_node("t", **_event(30.0, "alert"))
    graph.add_node("old", **_event(-5000.0, "outside-window"))
    graph.add_edges_from(
        [
            ("s", "good"),
            ("good", "t"),
            ("s", "bad"),
            ("bad", "t"),
            ("old", "t"),
        ]
    )
    candidates = captain_backward_edges(graph, "t")
    policy_hash = x_comp_hash(True)
    scores: dict[str, float] = {}
    for u_id, v_id in candidates:
        probability = 0.9 if "good" in (u_id, v_id) else 0.4
        fingerprint = semantic_fingerprint_key(
            graph.nodes[u_id],
            graph.nodes[v_id],
            policy_hash,
        )
        scores[fingerprint] = probability
    return graph, candidates, scores


class LabelFreePredictionTests(unittest.TestCase):
    def test_predictor_signature_has_no_ground_truth_argument(self) -> None:
        parameters = inspect.signature(predict_single_path).parameters
        for forbidden in ("gt", "ground_truth", "attack_chain", "attack_edge_set"):
            self.assertNotIn(forbidden, parameters)

    def test_alert_relative_window_excludes_old_candidate(self) -> None:
        graph, candidates, scores = _fixture()
        result = predict_single_path(
            graph,
            "t",
            "s",
            candidates,
            scores,
            lookback_seconds=100.0,
        )
        self.assertEqual(result.path_nodes, ("s", "good", "t"))
        self.assertEqual(result.window_drop, 1)
        self.assertNotIn(("old", "t"), result.filtered_edges)
        self.assertEqual(result.api_calls, 0)

    def test_supervision_fields_fail_closed(self) -> None:
        graph, candidates, scores = _fixture()
        graph.nodes["s"]["is_attack"] = True
        graph.edges["s", "good"]["gt_eid"] = "fabricated"
        with self.assertRaisesRegex(ValueError, "supervision fields"):
            predict_single_path(graph, "t", "s", candidates, scores)

    def test_stripped_graph_runs_without_labels(self) -> None:
        graph, candidates, scores = _fixture()
        for node in graph.nodes:
            graph.nodes[node]["is_attack"] = node in {"s", "good", "t"}
        for u_id, v_id in graph.edges:
            graph.edges[u_id, v_id]["is_attack"] = (u_id, v_id) in {
                ("s", "good"),
                ("good", "t"),
            }
        clean = strip_supervision_labels(graph)
        result = predict_single_path(
            clean,
            "t",
            "s",
            candidates,
            scores,
            lookback_seconds=100.0,
        )
        self.assertEqual(result.path_nodes, ("s", "good", "t"))

    def test_missing_endpoints_fail_closed(self) -> None:
        graph, candidates, scores = _fixture()
        with self.assertRaises(ValueError):
            predict_single_path(graph, "missing", "s", candidates, scores)
        with self.assertRaises(ValueError):
            predict_single_path(graph, "t", "missing", candidates, scores)

    def test_offline_score_miss_fails_without_network_fallback(self) -> None:
        graph, candidates, scores = _fixture()
        # Remove a score for an edge that survives the alert-relative window.
        # Popping an arbitrary set element made this regression test flaky when
        # the hash seed selected the already-filtered ``old -> t`` edge.
        missing_fingerprint = semantic_fingerprint_key(
            graph.nodes["s"], graph.nodes["good"], x_comp_hash(True)
        )
        scores.pop(missing_fingerprint)
        with self.assertRaises(MissingSemanticScoresError):
            predict_single_path(
                graph,
                "t",
                "s",
                candidates,
                scores,
                lookback_seconds=100.0,
            )

    def test_preselected_scope_bypasses_filter_and_preserves_exact_edges(self) -> None:
        graph, candidates, scores = _fixture()
        result = predict_single_path(
            graph,
            "t",
            "s",
            candidates,
            scores,
            lookback_seconds=100.0,
            preselected_edges=candidates,
        )
        self.assertEqual(set(result.filtered_edges), candidates)
        self.assertEqual(result.candidate_count, len(candidates))
        self.assertEqual(result.window_drop, 0)
        self.assertEqual(result.causal_drop, 0)

    def test_preselected_scope_must_be_a_graph_edge_subset(self) -> None:
        graph, candidates, scores = _fixture()
        with self.assertRaises(ValueError):
            predict_single_path(
                graph,
                "t",
                "s",
                candidates,
                scores,
                preselected_edges={("s", "missing")},
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
