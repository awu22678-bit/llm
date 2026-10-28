# -*- coding: utf-8 -*-
"""DeepSeek API 冷跑时延：空 cache，20 战役墙钟，对照 §5.10 本地冷跑。"""
from __future__ import annotations

import csv
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")
os.environ.setdefault("DRY_RUN", "false")
os.environ.setdefault("LLM_BASE_URL", "https://api.deepseek.com/v1")
os.environ.setdefault("LLM_MODEL", "deepseek-v4-flash")
os.environ["LLM_CACHE_FILE"] = os.path.join("..", "4.3", "llm_trace_cache_cold_run.json")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    captain_backward_edges,
    engine_llm_trace,
    load_cache,
    save_cache,
)

OUT = os.path.join(ROOT, "4.3", "results_api_cold_latency.csv")
RHO = 3000


def main():
    if os.path.isfile(OUT):
        os.remove(OUT)
    cache_path = os.path.join(ROOT, "4.3", "llm_trace_cache_cold_run.json")
    if os.path.isfile(cache_path):
        os.remove(cache_path)

    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()
    rows = []
    t_all0 = time.perf_counter()

    for cam in gt["campaigns"]:
        cid = cam["campaign_id"]
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        t0 = time.perf_counter()
        engine_llm_trace(G, gt_cam, cap, cache)
        ms = (time.perf_counter() - t0) * 1000.0
        rows.append({"Campaign": f"C_{cid:02d}", "Wall_ms": round(ms, 1)})
        print(rows[-1], flush=True)

    save_cache(cache)
    total_ms = (time.perf_counter() - t_all0) * 1000.0
    macro = {
        "Campaign": "MACRO",
        "Wall_ms": round(total_ms, 1),
        "Avg_ms": round(total_ms / 20.0, 1),
    }
    rows.append(macro)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Campaign", "Wall_ms", "Avg_ms"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in ["Campaign", "Wall_ms", "Avg_ms"]})
    print("MACRO", macro, flush=True)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
