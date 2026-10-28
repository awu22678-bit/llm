"""Tests for the strict archival Text-to-SPL audit boundary."""

from __future__ import annotations

import unittest

from camera_ready.strict_text_to_spl_audit import _template_report, gt_free_t0_replay, summarize_group


def _row(*, iters: int, overall: str, syntax: str = "True", gt: str = "", oracle: str = "") -> dict[str, str]:
    return {
        "markov_iters": str(iters),
        "overall_valid": overall,
        "syntax_valid": syntax,
        "semantic_valid": overall,
        "gt_valid": gt,
        "rule_valid": gt,
        "oracle_valid": oracle,
        "error_category": "none" if overall == "True" else "semantic_rule",
        "target_type": "sql",
        "generated_code_t0": "```sql SELECT * FROM auth_4a_log; ```",
    }


class StrictTextToSPLAuditTests(unittest.TestCase):
    def test_first_attempt_uses_all_rows_as_denominator_and_keeps_oracle_separate(self) -> None:
        rows = [_row(iters=0, overall="True", gt="True", oracle="False"), _row(iters=1, overall="True")]
        result = summarize_group(rows)
        self.assertEqual(result["first_attempt_overall"], {"count": 1, "denominator": 2, "rate": 0.5})
        self.assertEqual(result["final_overall"]["count"], 2)
        self.assertEqual(result["t0_oracle_valid"]["false"], 1)
        self.assertEqual(result["validator_disagreement_t0"]["sqlite_oracle"]["overall_true_oracle_false"], 1)

    def test_template_report_uses_generated_code_only(self) -> None:
        rows = [
            {**_row(iters=0, overall="True"), "generated_code_t0": "```sql SELECT * FROM t WHERE id=1; ```"},
            {**_row(iters=0, overall="False"), "generated_code_t0": "```sql SELECT * FROM t WHERE id=2; ```"},
        ]
        report = _template_report(rows)
        self.assertEqual(report["template_count"], 1)
        self.assertEqual(report["templates"][0]["first_attempt_successes"], 1)

    def test_gt_free_replay_declares_no_ground_truth_or_api(self) -> None:
        row = _row(iters=0, overall="True", gt="False", oracle="False")
        row.update({"intent": "query", "ground_truth_logic": "SHOULD_NOT_BE_READ"})
        result = gt_free_t0_replay([row])
        self.assertFalse(result["uses_ground_truth_logic"])
        self.assertEqual(result["api_calls"], 0)
        self.assertEqual(result["rows"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
