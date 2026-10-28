# -*- coding: utf-8 -*-
"""Offline counterfactual: shuffle / constant semantic scores from cache (no API)."""
from __future__ import annotations

import csv
import os
import random
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ["SMOKE_TEST"] = "false"
os.environ["DRY_RUN"] = "true"
os.environ["LLM_CACHE_FILE"] = os.path.join("..", "4.3", "llm_trace_cache.json")

from generate_dataset import build_provenance_graph  # noqa: E402
import engine_llm_trace_44 as eng  # noqa: E402

OUT = os.path.join(ROOT, "4.3", "results_counterfactual_semantic.csv")
RHO = 3000
SEED = 42


def _mutate_cache(cache: dict, mode: str, rng: random.Random) -> dict:
    keys = list(cache.keys())
    if mode == "original":
        return {k: float(cache[k]) for k in keys}
    if mode == "constant":
        return {k: 0.5 for k in keys}
    if mode == "shuffle":
        vals = [float(cache[k]) for k in keys]
        rng.shuffle(vals)
        return {k: vals[i] for i, k in enumerate(keys)}
    raise ValueError(mode)


def _install_cache_guard(score_map: dict, default: float = 0.5):
    """Any cache miss / dry-run call uses score_map or constant — no API."""

    def batch_fp(items, enable_rag=True):
        out = {}
        for fpk, _u, _v in items:
            out[fpk] = float(score_map.get(fpk, default))
        return out

    def single(u_data, v_data, cache, cache_key=None, skip_cache_read=False, enable_rag=True):
        key = cache_key or eng.semantic_fingerprint_key(u_data, v_data, eng.x_comp_hash(enable_rag))
        return float(score_map.get(key, default))

    eng.call_llm_batch_fingerprint = batch_fp
    eng.call_llm_single = single


def run_mode(G, gt, score_map: dict) -> dict:
    _install_cache_guard(score_map)
    cache = dict(score_map)
    agg = {"tp": 0, "fp": 0, "fn": 0}
    for cam in gt["campaigns"]:
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = eng.captain_backward_edges(G, cam["alert_node"])
        _, _, _, _, tp, fp, fn, _ = eng.engine_llm_trace(G, gt_cam, cap, cache)
        agg["tp"] += tp
        agg["fp"] += fp
        agg["fn"] += fn
    tp, fp, fn = agg["tp"], agg["fp"], agg["fn"]
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return {
        "Precision": round(p, 4),
        "Recall": round(r, 4),
        "F1": round(f1, 4),
        "TP": tp,
        "FP": fp,
        "FN": fn,
    }


def main():
    rng = random.Random(SEED)
    base = eng.load_cache()
    print(f"[cf] cache_entries={len(base)} file={eng.CACHE_FILE}", flush=True)
    G, gt = build_provenance_graph(noise_ratio=RHO)
    rows = []
    for mode in ("original", "constant", "shuffle"):
        sm = _mutate_cache(base, mode, rng)
        m = run_mode(G, gt, sm)
        row = {
            "Mode": mode,
            **m,
            "Note": "GT chain_start; offline cache mutate; DRY_RUN guard; SEED=42",
        }
        rows.append(row)
        print(row, flush=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("WROTE", OUT, flush=True)


if __name__ == "__main__":
    main()
