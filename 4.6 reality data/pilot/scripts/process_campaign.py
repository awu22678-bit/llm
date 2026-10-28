# -*- coding: utf-8 -*-
"""Post-capture pipeline for one campaign: ingest->annotate->graph->hub->anticheat."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd), flush=True)
    subprocess.check_call(cmd)


def main(cid: str) -> None:
    cdir = ROOT / "raw" / cid
    meta = json.loads((cdir / "meta.json").read_text(encoding="utf-8-sig"))
    # ingest window: benign start to now+pad, or meta fields
    start = meta.get("W_ingest_start_utc") or meta.get("T_attack_start_utc")
    if isinstance(start, dict):
        start = start.get("value") or start.get("Value") or ""
    end = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(start, str):
        start = start.strip().replace("+00:00", "Z")
        if "." in start:
            # 2026-07-12T03:56:15.5659058Z -> second precision
            start = start.split(".")[0] + "Z"
        if not start.endswith("Z") and "T" in start:
            start = start + "Z"
    if not isinstance(start, str) or not start:
        raise SystemExit(f"{cid}: bad W_ingest_start_utc in meta.json")

    events = cdir / "events.jsonl"
    ann = cdir / "events_annotated.jsonl"
    graph = cdir / "graph.json"
    gt = cdir / "gt.json"
    hub = cdir / "hub_check.json"
    anti = cdir / "anticheat_proof.json"
    chk = cdir / "gt_checklist.csv"

    run([sys.executable, str(SCRIPTS / "ingest_window.py"),
         "--campaign", cid, "--start-iso", start, "--end-iso", end, "--out", str(events)])
    run([sys.executable, str(SCRIPTS / "annotate_gt.py"),
         "--events", str(events), "--checklist", str(chk), "--out", str(ann)])
    run([sys.executable, str(SCRIPTS / "build_pilot_graph.py"),
         "--events", str(ann), "--out-g", str(graph), "--out-gt", str(gt)])
    # hub check write json even on fail
    try:
        out = subprocess.check_output([
            sys.executable, str(SCRIPTS / "check_hub.py"), "--graph", str(graph), "--min-degree", "4"
        ], text=True, stderr=subprocess.STDOUT)
        hub.write_text(out, encoding="utf-8")
        print(out)
    except subprocess.CalledProcessError as e:
        hub.write_text(e.output or str(e), encoding="utf-8")
        print("hub check failed (recorded)", e.output)
    try:
        run([sys.executable, str(SCRIPTS / "anticheat_proof.py"),
             "--events", str(events), "--checklist", str(chk),
             "--annotate-script", str(SCRIPTS / "annotate_gt.py"), "--out", str(anti)])
    except subprocess.CalledProcessError as e:
        print("anticheat failed", e)
        if not anti.exists():
            anti.write_text(json.dumps({"pass": False, "error": str(e)}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    for c in sys.argv[1:] or ["p1", "p2", "p3"]:
        main(c)
