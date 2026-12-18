"""P0-D tests for immutable experiment artifacts."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from camera_ready.artifacts import ImmutableRun, sha256_file, verify_run_directory


def _tree_hashes(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): sha256_file(path)
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


class ArtifactTests(unittest.TestCase):
    def test_complete_run_verifies_and_cannot_be_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.py"
            source.write_text("print('source')\n", encoding="utf-8")
            with ImmutableRun(root, "run-001") as run:
                run.write_json("prediction.json", {"path": ["a", "b"]})
                final = run.finalize(
                    mode="unit-test",
                    configuration={"seed": 7},
                    source_files=[source],
                )
            verify_run_directory(final)
            before = _tree_hashes(final)
            with self.assertRaises(FileExistsError):
                with ImmutableRun(root, "run-001"):
                    pass
            self.assertEqual(before, _tree_hashes(final))

    def test_failed_run_is_not_marked_complete(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(RuntimeError, "deliberate"):
                with ImmutableRun(root, "run-failed") as run:
                    run.write_json("partial.json", {"value": 1})
                    raise RuntimeError("deliberate")
            failed = root / "run-failed.failed"
            failure = json.loads((failed / "failure_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(failure["status"], "failed")
            self.assertFalse((failed / "manifest.json").exists())

    def test_path_traversal_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(ValueError):
                with ImmutableRun(root, "run-traversal") as run:
                    run.write_json("../escape.json", {})

    def test_secret_canary_cannot_be_published(self) -> None:
        canary = "P0_SECRET_CANARY_DO_NOT_RECORD"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.py"
            source.write_text("pass\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "secret value detected"):
                with ImmutableRun(root, "run-secret", secret_values=(canary,)) as run:
                    run.write_json("bad.json", {"value": canary})
                    run.finalize(
                        mode="unit-test",
                        configuration={},
                        source_files=[source],
                    )
            failure_text = (root / "run-secret.failed" / "failure_manifest.json").read_text(
                encoding="utf-8"
            )
            self.assertNotIn(canary, failure_text)
            self.assertNotIn('"status":"complete"', failure_text)
            for path in (root / "run-secret.failed").rglob("*"):
                if path.is_file():
                    self.assertNotIn(canary.encode("utf-8"), path.read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
