# -*- coding: utf-8 -*-
from __future__ import annotations

import csv
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "4.4"))
sys.path.insert(0, os.path.join(ROOT, "4.3"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

os.environ.setdefault("SMOKE_TEST", "false")

from generate_dataset import build_provenance_graph  # noqa: E402
from engine_llm_trace_44 import captain_backward_edges  # noqa: E402
from oracle_chain_start import (  # noqa: E402
    heuristic_longest_path_start,
    infer_chain_start,
    ueba_1hop_start,
)

OUT = os.path.join(ROOT, "4.3", "results_chain_start_accuracy.csv")
RHO = 3000


def main():
    G, gt = build_provenance_graph(noise_ratio=RHO)
    rows = []
    match_t1b = match_t2 = 0
    n = 0
    for cam in gt["campaigns"]:
        gt_start = cam["attack_chain"][0].eid
        cap = captain_backward_edges(G, cam["alert_node"])
        alert = cam["alert_node"]
        t1a = ueba_1hop_start(G, cap, alert)
        t1b = infer_chain_start(G, cap, alert)
        t2 = heuristic_longest_path_start(cap, alert)
        m1b = t1b == gt_start
        m2 = t2 == gt_start
        if m1b:
            match_t1b += 1
        if m2:
            match_t2 += 1
        n += 1
        rows.append(
            {
                "Campaign": cam["campaign_id"],
                "GT_start": gt_start,
                "T1a_start": t1a or "",
                "T1b_start": t1b or "",
                "T2_start": t2 or "",
                "match_T1b": int(m1b),
                "match_T2": int(m2),
                "T1b_eq_T2": int(t1b == t2),
            }
        )
    summary = {
        "Campaign": "MACRO",
        "GT_start": "",
        "T1a_start": "",
        "T1b_start": "",
        "T2_start": "",
        "match_T1b": f"{match_t1b}/{n}",
        "match_T2": f"{match_t2}/{n}",
        "T1b_eq_T2": f"{sum(r['T1b_eq_T2'] for r in rows)}/{n}",
    }
    rows.append(summary)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(summary)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
