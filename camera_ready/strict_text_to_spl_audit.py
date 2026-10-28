"""Strict, offline audit of the archived Text-to-SPL evaluation rows.

The evaluator never uses ``ground_truth_logic`` to decide a prediction.  It
reports the archived first-attempt flag, final/repair-assisted flag, rule/GT
validator fields, and SQLite-oracle outcomes as separate quantities.  This is
important because the historical CSV mixes final-row fields with t=0 output
and because the Full prototype is not a pure RAG-only ablation.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

from camera_ready.artifacts import ImmutableRun, sha256_file


REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_DIR = REPO_ROOT / "4.2"
if str(VALIDATOR_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATOR_DIR))
from semantic_validator import SemanticValidator  # noqa: E402

DEFAULT_MAIN = REPO_ROOT / "4.2" / "experiment_results_v2.csv"
DEFAULT_STRESS = REPO_ROOT / "4.2" / "experiment_results_stress.csv"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _bool_or_none(value: object) -> bool | None:
    text = str(value).strip().lower()
    if text == "true":
        return True
    if text == "false":
        return False
    return None


def _iteration(row: dict[str, str]) -> int:
    try:
        return int(str(row.get("markov_iters", "0")).strip())
    except ValueError:
        return -1


def _code_from_t0(raw: object) -> str:
    text = str(raw or "").strip()
    match = re.search(r"```(?:sql|spl|splunk)?\s*(.*?)```", text, re.IGNORECASE | re.DOTALL)
    return (match.group(1) if match else text).strip()


def normalize_template(row: dict[str, str]) -> str:
    """Normalize only generated code, not intent or ground-truth labels."""
    code = _code_from_t0(row.get("generated_code_t0", ""))
    code = re.sub(r"--[^\n]*|#[^\n]*", " ", code)
    code = re.sub(r"'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"", "<LIT>", code)
    code = re.sub(r"\b\d+(?:\.\d+)?\b", "<NUM>", code)
    code = re.sub(r"\s+", " ", code).strip().lower()
    return f"{str(row.get('target_type', '')).strip().lower()}::{code}"


def _tri_state_counts(rows: Iterable[dict[str, str]], field: str) -> dict[str, int]:
    counts = {"true": 0, "false": 0, "skip_or_unknown": 0}
    for row in rows:
        value = _bool_or_none(row.get(field, ""))
        if value is True:
            counts["true"] += 1
        elif value is False:
            counts["false"] += 1
        else:
            counts["skip_or_unknown"] += 1
    return counts


def _rates(count: int, denominator: int) -> dict[str, float | int]:
    return {"count": count, "denominator": denominator, "rate": count / denominator if denominator else None}


def summarize_group(rows: list[dict[str, str]]) -> dict:
    if not rows:
        raise ValueError("cannot summarize an empty group")
    t0_rows = [row for row in rows if _iteration(row) == 0]
    t0_overall = sum(_bool_or_none(row.get("overall_valid")) is True for row in t0_rows)
    final_overall = sum(_bool_or_none(row.get("overall_valid")) is True for row in rows)
    t0_syntax = sum(_bool_or_none(row.get("syntax_valid")) is True for row in t0_rows)
    t0_semantic = sum(_bool_or_none(row.get("semantic_valid")) is True for row in t0_rows)
    t0_rule = _tri_state_counts(t0_rows, "rule_valid")
    t0_gt = _tri_state_counts(t0_rows, "gt_valid")
    t0_oracle = _tri_state_counts(t0_rows, "oracle_valid")
    gt_disagreement = {
        "overall_true_gt_false": sum(
            _bool_or_none(row.get("overall_valid")) is True
            and _bool_or_none(row.get("gt_valid")) is False
            for row in t0_rows
        ),
        "overall_false_gt_true": sum(
            _bool_or_none(row.get("overall_valid")) is False
            and _bool_or_none(row.get("gt_valid")) is True
            for row in t0_rows
        ),
    }
    oracle_disagreement = {
        "overall_true_oracle_false": sum(
            _bool_or_none(row.get("overall_valid")) is True
            and _bool_or_none(row.get("oracle_valid")) is False
            for row in t0_rows
        ),
        "overall_false_oracle_true": sum(
            _bool_or_none(row.get("overall_valid")) is False
            and _bool_or_none(row.get("oracle_valid")) is True
            for row in t0_rows
        ),
    }
    return {
        "rows": len(rows),
        "t0_rows": len(t0_rows),
        "repair_rows": len(rows) - len(t0_rows),
        "first_attempt_overall": _rates(t0_overall, len(rows)),
        "first_attempt_overall_conditional_on_t0": _rates(t0_overall, len(t0_rows)),
        "final_overall": _rates(final_overall, len(rows)),
        "t0_syntax": _rates(t0_syntax, len(t0_rows)),
        "t0_semantic": _rates(t0_semantic, len(t0_rows)),
        "t0_rule_valid": t0_rule,
        "t0_gt_valid": t0_gt,
        "t0_oracle_valid": t0_oracle,
        "validator_disagreement_t0": {
            "ground_truth": gt_disagreement,
            "sqlite_oracle": oracle_disagreement,
        },
        "t0_error_categories": dict(sorted(Counter(str(row.get("error_category", "")) for row in t0_rows).items())),
    }


def _by_difficulty(rows: list[dict[str, str]]) -> dict[str, dict]:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[str(row.get("difficulty", "unknown"))].append(row)
    return {difficulty: summarize_group(groups[difficulty]) for difficulty in sorted(groups)}


def _template_report(rows: list[dict[str, str]]) -> dict:
    templates: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        templates[normalize_template(row)].append(row)
    records = []
    for template, grouped in sorted(templates.items()):
        t0_success = sum(_iteration(row) == 0 and _bool_or_none(row.get("overall_valid")) is True for row in grouped)
        final_success = sum(_bool_or_none(row.get("overall_valid")) is True for row in grouped)
        digest = hashlib.sha256(template.encode("utf-8")).hexdigest()[:12]
        records.append({
            "template_id": digest,
            "target_type": str(grouped[0].get("target_type", "")),
            "rows": len(grouped),
            "first_attempt_successes": t0_success,
            "first_attempt_rate": t0_success / len(grouped),
            "final_successes": final_success,
            "final_rate": final_success / len(grouped),
            "representative_normalized_code": template,
        })
    return {
        "template_count": len(records),
        "fully_failed_first_attempt_templates": sum(row["first_attempt_successes"] == 0 for row in records),
        "macro_first_attempt_rate": (
            sum(row["first_attempt_rate"] for row in records) / len(records) if records else None
        ),
        "templates": records,
    }


def gt_free_t0_replay(rows: list[dict[str, str]]) -> dict:
    """Replay archived t=0 code through the rule validator without GT.

    This is an evaluator-boundary check, not a new model generation run. The
    archived natural-language intent and generated code are the only inputs;
    ``ground_truth_logic`` and all stored GT/oracle fields are deliberately
    ignored. Back-translation has no client in this mode, so no API call is
    possible and the rule validator is the sole decision signal.
    """
    t0_rows = [row for row in rows if _iteration(row) == 0]
    validator = SemanticValidator(client=None)
    valid = 0
    rule_true = 0
    failures = 0
    error_categories: Counter[str] = Counter()
    for row in t0_rows:
        try:
            is_valid, _issues, info = validator.validate(
                str(row.get("intent", "")),
                _code_from_t0(row.get("generated_code_t0", "")),
                str(row.get("target_type", "")),
                ground_truth_logic="",
            )
            valid += bool(is_valid)
            rule_true += info.get("rule_valid") is True
            error_categories[str(info.get("error_category", "unknown"))] += 1
        except Exception as exc:  # pragma: no cover - defensive audit path
            failures += 1
            error_categories[type(exc).__name__] += 1
    return {
        "rows": len(t0_rows),
        "rule_only_successes": valid,
        "rule_only_rate": valid / len(t0_rows) if t0_rows else None,
        "rule_valid_true": rule_true,
        "exceptions": failures,
        "error_categories": dict(sorted(error_categories.items())),
        "uses_ground_truth_logic": False,
        "api_calls": 0,
    }


def _dataset_report(rows: list[dict[str, str]], *, name: str) -> dict:
    baselines: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        baselines[str(row.get("baseline", ""))].append(row)
    baseline_report = {}
    for baseline, grouped in sorted(baselines.items()):
        baseline_report[baseline] = {
            "baseline_name": str(grouped[0].get("baseline_name", "")),
            "by_difficulty": _by_difficulty(grouped),
            "all": summarize_group(grouped),
            "target_type_counts": dict(sorted(Counter(str(row.get("target_type", "")) for row in grouped).items())),
            "template_report": _template_report(grouped),
            "gt_free_t0_replay": gt_free_t0_replay(grouped),
        }
    schema_signature = sorted({str(row.get("target_type", "")).strip().lower() for row in rows})
    return {
        "name": name,
        "rows": len(rows),
        "schema_signature": schema_signature,
        "baselines": baseline_report,
    }


def audit(main_rows: list[dict[str, str]], stress_rows: list[dict[str, str]]) -> dict:
    main_templates = {normalize_template(row) for row in main_rows if str(row.get("baseline")) == "2"}
    stress_templates = {normalize_template(row) for row in stress_rows if str(row.get("baseline")) == "2"}
    return {
        "scope": {
            "generation_boundary": "archived generated_code_t0 rows; no new model calls",
            "primary_metric": "overall_valid at markov_iters=0 divided by all cases",
            "repair_metric": "final overall_valid reported separately",
            "ground_truth_logic_used_for_generation": "not re-run here; archived provenance is not an independent regeneration",
            "gt_free_replay": "archived generated_code_t0 replayed through rule-only validator with ground_truth_logic='' and no client",
            "validator_note": "gt_valid, rule_valid, and oracle_valid are audit fields, not interchangeable labels",
        },
        "datasets": {
            "main": _dataset_report(main_rows, name="main"),
            "stress": _dataset_report(stress_rows, name="stress"),
        },
        "template_generalization": {
            "main_full_prototype_template_count": len(main_templates),
            "stress_full_prototype_template_count": len(stress_templates),
            "intersection_count": len(main_templates & stress_templates),
            "intersection_is_empty": not (main_templates & stress_templates),
            "interpretation": "template-varied internal stress diagnostic with shared normalized skeletons; not a public or enterprise-schema benchmark",
        },
        "schema_generalization": {
            "main_schema_signature": sorted({str(row.get("target_type", "")).strip().lower() for row in main_rows}),
            "stress_schema_signature": sorted({str(row.get("target_type", "")).strip().lower() for row in stress_rows}),
            "schema_sets_equal": sorted({str(row.get("target_type", "")).strip().lower() for row in main_rows})
            == sorted({str(row.get("target_type", "")).strip().lower() for row in stress_rows}),
            "interpretation": "stress rows use the same two target schemas and validator; no external-schema claim is permitted",
        },
        "ablation_label": {
            "baseline_1": "+Schema (M_schema)",
            "baseline_2": "Full prototype (M_schema + K_rag + hard constraints + keyword-triggered JOIN template)",
            "pure_rag_causal_comparison": False,
        },
    }


def publish(
    run_id: str,
    main_csv: Path,
    stress_csv: Path,
) -> Path:
    main_csv = main_csv.resolve()
    stress_csv = stress_csv.resolve()
    result = audit(read_rows(main_csv), read_rows(stress_csv))
    result["input_sha256"] = {
        "main_csv": sha256_file(main_csv),
        "stress_csv": sha256_file(stress_csv),
    }
    run_root = REPO_ROOT / "camera_ready" / "artifacts" / "runs"
    source_files = [
        Path(__file__).resolve(),
        REPO_ROOT / "4.2" / "semantic_validator.py",
        REPO_ROOT / "4.2" / "run_hetero_exp.py",
    ]
    with ImmutableRun(run_root, run_id) as run:
        run.write_json("results/strict_text_to_spl_audit.json", result)
        return run.finalize(
            mode="reviewer-r14-strict-text-to-spl-audit",
            configuration={
                "primary_baseline": "2",
                "first_attempt_definition": "markov_iters==0 and overall_valid==True, denominator=all rows",
                "template_normalization": "generated_code_t0 only; literals/numbers/whitespace normalized",
                "api_calls": 0,
            },
            source_files=source_files,
            input_files=[main_csv, stress_csv],
            metadata={
                "claim_scope": "strict archival diagnostic; no public benchmark or enterprise-schema generalization",
                "main_sha256": result["input_sha256"]["main_csv"],
                "stress_sha256": result["input_sha256"]["stress_csv"],
            },
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--main-csv", type=Path, default=DEFAULT_MAIN)
    parser.add_argument("--stress-csv", type=Path, default=DEFAULT_STRESS)
    args = parser.parse_args()
    print(publish(args.run_id, args.main_csv, args.stress_csv))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
