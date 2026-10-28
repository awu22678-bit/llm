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

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import captain_backward_edges  # noqa: E402
from oracle_chain_start import heuristic_longest_path_start, infer_chain_start  # noqa: E402

OUT = os.path.join(ROOT, "4.3", "results_chain_start_blind_eval.csv")
RHO = 3000
BLIND_SEED = 20260707


def _remap_graph(G: nx.DiGraph, seed: int) -> tuple[nx.DiGraph, dict[str, str]]:
    rng = random.Random(seed)
    nodes = list(G.nodes)
    mapping = {n: f"n_{uuid.UUID(int=rng.getrandbits(128)).hex[:12]}" for n in nodes}
    H = nx.DiGraph()
    for n, data in G.nodes(data=True):
        H.add_node(mapping[n], **data)
    for u, v, data in G.edges(data=True):
        H.add_edge(mapping[u], mapping[v], **data)
    return H, mapping


def _remap_edges(edges, mapping):
    return [(mapping.get(u, u), mapping.get(v, v)) for u, v in edges]


def main():
    G, gt = build_provenance_graph(noise_ratio=RHO)
    rows = []
    agg = {
        "orig_suffix": 0,
        "orig_topo": 0,
        "blind_suffix": 0,
        "blind_topo": 0,
        "t2_orig": 0,
        "t2_blind": 0,
    }
    n = 0
    for cam in gt["campaigns"]:
        gt_start = cam["attack_chain"][0].eid
        alert = cam["alert_node"]
        cap = captain_backward_edges(G, alert)

        Gb, mp = _remap_graph(G, BLIND_SEED + n)
        gt_b = mp[gt_start]
        alert_b = mp[alert]
        cap_b = _remap_edges(cap, mp)

        t1b_orig = infer_chain_start(G, cap, alert, use_suffix_hub=True)
        t1b_topo = infer_chain_start(G, cap, alert, use_suffix_hub=False)
        t1b_blind_s = infer_chain_start(Gb, cap_b, alert_b, use_suffix_hub=True)
        t1b_blind_t = infer_chain_start(Gb, cap_b, alert_b, use_suffix_hub=False)
        t2_orig = heuristic_longest_path_start(cap, alert)
        t2_blind = heuristic_longest_path_start(cap_b, alert_b)

        m = {
            "orig_suffix": t1b_orig == gt_start,
            "orig_topo": t1b_topo == gt_start,
            "blind_suffix": t1b_blind_s == gt_b,
            "blind_topo": t1b_blind_t == gt_b,
            "t2_orig": t2_orig == gt_start,
            "t2_blind": t2_blind == gt_b,
        }
        for k, v in m.items():
            if v:
                agg[k] += 1
        n += 1
        rows.append(
            {
                "Campaign": cam["campaign_id"],
                "GT_start": gt_start,
                "T1b_suffix_orig": t1b_orig or "",
                "T1b_topo_orig": t1b_topo or "",
                "T1b_suffix_blind": t1b_blind_s or "",
                "T1b_topo_blind": t1b_blind_t or "",
                "match_suffix_orig": int(m["orig_suffix"]),
                "match_topo_orig": int(m["orig_topo"]),
                "match_suffix_blind": int(m["blind_suffix"]),
                "match_topo_blind": int(m["blind_topo"]),
                "T2_orig": t2_orig or "",
                "T2_blind": t2_blind or "",
                "match_T2_orig": int(m["t2_orig"]),
                "match_T2_blind": int(m["t2_blind"]),
            }
        )

    rows.append(
        {
            "Campaign": "MACRO",
            "GT_start": "",
            "T1b_suffix_orig": "",
            "T1b_topo_orig": "",
            "T1b_suffix_blind": "",
            "T1b_topo_blind": "",
            "match_suffix_orig": f"{agg['orig_suffix']}/{n}",
            "match_topo_orig": f"{agg['orig_topo']}/{n}",
            "match_suffix_blind": f"{agg['blind_suffix']}/{n}",
            "match_topo_blind": f"{agg['blind_topo']}/{n}",
            "T2_orig": "",
            "T2_blind": "",
            "match_T2_orig": f"{agg['t2_orig']}/{n}",
            "match_T2_blind": f"{agg['t2_blind']}/{n}",
        }
    )
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(rows[-1])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
