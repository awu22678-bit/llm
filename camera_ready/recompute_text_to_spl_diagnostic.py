"""Recompute a label-isolated Text-to-SPL diagnostic from archived row results."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from typing import Iterable

from camera_ready.artifacts import ImmutableRun


REPO_ROOT = Path(__file__).resolve().parents[1]


def _is_true(value: str) -> bool:
    return str(value).strip().lower() == "true"


def summarize_rows(rows: Iterable[dict[str, str]], *, baseline: str = "2") -> dict:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        if str(row.get("baseline", "")).strip() == baseline:
            groups[str(row.get("difficulty", "unknown"))].append(row)
    if not groups:
        raise ValueError(f"no rows found for baseline {baseline!r}")

    output = {}
    all_rows = []
    for difficulty in sorted(groups):
        group = groups[difficulty]
        all_rows.extend(group)
        first_attempt = sum(
            int(row.get("markov_iters", "0")) == 0
            and _is_true(row.get("overall_valid", ""))
            for row in group
        )
        repair_attempts = sum(int(row.get("markov_iters", "0")) > 0 for row in group)
        repair_successes = sum(
            int(row.get("markov_iters", "0")) > 0
            and _is_true(row.get("overall_valid", ""))
            for row in group
        )
        final_successes = sum(_is_true(row.get("overall_valid", "")) for row in group)
        output[difficulty] = {
            "rows": len(group),
            "first_attempt_successes": first_attempt,
            "first_attempt_rate": first_attempt / len(group),
            "repair_attempts": repair_attempts,
            "repair_assisted_successes": repair_successes,
            "final_successes": final_successes,
            "final_rate": final_successes / len(group),
        }

    first_attempt = sum(
        int(row.get("markov_iters", "0")) == 0
        and _is_true(row.get("overall_valid", ""))
        for row in all_rows
    )
    repair_attempts = sum(int(row.get("markov_iters", "0")) > 0 for row in all_rows)
    repair_successes = sum(
        int(row.get("markov_iters", "0")) > 0
        and _is_true(row.get("overall_valid", ""))
        for row in all_rows
    )
    final_successes = sum(_is_true(row.get("overall_valid", "")) for row in all_rows)
    output["ALL"] = {
        "rows": len(all_rows),
        "first_attempt_successes": first_attempt,
        "first_attempt_rate": first_attempt / len(all_rows),
        "repair_attempts": repair_attempts,
        "repair_assisted_successes": repair_successes,
        "final_successes": final_successes,
        "final_rate": final_successes / len(all_rows),
    }
    return output


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument(
        "--main-csv",
        type=Path,
        default=REPO_ROOT / "4.2" / "experiment_results_v2.csv",
    )
    parser.add_argument(
        "--stress-csv",
        type=Path,
        default=REPO_ROOT / "4.2" / "experiment_results_stress.csv",
    )
    args = parser.parse_args()

    main_csv = args.main_csv.resolve()
    stress_csv = args.stress_csv.resolve()
    result = {
        "scope": (
            "Archived baseline-2 rows that completed at markov_iters=0 are counted "
            "as first-attempt successes. Later successes are reported separately "
            "because the implementation's retry trigger inspects ground_truth_logic."
        ),
        "api_calls": 0,
        "main": summarize_rows(read_rows(main_csv)),
        "stress": summarize_rows(read_rows(stress_csv)),
    }
    run_root = REPO_ROOT / "camera_ready" / "artifacts" / "runs"
    with ImmutableRun(run_root, args.run_id) as run:
        run.write_json("results/text_to_spl_diagnostic.json", result)
        destination = run.finalize(
            mode="text-to-spl-label-isolation-diagnostic",
            configuration={"baseline": "2", "api_calls": 0},
            source_files=[Path(__file__).resolve()],
            input_files=[main_csv, stress_csv],
            metadata={"claim_scope": "diagnostic-only"},
        )
    print(destination)


if __name__ == "__main__":
    main()
