# -*- coding: utf-8 -*-
"""Ingest Mini-Range window logs -> events_*.jsonl (NO GT filtering)."""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "logs"


@dataclass
class EventCand:
    eid: str
    timestamp: float
    user: str
    action: str
    command: str
    src: str
    dst: str
    corr_id: str
    host: str
    raw: str
    edge_type_hint: str = "hard"


def parse_ts(s: str) -> float | None:
    s = (s or "").strip()
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    # trim over-precision fractional seconds
    if "." in s and "+" in s:
        head, rest = s.split(".", 1)
        frac, tz = rest.split("+", 1)
        frac = (frac + "000000")[:6]
        s = f"{head}.{frac}+{tz}"
    try:
        return datetime.fromisoformat(s).timestamp()
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S.%f %z", "%Y-%m-%d %H:%M:%S UTC"):
        try:
            ss = s.replace("+00:00", " UTC").replace("T", " ")
            return datetime.strptime(ss[:26], fmt.replace("%z", "").strip() if "UTC" in fmt else fmt).replace(tzinfo=timezone.utc).timestamp()
        except Exception:
            continue
    m = re.match(r"(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})", s)
    if m:
        return datetime.strptime(m.group(1).replace("T", " "), "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    return None


def ingest_commands(path: Path, start: float, end: float) -> list[EventCand]:
    out = []
    if not path.exists():
        return out
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        ts = parse_ts(o.get("ts", ""))
        if ts is None or ts < start or ts > end:
            continue
        cmd = o.get("command", "")
        user = o.get("user", "unknown")
        corr = o.get("ssh_connection", "") or f"{user}|{o.get('pid')}"
        action = "unknown"
        if re.search(r"\bchmod\b|\bchown\b", cmd):
            action = "permission_change"
        elif re.search(r"\btar\b|\bzip\b", cmd):
            action = "file_archive"
        elif re.search(r"\bmv\b|\bcp\b", cmd) and "/var/www/html" in cmd:
            action = "stage_to_public_web"
        elif re.search(r"\bcurl\b|\bscp\b|\bwget\b|/dev/tcp", cmd):
            action = "file_transfer"
        elif re.search(r"\bpsql\b|SELECT|INSERT", cmd, re.I):
            action = "db_query"
        elif re.search(r"\bcrontab\b|\bat\b|\bnohup\b|\bdisown\b", cmd):
            action = "process_detach"
        else:
            continue  # out of class drop counted elsewhere
        out.append(EventCand(
            eid=f"cmd_{i}", timestamp=ts, user=user, action=action, command=cmd[:200],
            src="appgw", dst="local", corr_id=corr, host="appgw", raw=line,
        ))
    return out


def ingest_sshd(path: Path, host: str, start: float, end: float) -> list[EventCand]:
    out = []
    if not path.exists():
        return out
    pat = re.compile(r"Accepted publickey for (\S+) from (\S+) port (\d+)")
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        ts = None
        mdate = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)", line)
        if mdate:
            ts = parse_ts(mdate.group(1))
        m = pat.search(line)
        if not m:
            continue
        user, ip, port = m.group(1), m.group(2), m.group(3)
        if ts is None:
            continue  # require timestamped lines after Step1 fix; drop unstamped legacy
        if ts < start or ts > end:
            continue
        action = "ssh_login" if host == "bastion" else "proxy_connect"
        corr = f"{ip}:{port}|{user}"
        out.append(EventCand(
            eid=f"ssh_{host}_{i}", timestamp=ts, user=user, action=action,
            command=f"ssh accepted {user}@{host} from {ip}:{port}",
            src=ip, dst=host, corr_id=corr, host=host, raw=line.strip(),
        ))
    return out


def ingest_postgres(path: Path, start: float, end: float) -> list[EventCand]:
    out = []
    if not path.exists():
        return out
    pat = re.compile(r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*?user=(?P<user>\S+)\s+db=(?P<db>\S+).*?client=(?P<client>\S+)\s+(?P<rest>.*)$")
    for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        m = pat.match(line)
        if not m:
            continue
        ts = parse_ts(m.group("ts") + " UTC")
        if ts is None or ts < start or ts > end:
            continue
        rest = m.group("rest")
        if "STATEMENT:" not in rest and "SELECT" not in rest and "LOG:" in rest and "statement:" not in rest.lower():
            # keep connection lines lightly; prefer statements
            if "connection authorized" not in rest and "statement:" not in rest:
                continue
        if "statement:" not in rest.lower() and "STATEMENT:" not in rest:
            continue
        user = m.group("user")
        client = m.group("client")
        corr = f"{client}|{user}|pg"
        out.append(EventCand(
            eid=f"pg_{i}", timestamp=ts, user=user, action="db_query",
            command=rest[:200], src=client, dst="db", corr_id=corr, host="db", raw=line.strip(),
        ))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", required=True)
    ap.add_argument("--start-iso", required=True)
    ap.add_argument("--end-iso", required=True)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    start = parse_ts(args.start_iso)
    end = parse_ts(args.end_iso)
    assert start and end and end > start

    seen = 0
    dropped = 0
    events: list[EventCand] = []
    # count raw lines
    for p in [LOGS / "appgw/commands.jsonl", LOGS / "bastion/sshd.log", LOGS / "appgw/sshd.log", LOGS / "db/postgres.log"]:
        if p.exists():
            seen += sum(1 for _ in p.open(encoding="utf-8", errors="replace"))

    events += ingest_commands(LOGS / "appgw/commands.jsonl", start, end)
    events += ingest_sshd(LOGS / "bastion/sshd.log", "bastion", start, end)
    events += ingest_sshd(LOGS / "appgw/sshd.log", "appgw", start, end)
    events += ingest_postgres(LOGS / "db/postgres.log", start, end)
    events.sort(key=lambda e: e.timestamp)

    out = args.out or (ROOT / "raw" / args.campaign / "events.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(asdict(e), ensure_ascii=False) + "\n")

    metrics = {
        "campaign": args.campaign,
        "lines_seen": seen,
        "lines_ingested": len(events),
        "lines_dropped_by_class": max(0, seen - len(events)),
        "start": args.start_iso,
        "end": args.end_iso,
    }
    (out.parent / "ingest_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
