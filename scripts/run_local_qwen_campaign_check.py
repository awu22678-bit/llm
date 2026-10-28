# -*- coding: utf-8 -*-
"""本地 Qwen 战役抽检：C_01/C_05/C_08 F1 + 墙钟，对照 results_per_campaign_f1_431.csv。"""
from __future__ import annotations

import csv
import os
import sys
import time
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")
os.environ.setdefault("DRY_RUN", "false")
os.environ.setdefault("LLM_API_KEY", "EMPTY")
os.environ.setdefault("LLM_BASE_URL", "http://127.0.0.1:8000/v1")
os.environ.setdefault("LLM_MODEL", "Qwen2.5-7B-Instruct-AWQ")
os.environ["LLM_CACHE_FILE"] = os.path.join("..", "4.3", "llm_trace_cache_qwen_local.json")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    captain_backward_edges,
    engine_llm_trace,
    load_cache,
    save_cache,
)

BASELINE = os.path.join(ROOT, "4.3", "results_per_campaign_f1_431.csv")
OUT = os.path.join(ROOT, "4.3", "results_local_qwen_campaign_check.csv")
RHO = 3000
TARGETS = {1, 5, 8}


def _wait_server(url: str, timeout_s: int = 600) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(3)
    raise RuntimeError(f"vLLM not ready: {url}")


def _load_baseline() -> dict[str, float]:
    out: dict[str, float] = {}
    with open(BASELINE, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            out[row["Campaign"]] = float(row["F1"])
    return out


def main():
    _wait_server(os.environ["LLM_BASE_URL"].rstrip("/") + "/models")
    baseline = _load_baseline()
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()
    rows = []
    for cam in gt["campaigns"]:
        cid = cam["campaign_id"]
        if cid not in TARGETS:
            continue
        name = f"C_{cid:02d}"
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        t0 = time.perf_counter()
        _, p, r, f1, tp, fp, fn, _ = engine_llm_trace(G, gt_cam, cap, cache)
        ms = (time.perf_counter() - t0) * 1000.0
        b = baseline.get(name)
        delta = round(f1 - b, 4) if b is not None else None
        row = {
            "Campaign": name,
            "Baseline_F1": b,
            "Local_F1": round(f1, 4),
            "Delta_F1": delta,
            "Pass_1pp": abs(delta) <= 0.01 if delta is not None else "",
            "Precision": round(p, 4),
            "Recall": round(r, 4),
            "TP": tp,
            "FP": fp,
            "FN": fn,
            "Wall_ms": round(ms, 1),
            "Backend": os.environ.get("LLM_MODEL", ""),
        }
        rows.append(row)
        print(row, flush=True)
    save_cache(cache)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    macro_f1 = sum(r["Local_F1"] for r in rows) / len(rows)
    macro_base = sum(r["Baseline_F1"] for r in rows) / len(rows)
    ok = all(r["Pass_1pp"] is True for r in rows)
    print(f"macro_local={macro_f1:.4f} macro_baseline={macro_base:.4f} pass_1pp={ok}", flush=True)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
