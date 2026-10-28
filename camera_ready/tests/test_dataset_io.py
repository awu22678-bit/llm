"""P0-D tests preventing canonical runs from overwriting legacy raw logs."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parents[2]
ENGINE_DIR = REPO_ROOT / "4.4"
sys.path.insert(0, str(ENGINE_DIR))

from generate_dataset import build_provenance_graph  # noqa: E402


class DatasetIoTests(unittest.TestCase):
    def test_in_memory_build_writes_no_raw_log(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "must-not-exist.jsonl"
            graph, metadata = build_provenance_graph(
                noise_ratio=20,
                write_raw_logs=False,
            )
            self.assertGreater(graph.number_of_nodes(), 0)
            self.assertIsNone(metadata["provenance_raw_log_jsonl"])
            self.assertFalse(target.exists())

    def test_explicit_new_raw_log_path_is_honoured(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "new-run" / "raw.jsonl"
            target.parent.mkdir()
            _, metadata = build_provenance_graph(
                noise_ratio=20,
                raw_log_path=str(target),
                write_raw_logs=True,
            )
            self.assertTrue(target.is_file())
            self.assertEqual(Path(metadata["provenance_raw_log_jsonl"]), target.resolve())

    def test_path_is_rejected_when_writes_are_disabled(self) -> None:
        with self.assertRaises(ValueError):
            build_provenance_graph(
                noise_ratio=20,
                raw_log_path="unused.jsonl",
                write_raw_logs=False,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
