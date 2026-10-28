# -*- coding: utf-8 -*-
"""Machine gate for Mini-Range steps. Exit 0=PASS, 2=FAIL."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATES = ROOT / "gates" / "gates.json"


def parse_iso(s: str) -> datetime:
    s = s.strip().replace("Z", "+00:00")
    return datetime.fromisoformat(s)


def container_up(name: str) -> bool:
    try:
        out = subprocess.check_output(
            ["docker", "inspect", "-f", "{{.State.Running}}", name],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return out.lower() == "true"
    except Exception:
        return False


def check_step(step: str, cfg: dict) -> list[str]:
    fails: list[str] = []
    for rel in cfg.get("require_files", []):
        p = ROOT / rel
        if not p.exists():
            fails.append(f"missing file: {rel}")
    for rel, needles in cfg.get("require_file_contains", {}).items():
        p = ROOT / rel
        if not p.exists():
            fails.append(f"missing file for contains: {rel}")
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for n in needles:
            if n not in text:
                fails.append(f"{rel} missing text: {n}")
    for name in cfg.get("require_containers", []):
        if not container_up(name):
            fails.append(f"container not running: {name}")
    for rel, mn in cfg.get("require_log_min_bytes", {}).items():
        p = ROOT / rel
        if not p.exists() or p.stat().st_size < int(mn):
            fails.append(f"log too small/missing: {rel} < {mn} bytes")
    frs = cfg.get("forbid_unstamped_paths")
    if frs is None and cfg.get("forbid_unstamped_accepted_ratio"):
        frs = [cfg["forbid_unstamped_accepted_ratio"]]
    for fr in frs or []:
        p = ROOT / fr["path"]
        max_u = int(fr.get("max_unstamped_accepted", 0))
        if p.exists():
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            unstamped = sum(1 for ln in lines if ln.startswith("Accepted "))
            if unstamped > max_u:
                fails.append(
                    f"{fr['path']} has {unstamped} unstamped Accepted lines (max {max_u}); truncate/rotate logs"
                )
    sec = cfg.get("require_benign_elapsed_sec")
    if sec is not None:
        start_f = ROOT / "raw" / "benign_start_iso.txt"
        if not start_f.exists():
            fails.append("missing raw/benign_start_iso.txt")
        else:
            try:
                start = parse_iso(start_f.read_text(encoding="utf-8").strip())
                if start.tzinfo is None:
                    start = start.replace(tzinfo=timezone.utc)
                elapsed = (datetime.now(timezone.utc) - start.astimezone(timezone.utc)).total_seconds()
                if elapsed < float(sec):
                    fails.append(f"benign elapsed {elapsed:.0f}s < required {sec}s")
            except Exception as e:
                fails.append(f"bad benign_start_iso: {e}")
    for rel in cfg.get("require_json_true", []) or []:
        p = ROOT / rel
        if not p.exists():
            fails.append(f"missing json: {rel}")
            continue
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
            if not obj.get("pass"):
                fails.append(f"{rel} pass!=true")
        except Exception as e:
            fails.append(f"bad json {rel}: {e}")
    csv_cols = cfg.get("require_csv_nonempty_cols") or {}
    for rel, cols in csv_cols.items():
        p = ROOT / rel
        if not p.exists():
            fails.append(f"missing csv: {rel}")
            continue
        import csv as _csv
        with p.open(encoding="utf-8") as f:
            rows = list(_csv.DictReader(f))
        if not rows:
            fails.append(f"{rel} empty")
            continue
        for col in cols:
            for i, row in enumerate(rows):
                v = (row.get(col) or "").strip()
                if v == "":
                    fails.append(f"{rel} row{i} empty col {col}")
    note_forbid = cfg.get("forbid_csv_note_contains") or {}
    for rel, needles in note_forbid.items():
        p = ROOT / rel
        if not p.exists():
            continue
        import csv as _csv
        with p.open(encoding="utf-8") as f:
            rows = list(_csv.DictReader(f))
        for i, row in enumerate(rows):
            note = (row.get("Note") or "").lower()
            for n in needles:
                if n.lower() in note:
                    fails.append(f"{rel} row{i} Note contains forbidden: {n}")
    return fails


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True, help="0..6 or all")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    data = json.loads(GATES.read_text(encoding="utf-8"))
    steps = data["steps"]
    targets = list(steps.keys()) if args.step == "all" else [str(args.step)]
    report = {}
    any_fail = False
    for s in targets:
        if s not in steps:
            report[s] = {"status": "FAIL", "fails": [f"unknown step {s}"]}
            any_fail = True
            continue
        fails = check_step(s, steps[s])
        status = "PASS" if not fails else "FAIL"
        if fails:
            any_fail = True
        report[s] = {"status": status, "title": steps[s].get("title"), "fails": fails}
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for s, r in report.items():
            print(f"STEP {s} [{r['status']}] {r.get('title')}")
            for f in r.get("fails") or []:
                print(f"  - {f}")
    return 2 if any_fail else 0


if __name__ == "__main__":
    sys.exit(main())
