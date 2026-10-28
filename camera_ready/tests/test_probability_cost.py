"""P0-A engineering tests for the paper's probability-to-cost mapping."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import networkx as nx


REPO_ROOT = Path(__file__).resolve().parents[2]
ENGINE_DIR = REPO_ROOT / "4.4"
sys.path.insert(0, str(ENGINE_DIR))

from engine_llm_trace_44 import (  # noqa: E402
    SEMANTIC_PROB_EPS,
    edge_neg_log_weight,
)


class ProbabilityCostTests(unittest.TestCase):
    def test_higher_probability_has_lower_cost(self) -> None:
        self.assertGreater(edge_neg_log_weight(0.1), edge_neg_log_weight(0.9))

    def test_grid_is_strictly_decreasing(self) -> None:
        probabilities = [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
        costs = [edge_neg_log_weight(p) for p in probabilities]
        self.assertTrue(all(a > b for a, b in zip(costs, costs[1:])))

    def test_boundary_scores_are_clipped_and_finite(self) -> None:
        low = edge_neg_log_weight(0.0)
        high = edge_neg_log_weight(1.0)
        self.assertTrue(math.isfinite(low) and math.isfinite(high))
        self.assertAlmostEqual(low, -math.log(SEMANTIC_PROB_EPS), places=12)
        self.assertAlmostEqual(high, -math.log(1.0 - SEMANTIC_PROB_EPS), places=12)
        self.assertGreaterEqual(low, 0.0)
        self.assertGreaterEqual(high, 0.0)

    def test_non_finite_scores_are_rejected(self) -> None:
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    edge_neg_log_weight(bad)

    def test_out_of_range_scores_are_rejected(self) -> None:
        for bad in (-0.001, 1.001):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    edge_neg_log_weight(bad)

    def test_dijkstra_prefers_higher_probability_product(self) -> None:
        graph = nx.DiGraph()
        for u, v, p in (
            ("s", "high", 0.9),
            ("high", "t", 0.8),
            ("s", "low", 0.5),
            ("low", "t", 0.5),
        ):
            graph.add_edge(u, v, probability=p, weight=edge_neg_log_weight(p))
        self.assertEqual(
            nx.shortest_path(graph, "s", "t", weight="weight"),
            ["s", "high", "t"],
        )

    def test_path_cost_equals_negative_log_product(self) -> None:
        probabilities = [0.88, 0.91, 0.73]
        additive_cost = sum(edge_neg_log_weight(p) for p in probabilities)
        product_cost = -math.log(math.prod(probabilities))
        self.assertAlmostEqual(additive_cost, product_cost, places=12)


if __name__ == "__main__":
    unittest.main(verbosity=2)
