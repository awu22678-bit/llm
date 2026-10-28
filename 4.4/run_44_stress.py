import os
import sys

sys.stdout.reconfigure(line_buffering=True)
_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(_ROOT)

RHO = int(os.getenv("STRESS_RHO", os.getenv("RAG_ABLATION_RHO", "3000")))

import pandas as pd

from stress_subset_data import build_stress_compliance_provenance_graph
from engine_llm_trace_44 import (
    captain_backward_edges,
    engine_llm_trace,
    load_cache,
    save_cache,
    semantic_fingerprint_key,
    x_comp_hash,
)


def throat_exfil_edge(cid: int):
    p = f"c{cid:02d}"
    return f"{p}_v5", f"{p}_v6"


def run_stress_441(G, gt):
    ncam = len(gt["campaigns"])
    print("=== 4.4.1 stress C_21–C_25 rho=%d n=%d ===" % (RHO, ncam), flush=True)
    cache = load_cache()
    summary_rows = []
    detail_rows = []
    agg = {True: [0, 0, 0], False: [0, 0, 0]}

    for enable_rag in (True, False):
        for cam in gt["campaigns"]:
            cid = cam["campaign_id"]
            gt_cam = {
                "attack_chain": cam["attack_chain"],
                "alert_node": cam["alert_node"],
                "attack_edge_set": cam["attack_edge_set"],
            }
            cap = captain_backward_edges(G, cam["alert_node"])
            out_edges, _p, r_c, _f1, tpi, fpi, fni, _ = engine_llm_trace(
                G, gt_cam, cap, cache,
                enable_rag=enable_rag, semantic_pruning=True)
            agg[enable_rag][0] += tpi
            agg[enable_rag][1] += fpi
            agg[enable_rag][2] += fni
            u, v = throat_exfil_edge(cid)
            xh = x_comp_hash(enable_rag)
            fpk = semantic_fingerprint_key(dict(G.nodes[u]), dict(G.nodes[v]), xh)
            h_sem = float(cache.get(fpk, float("nan")))
            retained = cam["attack_edge_set"] <= out_edges
            detail_rows.append({
                "Campaign_ID": f"C_{cid:02d}",
                "Mode": "w/ RAG" if enable_rag else "w/o RAG",
                "FP": fpi,
                "FN": fni,
                "TP": tpi,
                "H_sem_throat": h_sem,
                "Path_Retained": retained,
                "Recall": r_c,
                "Precision": _p,
                "F1": _f1,
            })
        save_cache(cache)

    for enable_rag, mode_label in [(True, "LLM-Trace (w/ RAG)"), (False, "w/o RAG")]:
        tp, fp, fn = agg[enable_rag]
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) else 0.0
        summary_rows.append({
            "Mode": mode_label,
            "Enable_RAG": enable_rag,
            "FP": fp,
            "FN": fn,
            "TP": tp,
            "Precision": p,
            "Recall": r,
            "F1": f1,
        })

    pd.DataFrame(summary_rows).to_csv(
        os.path.join(_ROOT, "results_441_stress_rag_prf_summary.csv"), index=False, encoding="utf-8")
    pd.DataFrame(detail_rows).to_csv(
        os.path.join(_ROOT, "results_441_stress_rag_ablation.csv"), index=False, encoding="utf-8")
    print("[OK] results_441_stress_rag_*.csv", flush=True)


if __name__ == "__main__":
    G, gt = build_stress_compliance_provenance_graph(noise_ratio=RHO)
    run_stress_441(G, gt)
