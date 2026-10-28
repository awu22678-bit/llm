# -*- coding: utf-8 -*-
"""Anti-cheat proof: delete one checklist attack row; event must remain with is_attack=false."""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path


def normalize_cmd(c: str) -> str:
    return re.sub(r"\s+", " ", (c or "").replace("-sS ", "").strip())


def event_matches_row(event: dict, row: dict) -> bool:
    if row.get("user") and row["user"] != event.get("user"):
        return False
    a, b = row.get("action", ""), event.get("action", "")
    if a and a != b and not ({a, b} <= {"file_transfer", "stage_to_public_web"}):
        return False
    cmd_e = event.get("command", "")
    cmd_c = row.get("command", "")
    if not cmd_c:
        return a == b
    if cmd_c in cmd_e or normalize_cmd(cmd_c) in normalize_cmd(cmd_e):
        return True
    frag = cmd_c[:48]
    if len(frag) >= 12 and frag in cmd_e:
        return True
    keys = [k for k in re.findall(r"[A-Za-z0-9_./-]+", cmd_c) if len(k) >= 5]
    hits = sum(1 for k in keys if k in cmd_e)
    return hits >= max(1, min(2, (len(keys) + 1) // 2)) if keys else False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", type=Path, required=True)
    ap.add_argument("--checklist", type=Path, required=True)
    ap.add_argument("--annotate-script", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    rows = list(csv.DictReader(args.checklist.open(encoding="utf-8-sig")))
    rows = [{(k.lstrip("\ufeff").strip()): v for k, v in r.items() if k} for r in rows]
    atk = [r for r in rows if str(r.get("is_attack", "")).strip().lower() in ("1", "true", "yes")]
    if not atk:
        raise SystemExit("no attack rows")
    # prefer distinctive last hop (transfer/stage)
    prefer = [r for r in atk if r.get("action") in ("file_transfer", "stage_to_public_web", "file_archive")]
    victim = prefer[-1] if prefer else atk[-1]

    tmp_chk = args.checklist.with_suffix(".anticheat.csv")
    kept = [r for r in rows if r.get("eid") != victim.get("eid")]
    with tmp_chk.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(kept)

    out_ann = args.out.with_suffix(".annotated.jsonl")
    subprocess.check_call([
        sys.executable, str(args.annotate_script),
        "--events", str(args.events),
        "--checklist", str(tmp_chk),
        "--out", str(out_ann),
    ])
    events = [json.loads(l) for l in args.events.read_text(encoding="utf-8").splitlines() if l.strip()]
    anns = [json.loads(l) for l in out_ann.read_text(encoding="utf-8").splitlines() if l.strip()]
    still = [e for e in events if event_matches_row(e, victim)]
    labeled_false = [a for a in anns if event_matches_row(a, victim) and not a.get("is_attack")]
    proof = {
        "victim_eid": victim.get("eid"),
        "victim_command": victim.get("command"),
        "events_still_present": len(still) > 0,
        "annotated_is_attack_false": len(labeled_false) > 0,
        "n_events": len(events),
        "n_annotated": len(anns),
        "n_still": len(still),
        "n_labeled_false": len(labeled_false),
        "pass": len(still) > 0 and len(labeled_false) > 0 and len(events) == len(anns),
    }
    args.out.write_text(json.dumps(proof, indent=2), encoding="utf-8")
    print(json.dumps(proof, indent=2))
    if not proof["pass"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
