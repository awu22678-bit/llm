"""Unit checks for the Reviewer 1.3 candidate-scope intervention."""

from __future__ import annotations

import unittest

import networkx as nx

from camera_ready.canonical_prediction import deterministic_shortest_path, predict_single_path
from camera_ready.run_factorial_attribution import (
    _build_frozen_template,
    _frozen_path,
)
from engine_llm_trace_44 import semantic_fingerprint_key, x_comp_hash


def _event(timestamp: float, command: str) -> dict:
    return {
        "timestamp": timestamp,
        "user": "alice",
        "src": "host-a",
        "dst": "host-b",
        "action": "exec",
        "command": command,
    }


class FactorialAttributionTests(unittest.TestCase):
    def test_template_replay_matches_label_free_predictor(self) -> None:
        graph = nx.DiGraph()
        graph.add_node("s", **_event(10.0, "start"))
        graph.add_node("good", **_event(20.0, "prepare-approved"))
        graph.add_node("bad", **_event(20.0, "unrelated"))
        graph.add_node("t", **_event(30.0, "alert"))
        graph.add_edges_from([("s", "good"), ("good", "t"), ("s", "bad"), ("bad", "t")])
        edges = set(graph.edges)
        policy_hash = x_comp_hash(True)
        scores = {
            semantic_fingerprint_key(graph.nodes[u], graph.nodes[v], policy_hash): (
                0.9 if "good" in (u, v) else 0.4
            )
            for u, v in edges
        }
        prediction = predict_single_path(
            graph,
            "t",
            "s",
            edges,
            scores,
            preselected_edges=edges,
        )
        weighted, pairs = _build_frozen_template(graph, edges, policy_hash)
        replay = _frozen_path(graph, "s", "t", weighted, scores)
        self.assertEqual(replay, prediction.path_nodes)
        self.assertEqual(set(pairs), set(scores))

    def test_template_replay_is_deterministic(self) -> None:
        graph = nx.DiGraph()
        graph.add_node("s", **_event(10.0, "start"))
        graph.add_node("a", **_event(20.0, "a"))
        graph.add_node("t", **_event(30.0, "alert"))
        graph.add_edges_from([("s", "a"), ("a", "t")])
        edges = set(graph.edges)
        policy_hash = x_comp_hash(True)
        scores = {
            semantic_fingerprint_key(graph.nodes[u], graph.nodes[v], policy_hash): 0.8
            for u, v in edges
        }
        weighted, _ = _build_frozen_template(graph, edges, policy_hash)
        first = _frozen_path(graph, "s", "t", weighted, scores)
        second = _frozen_path(graph, "s", "t", weighted, scores)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main(verbosity=2)
