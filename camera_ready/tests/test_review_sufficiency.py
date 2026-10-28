"""Regression tests for the 5.6-sol R1.3/R1.4 sufficiency decision."""

from __future__ import annotations

import json
import unittest

from camera_ready.audit_review_sufficiency import (
    DEFAULT_LEGACY,
    DEFAULT_MAIN,
    DEFAULT_STRESS,
    audit,
)


class ReviewSufficiencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.result = audit(DEFAULT_LEGACY, DEFAULT_MAIN, DEFAULT_STRESS)

    def test_timestamp_v2_is_a_no_score_coverage_gate(self) -> None:
        gate = self.result["r13"]["timestamp_migration_gate"]
        self.assertEqual(gate["decision"], "NO_GO_WITHOUT_RESCORING")
        self.assertGreater(gate["v2_required_keys"], 0)
        self.assertEqual(gate["v2_legacy_cache_hits"], 0)
        self.assertEqual(gate["v2_legacy_cache_missing"], gate["v2_required_keys"])
        self.assertTrue(gate["single_edge_prompt_exposes_time"])
        self.assertFalse(gate["batch_fingerprint_prompt_exposes_time"])

    def test_entity_disconnect_fixture_is_mechanism_only_and_active(self) -> None:
        fixture = self.result["r13"]["entity_disconnect_fixture"]
        self.assertIn("mechanism/regression", fixture["scope"])
        self.assertFalse(fixture["llm_scores_used"])
        self.assertEqual(fixture["api_calls"], 0)
        self.assertEqual(fixture["selected_edges_dropped"], fixture["campaigns"])
        self.assertGreater(fixture["causal_drop_total"], 0)
        self.assertEqual(fixture["C_W_edges_total"], 2818)
        self.assertEqual(fixture["window_drop_total"], 450)
        self.assertLess(fixture["C_I_edges_total"], fixture["C_W_edges_total"])

    def test_sqlite_breakdown_distinguishes_harness_failures(self) -> None:
        oracle = self.result["r14"]["sqlite_oracle"]
        main = oracle["archived"]["main"]
        stress = oracle["archived"]["stress"]
        self.assertEqual(main["rows"], 205)
        self.assertEqual(main["categories"]["weak_witness_pass"], 130)
        self.assertEqual(main["categories"]["seeded_empty_result"], 45)
        self.assertEqual(main["categories"]["harness_missing_bastion_table"], 18)
        self.assertEqual(main["categories"]["complex_skip"], 12)
        self.assertEqual(stress["rows"], 26)
        self.assertEqual(stress["categories"], {"complex_skip": 26})

    def test_sqlite_negative_controls_block_denotation_claim(self) -> None:
        oracle = self.result["r14"]["sqlite_oracle"]
        self.assertEqual(oracle["decision"], "NO_DENOTATION_CLAIM")
        self.assertEqual(oracle["invalid_simple_controls_accepted"], 2)
        self.assertEqual(oracle["invalid_simple_controls_total"], 2)
        probes = {row["name"]: row for row in oracle["negative_controls"]}
        self.assertIsNone(probes["complex_cartesian_negative_control"]["oracle_valid"])
        self.assertEqual(
            probes["simple_gt_join_harness_probe"]["category"],
            "harness_missing_bastion_table",
        )

    def test_audit_is_json_serializable_and_zero_api(self) -> None:
        self.assertEqual(self.result["api_calls"], 0)
        json.dumps(self.result, ensure_ascii=False, sort_keys=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
