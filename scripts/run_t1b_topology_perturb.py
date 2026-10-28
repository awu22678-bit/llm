# -*- coding: utf-8 -*-
"""T1b chain-start under deep benign chain injection (topology stress)."""
from __future__ import annotations

import csv
import os
import sys

import networkx as nx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

os.environ["SMOKE_TEST"] = "false"
os.environ["DRY_RUN"] = "true"
os.environ["LLM_CACHE_FILE"] = os.path.join("..", "4.3", "llm_trace_cache.json")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import captain_backward_edges  # noqa: E402
from oracle_chain_start import infer_chain_start  # noqa: E402

OUT = os.path.join(ROOT, "4.3", "results_t1b_topology_perturb.csv")
RHO = 3000


def inject_deep_benign(G: nx.DiGraph, alert: str, hops: int = 8) -> str:
    """Attach hops→alert benign chain; return deepest source eid."""
    if alert not in G:
        return ""
    base_ts = float(G.nodes[alert].get("timestamp", 0.0)) - 1.0
    prev = None
    first = None
    for i in range(hops):
        nid = f"benign_deep_{alert}_{i}"
        ts = base_ts - (hops - i) * 1.0
        G.add_node(
            nid,
            eid=nid,
            action="concurrent_session",
            user="noise_ops",
            host="appgw",
            command="benign_deep_noise",
            timestamp=ts,
            is_attack=False,
        )
        if first is None:
            first = nid
        if prev is not None:
            G.add_edge(prev, nid, edge_type="hard", is_attack=False)
        prev = nid
    if prev is not None:
        G.add_edge(prev, alert, edge_type="hard", is_attack=False)
    return first or ""


def eval_setting(G, gt, *, hops: int, gamma: float) -> dict:
    n = 0
    hit = 0
    details = []
    for cam in gt["campaigns"]:
        cid = cam["campaign_id"]
        alert = cam["alert_node"]
        gt_start = cam["attack_chain"][0].eid
        H = G.copy()
        if hops > 0:
            inject_deep_benign(H, alert, hops=hops)
        cap = captain_backward_edges(H, alert)
        pred = infer_chain_start(
            H, cap, alert, alpha=0.5, beta=0.3, gamma=gamma, use_suffix_hub=False
        )
        ok = pred == gt_start
        n += 1
        hit += int(ok)
        # depth of pred vs gt
        sub = nx.DiGraph()
        sub.add_edges_from(cap)
        d_pred = d_gt = -1
        try:
            d_pred = nx.shortest_path_length(sub, pred, alert) if pred else -1
        except Exception:
            pass
        try:
            d_gt = nx.shortest_path_length(sub, gt_start, alert)
        except Exception:
            pass
        details.append((cid, ok, pred, gt_start, d_pred, d_gt))
    return {
        "hops": hops,
        "gamma": gamma,
        "n": n,
        "hit": hit,
        "rate": round(hit / n, 4) if n else 0.0,
        "details": details,
    }


def main():
    G, gt = build_provenance_graph(noise_ratio=RHO)
    rows = []
    configs = [
        (0, 0.2, "baseline_topo_hub_no_suffix"),
        (8, 0.2, "deep_benign_hops8_gamma0.2"),
        (12, 0.2, "deep_benign_hops12_gamma0.2"),
        (8, 0.0, "deep_benign_hops8_gamma0_no_prior"),
        (8, 1.0, "deep_benign_hops8_gamma1_prior_only"),
    ]
    for hops, gamma, name in configs:
        r = eval_setting(G, gt, hops=hops, gamma=gamma)
        row = {
            "Setting": name,
            "Inject_Hops": hops,
            "Gamma": gamma,
            "Hit": r["hit"],
            "Campaigns": r["n"],
            "Recovery_Rate": r["rate"],
            "Note": "T1b infer_chain_start; use_suffix_hub=False; deep benign→alert",
        }
        rows.append(row)
        print(row, flush=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    # also write per-campaign for hops=8 gamma=0.2
    r8 = eval_setting(G, gt, hops=8, gamma=0.2)
    detail_out = os.path.join(ROOT, "4.3", "results_t1b_topology_perturb_detail.csv")
    with open(detail_out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=["Campaign", "Match", "Pred", "GT", "Depth_Pred", "Depth_GT"]
        )
        w.writeheader()
        for cid, ok, pred, gt_s, dp, dg in r8["details"]:
            w.writerow(
                {
                    "Campaign": cid,
                    "Match": int(ok),
                    "Pred": pred or "",
                    "GT": gt_s,
                    "Depth_Pred": dp,
                    "Depth_GT": dg,
                }
            )
    print("WROTE", OUT)
    print("WROTE", detail_out)


if __name__ == "__main__":
    main()
