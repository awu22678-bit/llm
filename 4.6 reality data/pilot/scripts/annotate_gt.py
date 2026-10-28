# -*- coding: utf-8 -*-
"""Post-hoc GT annotation only. Never used during ingest filtering."""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


def is_true(v: str) -> bool:
    return str(v).strip().lower() in ("1", "true", "yes")


def action_ok(a: str, b: str) -> bool:
    if a == b:
        return True
    return {a, b} <= {"file_transfer", "stage_to_public_web"}


def cmd_score(cmd_e: str, cmd_c: str) -> int:
    if not cmd_c:
        return 0
    if cmd_c in cmd_e:
        return 100
    # tolerate curl flag drift: curl -T vs curl -sS -T
    norm_c = re.sub(r"\s+", " ", cmd_c.replace("-sS ", "").strip())
    norm_e = re.sub(r"\s+", " ", cmd_e.replace("-sS ", "").strip())
    if norm_c and norm_c in norm_e:
        return 95
    frag = cmd_c[:48]
    if len(frag) >= 12 and frag in cmd_e:
        return 90
    keys = re.findall(r"[A-Za-z0-9_./-]+", cmd_c)
    keys = [k for k in keys if len(k) >= 5]
    if not keys:
        return 0
    hits = sum(1 for k in keys if k in cmd_e)
    if hits >= max(2, (len(keys) + 1) // 2):
        return 40 + 10 * hits
    if hits >= 1 and any(len(k) >= 10 and k in cmd_e for k in keys):
        return 50
    return 0


def score_pair(event: dict, row: dict) -> int:
    if row.get("user") and row["user"] != event.get("user"):
        return -1
    if row.get("action") and not action_ok(row["action"], event.get("action", "")):
        return -1
    # hop classes: never strong-match on generic Accepted text (pass2 window only)
    if row.get("action") in ("ssh_login", "proxy_connect"):
        return 5
    s = cmd_score(event.get("command", ""), row.get("command", ""))
    if s > 0:
        return s
    if row.get("action") and row.get("user"):
        return 1
    return -1


def assign(events: list[dict], checks: list[dict]) -> tuple:
    atk_rows = [c for c in checks if is_true(c.get("is_attack", ""))]
    # candidates per row
    cands: dict[int, list[tuple[int, int]]] = {i: [] for i in range(len(atk_rows))}
    for ri, row in enumerate(atk_rows):
        for ei, e in enumerate(events):
            sc = score_pair(e, row)
            if sc < 0:
                continue
            cands[ri].append((sc, ei))

    # anchor = best event for last concrete action
    anchor_ts = None
    for ri in range(len(atk_rows) - 1, -1, -1):
        row = atk_rows[ri]
        if row.get("action") in ("ssh_login", "proxy_connect"):
            continue
        strong = [(sc, ei) for sc, ei in cands[ri] if sc >= 40]
        if strong:
            strong.sort(reverse=True)
            anchor_ts = float(events[strong[0][1]]["timestamp"])
            break
    if anchor_ts is None:
        # fallback any strong
        for ri in range(len(atk_rows)):
            strong = [(sc, ei) for sc, ei in cands[ri] if sc >= 40]
            if strong:
                strong.sort(reverse=True)
                anchor_ts = float(events[strong[0][1]]["timestamp"])
                break

    lo = (anchor_ts - 300.0) if anchor_ts is not None else None
    hi = (anchor_ts + 90.0) if anchor_ts is not None else None

    assigned: dict[int, int] = {}
    used_e: set[int] = set()

    def pick(ri: int, min_sc: int, prefer_before: bool) -> bool:
        opts = []
        for sc, ei in cands[ri]:
            if sc < min_sc or ei in used_e:
                continue
            t = float(events[ei]["timestamp"])
            if lo is not None and not (lo <= t <= hi):
                continue
            if prefer_before and anchor_ts is not None:
                pen = 0 if t <= anchor_ts else 10000 + (t - anchor_ts)
                opts.append((sc, -pen, -(anchor_ts - t if t <= anchor_ts else 0), ei))
            else:
                opts.append((sc, -abs(t - (anchor_ts or t)), 0, ei))
        if not opts:
            return False
        opts.sort(reverse=True)
        ei = opts[0][3]
        assigned[ri] = ei
        used_e.add(ei)
        return True

    # concrete first
    for ri, row in enumerate(atk_rows):
        if row.get("action") in ("ssh_login", "proxy_connect"):
            continue
        if not pick(ri, 40, False):
            pick(ri, 1, False)
    # hops before anchor — prefer proxy whose port appears in strong cmd corr_id
    port_hint = set()
    for ei in used_e:
        corr = str(events[ei].get("corr_id") or "")
        for m in re.findall(r"\b(\d{4,5})\b", corr):
            port_hint.add(m)
    for ri, row in enumerate(atk_rows):
        if row.get("action") not in ("ssh_login", "proxy_connect"):
            continue
        # score boost if Accepted port in port_hint
        boosted = []
        for sc, ei in cands[ri]:
            cmd = events[ei].get("command", "")
            m = re.search(r"port\s+(\d+)", cmd)
            bonus = 50 if (m and m.group(1) in port_hint) else 0
            boosted.append((sc + bonus, ei))
        cands[ri] = boosted
        pick(ri, 5, True)

    out = []
    for ei, e in enumerate(events):
        e = dict(e)
        e["is_attack"] = False
        e.pop("gt_eid", None)
        for ri, aei in assigned.items():
            if aei == ei:
                e["is_attack"] = True
                e["gt_eid"] = atk_rows[ri].get("eid", "")
                break
        out.append(e)
    used = {atk_rows[ri].get("eid"): events[ei]["eid"] for ri, ei in assigned.items()}
    return out, used


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", type=Path, required=True)
    ap.add_argument("--checklist", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    checks = list(csv.DictReader(args.checklist.open(encoding="utf-8-sig")))
    checks = [{(k.lstrip("\ufeff").strip()): v for k, v in c.items() if k} for c in checks]
    events = [json.loads(l) for l in args.events.read_text(encoding="utf-8").splitlines() if l.strip()]
    out_rows, used = assign(events, checks)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for e in out_rows:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    n_atk = sum(1 for e in out_rows if e.get("is_attack"))
    print(json.dumps({
        "events": len(out_rows),
        "attack_events": n_atk,
        "benign_events": len(out_rows) - n_atk,
        "checklist_eids_matched": sorted(used.keys()),
        "eid_map": used,
    }, indent=2))


if __name__ == "__main__":
    main()
