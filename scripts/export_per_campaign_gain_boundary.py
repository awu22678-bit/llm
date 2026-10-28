# -*- coding: utf-8 -*-
from __future__ import annotations

import csv
import os
import sys

import networkx as nx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))

os.environ.setdefault("SMOKE_TEST", "false")
os.environ.setdefault("DRY_RUN", "false")
os.environ["LLM_CACHE_FILE"] = os.path.join("..", "4.3", "llm_trace_cache.json")

from generate_dataset import HUB_LOCAL_IDS, build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import (  # noqa: E402
    _campaign_time_allowed_nodes,
    captain_backward_edges,
    engine_llm_trace,
    load_cache,
    pre_filter_edge,
    save_cache,
)

PER_CAM_OUT = os.path.join(ROOT, "4.3", "results_per_campaign_gain_boundary.csv")
SUBSET_OUT = os.path.join(ROOT, "4.3", "results_gain_subset_summary.csv")
C08_OUT = os.path.join(ROOT, "4.3", "results_c08_edge_decisions.csv")
RHO = 3000
HUB_SUFFIXES = tuple(f"_{h}" for h in HUB_LOCAL_IDS)


def _icausal_edges(G, gt_cam, captain_edges):
    allowed = _campaign_time_allowed_nodes(G, gt_cam, 3600.0)
    return sum(
        1
        for u, v in captain_edges
        if u in allowed
        and v in allowed
        and pre_filter_edge(G.nodes[u], G.nodes[v])
    )


def _has_hub_nodes(nodes):
    return any(any(n.endswith(h) for h in HUB_SUFFIXES) for n in nodes)


def _captain_single_path(G, gt_cam, captain_edges):
    alert = gt_cam["alert_node"]
    chain_start = gt_cam["attack_chain"][0].eid
    allowed = _campaign_time_allowed_nodes(G, gt_cam, 3600.0)
    filtered = [
        (u, v)
        for u, v in captain_edges
        if u in allowed and v in allowed and pre_filter_edge(G.nodes[u], G.nodes[v])
    ]
    Gw = nx.DiGraph()
    for u, v in filtered:
        indeg = max(1, Gw.in_degree(v) if v in Gw else G.in_degree(v))
        Gw.add_edge(u, v, weight=1.0 + 0.1 * indeg)
    if chain_start not in Gw or alert not in Gw:
        return set()
    try:
        path = nx.shortest_path(Gw, chain_start, alert, weight="weight")
        return {(path[i], path[i + 1]) for i in range(len(path) - 1)}
    except nx.NetworkXNoPath:
        return set()


def _macro(rows, prefix):
    tp = sum(r[f"{prefix}_TP"] for r in rows)
    fp = sum(r[f"{prefix}_FP"] for r in rows)
    fn = sum(r[f"{prefix}_FN"] for r in rows)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    return round(2 * p * r / (p + r) if (p + r) else 0.0, 4)


def main():
    G, gt = build_provenance_graph(noise_ratio=RHO)
    cache = load_cache()
    rows = []
    c08_cap, c08_llm, c08_te = set(), set(), set()

    for cam in gt["campaigns"]:
        cid = f"C_{cam['campaign_id']:02d}"
        gt_cam = {
            **gt,
            "campaigns": [cam],
            "attack_edge_set": cam["attack_edge_set"],
            "alert_node": cam["alert_node"],
            "attack_chain": cam["attack_chain"],
        }
        cap = captain_backward_edges(G, cam["alert_node"])
        cap_nodes = {n for e in cap for n in e}
        n_ic = _icausal_edges(G, gt_cam, cap)
        s_hub = int(n_ic >= 100 and _has_hub_nodes(cap_nodes))
        cap_out = _captain_single_path(G, gt_cam, cap)
        llm_out, _, _, llm_f1, ltp, lfp, lfn, _ = engine_llm_trace(G, gt_cam, cap, cache)
        te = cam["attack_edge_set"]
        ctp, cfp, cfn = len(cap_out & te), len(cap_out - te), len(te - cap_out)
        cp = ctp / (ctp + cfp) if (ctp + cfp) else 0.0
        cr = ctp / (ctp + cfn) if (ctp + cfn) else 0.0
        cap_f1 = round(2 * cp * cr / (cp + cr) if (cp + cr) else 0.0, 4)
        s_gain = int(cap_f1 < 1.0)
        rows.append(
            {
                "Campaign": cid,
                "I_causal_edges": n_ic,
                "S_hub": s_hub,
                "S_gain": s_gain,
                "Captain_F1": cap_f1,
                "LLM_F1": round(llm_f1, 4),
                "Delta_F1": round(llm_f1 - cap_f1, 4),
                "Captain_TP": ctp,
                "Captain_FP": cfp,
                "Captain_FN": cfn,
                "LLM_TP": ltp,
                "LLM_FP": lfp,
                "LLM_FN": lfn,
            }
        )
        if cid == "C_08":
            c08_cap, c08_llm, c08_te = cap_out, llm_out, te

    save_cache(cache)

    subsets = [
        ("ALL", lambda r: True),
        ("S_gain", lambda r: r["S_gain"] == 1),
        ("S_hub", lambda r: r["S_hub"] == 1),
        ("S_hub_intersect_S_gain", lambda r: r["S_hub"] == 1 and r["S_gain"] == 1),
    ]
    summary = []
    for name, pred in subsets:
        sub = [r for r in rows if pred(r)]
        if not sub:
            continue
        cf, lf = _macro(sub, "Captain"), _macro(sub, "LLM")
        summary.append(
            {
                "Subset": name,
                "N_campaigns": len(sub),
                "Captain_F1": cf,
                "LLM_F1": lf,
                "Delta_F1": round(lf - cf, 4),
            }
        )

    c08_rows = []
    if c08_te:
        union = c08_cap | c08_llm | c08_te
        for u, v in sorted(union):
            c08_rows.append(
                {
                    "edge": f"{u}->{v}",
                    "is_GT_attack": int((u, v) in c08_te),
                    "Captain_selected": int((u, v) in c08_cap),
                    "LLM_selected": int((u, v) in c08_llm),
                }
            )

    with open(PER_CAM_OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(SUBSET_OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)
    if c08_rows:
        with open(C08_OUT, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(c08_rows[0].keys()))
            w.writeheader()
            w.writerows(c08_rows)
    print("wrote", PER_CAM_OUT, SUBSET_OUT, C08_OUT)
    for s in summary:
        print(s)


if __name__ == "__main__":
    main()
