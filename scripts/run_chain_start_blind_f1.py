# -*- coding: utf-8 -*-
from __future__ import annotations

import csv
import os
import random
import sys
import uuid

import networkx as nx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

os.environ.setdefault("SMOKE_TEST", "false")
os.environ.setdefault("DRY_RUN", "false")
os.environ["LLM_CACHE_FILE"] = os.path.join("..", "4.3", "llm_trace_cache.json")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import CACHE_FILE, captain_backward_edges, engine_llm_trace, load_cache, save_cache  # noqa: E402
from oracle_chain_start import infer_chain_start  # noqa: E402
from run_captain_singlepath_inferred_start import single_path_edges  # noqa: E402

OUT = os.path.join(ROOT, "4.3", "results_chain_start_blind_f1.csv")
RHO = 3000
BLIND_SEED = 20260707


def _remap_graph(G: nx.DiGraph, seed: int) -> tuple[nx.DiGraph, dict[str, str]]:
    rng = random.Random(seed)
    mapping = {n: f"n_{uuid.UUID(int=rng.getrandbits(128)).hex[:12]}" for n in G.nodes}
    H = nx.DiGraph()
    for n, data in G.nodes(data=True):
        H.add_node(mapping[n], **data)
    for u, v, data in G.edges(data=True):
        H.add_edge(mapping[u], mapping[v], **data)
    return H, mapping


def _remap_edges(edges, mapping):
    return {(mapping.get(u, u), mapping.get(v, v)) for u, v in edges}


def _score(out, te):
    tp = len(out & te)
    fp = len(out - te)
    fn = len(te - out)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return tp, fp, fn, round(p, 4), round(r, 4), round(f1, 4)


def main():
    print(f"[blind-f1] cache={CACHE_FILE}", flush=True)
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()
    agg = {
        "suffix": [0, 0, 0],
        "topo": [0, 0, 0],
        "blind": [0, 0, 0],
        "llm_topo": [0, 0, 0],
    }
    for i, cam in enumerate(gt["campaigns"]):
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        te = cam["attack_edge_set"]
        cap = captain_backward_edges(G, cam["alert_node"])
        start_suffix = infer_chain_start(G, cap, cam["alert_node"], use_suffix_hub=True)
        start_topo = infer_chain_start(G, cap, cam["alert_node"], use_suffix_hub=False)
        out_s = single_path_edges(G, cap, start_suffix, cam["alert_node"], gt_cam) if start_suffix else set()
        out_t = single_path_edges(G, cap, start_topo, cam["alert_node"], gt_cam) if start_topo else set()
        tp, fp, fn, _, _, _ = _score(out_s, te)
        agg["suffix"][0] += tp
        agg["suffix"][1] += fp
        agg["suffix"][2] += fn
        tp, fp, fn, _, _, _ = _score(out_t, te)
        agg["topo"][0] += tp
        agg["topo"][1] += fp
        agg["topo"][2] += fn

        Gb, mp = _remap_graph(G, BLIND_SEED + i)
        cap_b = list(_remap_edges(cap, mp))
        alert_b = mp[cam["alert_node"]]
        te_b = _remap_edges(te, mp)
        start_blind = infer_chain_start(Gb, cap_b, alert_b, use_suffix_hub=False)
        out_b = single_path_edges(Gb, cap_b, start_blind, alert_b, gt_cam) if start_blind else set()
        tp, fp, fn, _, _, _ = _score(out_b, te_b)
        agg["blind"][0] += tp
        agg["blind"][1] += fp
        agg["blind"][2] += fn

        _, _, _, _, tp, fp, fn, _ = engine_llm_trace(G, gt_cam, cap, cache, chain_start_override=start_topo)
        agg["llm_topo"][0] += tp
        agg["llm_topo"][1] += fp
        agg["llm_topo"][2] += fn

    save_cache(cache)
    summary = []
    for label, key in [
        ("T1b_suffix(Captain)", "suffix"),
        ("T1b_topo_only(Captain)", "topo"),
        ("T1b_topo_blindID(Captain)", "blind"),
        ("T1b_topo+LLM(orig)", "llm_topo"),
    ]:
        tp, fp, fn = agg[key]
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) else 0.0
        summary.append(
            {
                "Setting": label,
                "Precision": round(p, 4),
                "Recall": round(r, 4),
                "F1": round(f1, 4),
                "TP": tp,
                "FP": fp,
                "FN": fn,
            }
        )
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)
    for s in summary:
        print(s)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
