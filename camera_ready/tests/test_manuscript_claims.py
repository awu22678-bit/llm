"""Regression checks that bind camera-ready claims to canonical artifacts."""

from __future__ import annotations

import csv
import json
import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
MANUSCRIPT = REPO_ROOT / "llncs_submit" / "main.tex"
RUN_ROOT = (
    REPO_ROOT
    / "camera_ready"
    / "artifacts"
    / "runs"
    / "synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000"
)
TEXT_TO_SPL_RUN_ROOT = (
    REPO_ROOT
    / "camera_ready"
    / "artifacts"
    / "runs"
    / "text-to-spl-label-isolation-20260908T2250"
)
GT_FREE_TEXT_TO_SPL_RUN_ROOT = (
    REPO_ROOT
    / "camera_ready"
    / "artifacts"
    / "runs"
    / "r14-strict-audit-gtfree-20260909T1430"
)
SUFFICIENCY_RUN_ROOT = (
    REPO_ROOT
    / "camera_ready"
    / "artifacts"
    / "runs"
    / "r21-sol-sufficiency-20260909T1720"
)


class ManuscriptClaimTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tex = MANUSCRIPT.read_text(encoding="utf-8")
        with (RUN_ROOT / "results" / "summary.csv").open(
            encoding="utf-8", newline=""
        ) as handle:
            cls.summary = {row["method"]: row for row in csv.DictReader(handle)}
        cls.full_result = json.loads(
            (RUN_ROOT / "results" / "full_result.json").read_text(encoding="utf-8")
        )
        cls.text_to_spl = json.loads(
            (
                TEXT_TO_SPL_RUN_ROOT
                / "results"
                / "text_to_spl_diagnostic.json"
            ).read_text(encoding="utf-8")
        )
        cls.gt_free_text_to_spl = json.loads(
            (
                GT_FREE_TEXT_TO_SPL_RUN_ROOT
                / "results"
                / "strict_text_to_spl_audit.json"
            ).read_text(encoding="utf-8")
        )
        cls.sufficiency = json.loads(
            (
                SUFFICIENCY_RUN_ROOT
                / "results"
                / "review_sufficiency_audit.json"
            ).read_text(encoding="utf-8")
        )

    def test_primary_table_matches_canonical_summary(self) -> None:
        expected_rows = {
            "Uniform": "Uniform & no & 0.88 & 0.88 & 0.88 & 12 & 12",
            "Topology-HubPenalty": (
                "Topology-HubPenalty & no & 0.88 & 0.88 & 0.88 & 12 & 12"
            ),
            "EventTypeIP-Rule": (
                "EventTypeIP-Rule & no & 0.88 & 0.88 & 0.88 & 12 & 12"
            ),
            "LLM-FrozenScores": (
                "LLM-Trace (frozen binary) & yes & 0.92 & 0.92 & 0.92 & 8 & 8"
            ),
        }
        for method, expected_tex in expected_rows.items():
            row = self.summary[method]
            self.assertIn(expected_tex, self.tex)
            expected_f1 = "0.92" if method == "LLM-FrozenScores" else "0.88"
            self.assertEqual(row["f1_micro"], expected_f1)

    def test_counterfactual_text_matches_canonical_result(self) -> None:
        shuffle = self.full_result["shuffle_summary"]
        comparison = self.full_result["llm_vs_event_type_ip_rule"]
        self.assertEqual(shuffle["trials"], 1000)
        self.assertEqual(shuffle["trials_at_or_above_original"], 53)
        self.assertAlmostEqual(
            shuffle["empirical_one_sided_p_plus_one"], 0.053946053946053944
        )
        self.assertEqual(
            (comparison["wins"], comparison["ties"], comparison["losses"]),
            (2, 18, 0),
        )
        for required in (
            "53/1,000",
            "53/1000",
            "$p=0.054$",
            "two wins and 18 ties",
            "2 wins, 18 ties, and 0 losses",
        ):
            self.assertIn(required, self.tex)

    def test_formula_direction_is_explicit_and_old_claims_are_absent(self) -> None:
        self.assertIn(r"w(e)=-\log \widetilde p(e)", self.tex)
        self.assertIn(
            r"By contrast, $-\log(1-p(e))$ would reverse this ordering and is not used",
            self.tex,
        )
        for forbidden in (
            "F1=0.96",
            "30--45",
            r"\caption{DARPA schema",
            "DeepSeek V4-Flash",
            "Qwen2.5-7B-Instruct",
            "100\\% executability",
        ):
            self.assertNotIn(forbidden, self.tex)

    def test_review_boundaries_are_present(self) -> None:
        for required in (
            "do not estimate the LLM's end-to-end contribution",
            "not five independent captures",
            "JOIN-repair trigger derived from ground-truth logic",
            "no independent SOC validation",
            "no analyst study",
            "prompt-injection tests",
        ):
            self.assertIn(required, self.tex)

    def test_text_to_spl_table_uses_label_isolated_recalculation(self) -> None:
        main = self.text_to_spl["main"]
        stress = self.text_to_spl["stress"]["ALL"]
        self.assertEqual(main["ALL"]["first_attempt_successes"], 455)
        self.assertEqual(main["hard"]["first_attempt_successes"], 105)
        self.assertEqual(main["ALL"]["repair_assisted_successes"], 45)
        self.assertEqual(stress["first_attempt_successes"], 64)
        self.assertEqual(stress["repair_assisted_successes"], 10)
        for required in (
            "455/500 rows (91.0\\%)",
            "105/150 (70.0\\%)",
            "64/75 (85.3\\%)",
            "hard (L3) & 150 & 50.0\\% & 70.0\\%",
            "All & 500 & 78.8\\% & 91.0\\%",
            "r14-strict-audit-20260909T1330",
        ):
            self.assertIn(required, self.tex)

    def test_gt_free_replay_is_bound_to_immutable_artifact(self) -> None:
        main = self.gt_free_text_to_spl["datasets"]["main"]["baselines"]
        stress = self.gt_free_text_to_spl["datasets"]["stress"]["baselines"]["2"]
        self.assertEqual(main["1"]["gt_free_t0_replay"]["rule_only_successes"], 350)
        self.assertEqual(main["1"]["gt_free_t0_replay"]["rows"], 496)
        self.assertEqual(main["2"]["gt_free_t0_replay"]["rule_only_successes"], 353)
        self.assertEqual(main["2"]["gt_free_t0_replay"]["rows"], 455)
        self.assertEqual(stress["gt_free_t0_replay"]["rule_only_successes"], 46)
        self.assertEqual(stress["gt_free_t0_replay"]["rows"], 64)
        for required in (
            "350/496 (70.6\\%)",
            "353/455 (77.6\\%)",
            "46/64 (71.9\\%)",
            "r14-strict-audit-gtfree-20260909T1430",
        ):
            self.assertIn(required, self.tex)

    def test_candidate_scope_factorial_claims_are_present(self) -> None:
        for required in (
            r"$C_E$ & 3,268 & 2,905 & 1.000 & 0.880 & 0.920 & +0.040 & 0.88896 & 0.0759",
            r"$C_W$ & 2,818 & 2,506 & 1.000 & 0.880 & 0.920 & +0.040 & 0.88818 & 0.0539",
            "difference-in-differences",
            "C_W=C_I",
        ):
            self.assertIn(required, self.tex)

    def test_evidence_map_separates_primary_and_factorial_runs(self) -> None:
        primary_run = "synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000"
        factorial_run = "r13-factorial-full-20260909T1300"
        self.assertIn(
            "The candidate-scope sensitivity analysis is a separate immutable run",
            self.tex,
        )
        self.assertIn("synthetic-oracle...20260908T1000", self.tex)
        self.assertIn("r13-factorial-full...20260909T1300", self.tex)
        self.assertNotEqual(primary_run, factorial_run)
        response = (REPO_ROOT / "camera_ready" / "RESPONSE_TO_REVIEWERS_DRAFT.md").read_text(
            encoding="utf-8"
        )
        self.assertIn(primary_run, response)
        self.assertIn(factorial_run, response)

    def test_manuscript_uses_reader_facing_revision_language(self) -> None:
        for forbidden in (
            "Reviewer~",
            "submitted version",
            "earlier submitted expression",
            "camera-ready evidence",
        ):
            self.assertNotIn(forbidden, self.tex)
        for required in (
            "A potential upstream-filter confound arises",
            "Candidate-Scope Sensitivity Analysis",
            "does not identify an entity-filter-by-scorer interaction",
        ):
            self.assertIn(required, self.tex)

    def test_entity_and_timestamp_boundaries_match_sufficiency_audit(self) -> None:
        r13 = self.sufficiency["r13"]
        gate = r13["timestamp_migration_gate"]
        fixture = r13["entity_disconnect_fixture"]
        self.assertEqual(gate["v2_required_keys"], 3258)
        self.assertEqual(gate["v2_legacy_cache_hits"], 0)
        self.assertFalse(fixture["llm_scores_used"])
        for required in (
            "zero legacy hits for all 3,258 hypothetical time-sensitive v2 keys",
            "entity-filter interaction remains untested",
            "uses no LLM scores and is not a dataset-level performance result",
        ):
            self.assertIn(required, self.tex)
        for forbidden in (
            "resolves the specific upstream-filter confound",
            "entity filter is fully isolated",
        ):
            self.assertNotIn(forbidden, self.tex)

    def test_sqlite_scope_matches_sufficiency_audit(self) -> None:
        oracle = self.sufficiency["r14"]["sqlite_oracle"]
        main = oracle["archived"]["main"]["categories"]
        stress = oracle["archived"]["stress"]["categories"]
        self.assertEqual(main["weak_witness_pass"], 130)
        self.assertEqual(main["seeded_empty_result"], 45)
        self.assertEqual(main["harness_missing_bastion_table"], 18)
        self.assertEqual(main["complex_skip"], 12)
        self.assertEqual(stress, {"complex_skip": 26})
        for required in (
            "among 205 main Full-prototype $t=0$ SQL rows",
            "130 pass the weak witness",
            "45 return empty on the seed",
            "18 fail because the simple harness omits",
            "all 26 stress Full-prototype $t=0$ SQL rows are skipped",
            "r21-sol-sufficiency-20260909T1720",
        ):
            self.assertIn(required, self.tex)

    def test_manual_numeric_citations_have_matching_bibliography_entries(self) -> None:
        cited = {int(value) for value in re.findall(r"\[(\d+)\]", self.tex)}
        bibliography = {
            int(value) for value in re.findall(r"\\bibitem\{ref(\d+)\}", self.tex)
        }
        self.assertEqual(cited, bibliography)
        self.assertEqual(bibliography, set(range(1, 34)))

    def test_corrected_bibliography_metadata_does_not_regress(self) -> None:
        for required in (
            "DARPA, 2014",
            "Rose S., Borchert O., Mitchell S., Connelly S.",
            "Roth F., Patzke T.",
            "Practical Whole-System Provenance Capture",
            "Qi J., Huang S., Luan Z., Fung C., Yang H., Qian D.",
            "Real-Time Abnormal System Behavior Detection",
            "10.1145/3133956.3134015",
        ):
            self.assertIn(required, self.tex)
        for forbidden in (
            "Dodson D.",
            "Bader J., Ossmann D.",
            "Practical Whole-System Provenance Tracing",
            "Liu Y., Zhang Z., Li L.",
            "Tang P.",
            "10.1145/3133956.3133963",
            "DARPA, 2015",
        ):
            self.assertNotIn(forbidden, self.tex)


if __name__ == "__main__":
    unittest.main(verbosity=2)
