# -*- coding: utf-8 -*-
"""本地 Qwen2.5-7B-AWQ 验证：3 战役抽检 + 20 战役 macro F1，对照 API 基线。"""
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

BASELINE_PER = os.path.join(ROOT, "4.3", "results_per_campaign_f1_431.csv")
BASELINE_MACRO = os.path.join(ROOT, "4.3", "results_431.csv")
OUT_SPOT = os.path.join(ROOT, "4.3", "results_local_qwen_spot_check.csv")
OUT_MACRO = os.path.join(ROOT, "4.3", "results_local_qwen_macro_431.csv")
OUT_ALL = os.path.join(ROOT, "4.3", "results_local_qwen_per_campaign.csv")
RHO = 3000
SPOT = {1, 5, 8}


def _wait_server(url: str, timeout_s: int = 900) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(3)
    raise RuntimeError(f"vLLM not ready: {url}")


def _load_per_baseline() -> dict[str, float]:
    out: dict[str, float] = {}
    with open(BASELINE_PER, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            out[row["Campaign"]] = float(row["F1"])
    return out


def _macro_from_rows(rows: list[dict]) -> tuple[float, float, float, int, int, int]:
    tp = sum(r["TP"] for r in rows)
    fp = sum(r["FP"] for r in rows)
    fn = sum(r["FN"] for r in rows)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f1, tp, fp, fn


def main():
    _wait_server(os.environ["LLM_BASE_URL"].rstrip("/") + "/models")
    per_base = _load_per_baseline()
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()

    all_rows: list[dict] = []
    spot_rows: list[dict] = []
    t_all0 = time.perf_counter()

    for cam in gt["campaigns"]:
        cid = cam["campaign_id"]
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
        b = per_base.get(name)
        row = {
            "Campaign": name,
            "Baseline_F1": b,
            "Local_F1": round(f1, 4),
            "Delta_F1": round(f1 - b, 4) if b is not None else "",
            "Precision": round(p, 4),
            "Recall": round(r, 4),
            "TP": tp,
            "FP": fp,
            "FN": fn,
            "Wall_ms": round(ms, 1),
        }
        all_rows.append(row)
        if cid in SPOT:
            spot_rows.append({**row, "Pass_1pp": abs(f1 - b) <= 0.01 if b is not None else ""})
        print(row, flush=True)

    save_cache(cache)
    total_ms = (time.perf_counter() - t_all0) * 1000.0

    lp, lr, lf1, ltp, lfp, lfn = _macro_from_rows(all_rows)
    macro_row = {
        "Backend": os.environ.get("LLM_MODEL", ""),
        "LLM_BASE_URL": os.environ.get("LLM_BASE_URL", ""),
        "Baseline_Macro_F1": 0.96,
        "Local_Macro_F1": round(lf1, 4),
        "Delta_Macro_F1": round(lf1 - 0.96, 4),
        "Pass_2pp": abs(lf1 - 0.96) <= 0.02,
        "TP": ltp,
        "FP": lfp,
        "FN": lfn,
        "Total_Wall_ms_20": round(total_ms, 1),
        "Avg_Wall_ms_per_campaign": round(total_ms / 20.0, 1),
        "Cache_File": "4.3/llm_trace_cache_qwen_local.json",
    }
    print("MACRO", macro_row, flush=True)

    with open(OUT_ALL, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    with open(OUT_SPOT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(spot_rows[0].keys()))
        w.writeheader()
        w.writerows(spot_rows)
    with open(OUT_MACRO, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(macro_row.keys()))
        w.writeheader()
        w.writerow(macro_row)

    print("wrote", OUT_SPOT, OUT_MACRO, OUT_ALL, flush=True)


if __name__ == "__main__":
    main()
