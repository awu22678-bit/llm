"""Tests for deterministic non-LLM baselines."""

from __future__ import annotations

import random
import unittest

import networkx as nx

from camera_ready.experiments import event_type_ip_rule_path, topology_path, uniform_path


def _node(timestamp: float, action: str, command: str) -> dict:
    return {
        "timestamp": timestamp,
        "user": "alice",
        "action": action,
        "command": command,
        "src": "host-a",
        "dst": "host-b",
    }


class BaselineTests(unittest.TestCase):
    def _graph(self, seed: int) -> tuple[nx.DiGraph, list[tuple[str, str]]]:
        nodes = {
            "s": _node(1.0, "ssh_login", "start"),
            "a": _node(2.0, "db_query", "branch-a"),
            "z": _node(2.0, "concurrent_session", "branch-z"),
            "t": _node(3.0, "file_transfer", "alert"),
        }
        edges = [("s", "a"), ("a", "t"), ("s", "z"), ("z", "t")]
        rng = random.Random(seed)
        node_order = list(nodes)
        rng.shuffle(node_order)
        rng.shuffle(edges)
        graph = nx.DiGraph()
        for node in node_order:
            graph.add_node(node, **nodes[node])
        graph.add_edges_from(edges)
        return graph, edges

    def test_baselines_are_insertion_order_invariant(self) -> None:
        for function in (uniform_path, topology_path, event_type_ip_rule_path):
            observed = set()
            for seed in range(30):
                graph, edges = self._graph(seed)
                path, _ = function(graph, edges, "s", "t")
                observed.add(tuple(graph.nodes[node]["command"] for node in path))
            with self.subTest(function=function.__name__):
                self.assertEqual(len(observed), 1)

    def test_event_rule_prefers_attack_likely_action(self) -> None:
        graph, edges = self._graph(4)
        path, _ = event_type_ip_rule_path(graph, edges, "s", "t")
        self.assertEqual(path, ("s", "a", "t"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
