"""P0-C deterministic path-selection tests."""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import textwrap
import unittest

import networkx as nx

from camera_ready.canonical_prediction import predict_single_path
from engine_llm_trace_44 import (
    captain_backward_edges,
    semantic_fingerprint_key,
    x_comp_hash,
)


def _attrs(timestamp: float, command: str) -> dict:
    return {
        "timestamp": timestamp,
        "user": "alice",
        "action": "exec",
        "command": command,
        "src": "host-a",
        "dst": "host-b",
    }


NODES = {
    "s": _attrs(1.0, "start"),
    "a": _attrs(2.0, "branch-a"),
    "z": _attrs(2.0, "branch-z"),
    "t": _attrs(3.0, "alert"),
}
EDGES = [("s", "a"), ("a", "t"), ("s", "z"), ("z", "t")]


def _build(seed: int, relabel: dict[str, str] | None = None):
    rng = random.Random(seed)
    mapping = relabel or {node: node for node in NODES}
    graph = nx.DiGraph()
    nodes = list(NODES)
    edges = list(EDGES)
    rng.shuffle(nodes)
    rng.shuffle(edges)
    for node in nodes:
        graph.add_node(mapping[node], **NODES[node])
    for u_id, v_id in edges:
        graph.add_edge(mapping[u_id], mapping[v_id])
    candidates = captain_backward_edges(graph, mapping["t"])
    policy_hash = x_comp_hash(True)
    scores = {
        semantic_fingerprint_key(graph.nodes[u_id], graph.nodes[v_id], policy_hash): 0.8
        for u_id, v_id in candidates
    }
    return graph, candidates, scores, mapping


def _commands(graph: nx.DiGraph, path: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(graph.nodes[node]["command"] for node in path)


class DeterminismTests(unittest.TestCase):
    def test_fifty_insertion_orders_choose_same_observable_path(self) -> None:
        paths = set()
        for seed in range(50):
            graph, candidates, scores, mapping = _build(seed)
            result = predict_single_path(
                graph,
                mapping["t"],
                mapping["s"],
                candidates,
                scores,
                lookback_seconds=10.0,
            )
            paths.add(_commands(graph, result.path_nodes))
        self.assertEqual(paths, {("start", "branch-a", "alert")})

    def test_node_relabelling_preserves_observable_path(self) -> None:
        original, candidates, scores, mapping = _build(3)
        expected = predict_single_path(
            original,
            mapping["t"],
            mapping["s"],
            candidates,
            scores,
            lookback_seconds=10.0,
        )
        renamed = {"s": "node-91", "a": "node-07", "z": "node-02", "t": "node-44"}
        graph2, candidates2, scores2, mapping2 = _build(17, renamed)
        actual = predict_single_path(
            graph2,
            mapping2["t"],
            mapping2["s"],
            candidates2,
            scores2,
            lookback_seconds=10.0,
        )
        self.assertEqual(
            _commands(original, expected.path_nodes),
            _commands(graph2, actual.path_nodes),
        )

    def test_python_hash_seeds_produce_identical_path_json(self) -> None:
        code = textwrap.dedent(
            """
            import json
            from camera_ready.tests.test_determinism import _build, _commands
            from camera_ready.canonical_prediction import predict_single_path
            graph, candidates, scores, mapping = _build(11)
            result = predict_single_path(
                graph, mapping['t'], mapping['s'], candidates, scores,
                lookback_seconds=10.0,
            )
            print(json.dumps({
                'nodes': result.path_nodes,
                'commands': _commands(graph, result.path_nodes),
                'edges': sorted(result.edges),
                'api_calls': result.api_calls,
            }, sort_keys=True, separators=(',', ':')))
            """
        )
        outputs = set()
        for hash_seed in ("0", "1", "7", "42", "12345"):
            env = dict(os.environ)
            env.update(
                {
                    "PYTHONHASHSEED": hash_seed,
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "DRY_RUN": "true",
                    "LLM_API_KEY": "offline-placeholder",
                    "LLM_BASE_URL": "http://127.0.0.1:9/v1",
                    "API_MAX_RETRIES": "1",
                }
            )
            completed = subprocess.run(
                [sys.executable, "-B", "-c", code],
                check=True,
                capture_output=True,
                text=True,
                env=env,
            )
            outputs.add(completed.stdout.strip())
        self.assertEqual(len(outputs), 1, outputs)
        decoded = json.loads(outputs.pop())
        self.assertEqual(decoded["commands"], ["start", "branch-a", "alert"])
        self.assertEqual(decoded["api_calls"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
