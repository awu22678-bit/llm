"""Regression tests for the R1.3/R1.4 mechanical boundary audit."""

from __future__ import annotations

import unittest

from camera_ready.audit_boundary_findings import prediction_boundary_audit, timestamp_fingerprint_probe


class BoundaryAuditTests(unittest.TestCase):
    def test_timestamp_omission_is_explicitly_detected(self) -> None:
        result = timestamp_fingerprint_probe()
        self.assertTrue(result["prompt_template_exposes_time"])
        self.assertFalse(result["timestamp_in_fingerprint_key"])
        self.assertTrue(result["key_same_when_u_timestamp_changes"])
        self.assertTrue(result["key_same_when_v_timestamp_changes"])

    def test_prediction_boundary_has_no_supervision_parameter(self) -> None:
        result = prediction_boundary_audit()
        self.assertEqual(result["forbidden_parameter_names_found"], [])
        self.assertTrue(result["preselected_edges_supported"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
