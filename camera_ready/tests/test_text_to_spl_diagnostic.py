"""Tests for the label-isolated Text-to-SPL diagnostic."""

from __future__ import annotations

import unittest

from camera_ready.recompute_text_to_spl_diagnostic import summarize_rows


class TextToSplDiagnosticTests(unittest.TestCase):
    def test_first_attempt_and_repair_assisted_results_are_separate(self) -> None:
        rows = [
            {
                "baseline": "2",
                "difficulty": "hard",
                "markov_iters": "0",
                "overall_valid": "True",
            },
            {
                "baseline": "2",
                "difficulty": "hard",
                "markov_iters": "1",
                "overall_valid": "True",
            },
            {
                "baseline": "2",
                "difficulty": "hard",
                "markov_iters": "3",
                "overall_valid": "False",
            },
            {
                "baseline": "1",
                "difficulty": "hard",
                "markov_iters": "0",
                "overall_valid": "True",
            },
        ]
        result = summarize_rows(rows)
        self.assertEqual(result["hard"]["rows"], 3)
        self.assertEqual(result["hard"]["first_attempt_successes"], 1)
        self.assertEqual(result["hard"]["repair_attempts"], 2)
        self.assertEqual(result["hard"]["repair_assisted_successes"], 1)
        self.assertEqual(result["hard"]["final_successes"], 2)

    def test_missing_baseline_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            summarize_rows([], baseline="2")


if __name__ == "__main__":
    unittest.main(verbosity=2)
