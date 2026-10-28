# -*- coding: utf-8 -*-
"""Reflection log updated during Mini-Range execution."""
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "REFLECTION.md"

def add(title: str, body: str, improvement: str = ""):
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")
    block = f"\n## {ts} — {title}\n\n{body}\n"
    if improvement:
        block += f"\n**改进:** {improvement}\n"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(block)

if __name__ == "__main__":
    add(
        "resume after docker cleanup",
        "Local images: postgres:16, ubuntu:22.04 only. nginx/fluent-bit missing. "
        "Critical gap: FILE_* actions need commands.jsonl audit, not sshd alone.",
        "Add pilot-exec command audit; thicken INGESTION_SPEC; pull missing images before up.",
    )
