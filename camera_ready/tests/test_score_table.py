"""Tests for auditable legacy-score normalization."""

from __future__ import annotations

import unittest

from camera_ready.build_frozen_score_table import normalize_binary_judgment


class ScoreTableTests(unittest.TestCase):
    def test_binary_normalization(self) -> None:
        for source in (0.0, 0.12, 0.499999):
            with self.subTest(source=source):
                self.assertEqual(normalize_binary_judgment(source), 0.12)
        for source in (0.5, 0.88, 1.0):
            with self.subTest(source=source):
                self.assertEqual(normalize_binary_judgment(source), 0.88)

    def test_invalid_legacy_scores_are_rejected(self) -> None:
        for source in (-0.01, 1.01):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    normalize_binary_judgment(source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
