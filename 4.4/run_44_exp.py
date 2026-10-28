import os
import sys

sys.stdout.reconfigure(line_buffering=True)
_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(_ROOT)

PRUNING_SHOWCASE_CID = int(os.getenv("PRUNING_SHOWCASE_CID", "8"))
RAG_RHO = int(os.getenv("RAG_ABLATION_RHO", "3000"))
PRUNING_RHO = int(os.getenv("PRUNING_ABLATION_RHO", "3000"))

import networkx as nx
import pandas as pd

from generate_dataset import build_provenance_graph
from engine_llm_trace_44 import (
    captain_backward_edges,
    engine_llm_trace,
    load_cache,
    save_cache,
    semantic_fingerprint_key,
    x_comp_hash,
)


def _parse_pruning_extra_cids() -> list:
    s = os.getenv("PRUNING_EXTRA_CIDS", "5").strip()
    if not s:
        return []
    out = []
    for x in s.split(","):
        x = x.strip()
        if x.isdigit():
            out.append(int(x))
    return out


def gt_single_campaign(gt: dict, cid: int) -> dict:
    cam = next(c for c in gt["campaigns"] if c["campaign_id"] == cid)
    es = cam["attack_edge_set"]
    return {
        "attack_chain": cam["attack_chain"],
        "alert_node": cam["alert_node"],
        "attack_edge_set": es,
        "attack_edges": list(es),
        "n_attack_edges": len(es),
        "campaigns": [cam],
    }


def throat_exfil_edge(cid: int):
    p = f"c{cid:02d}"
    return f"{p}_v5", f"{p}_v6"


def run_441(G, gt):
    ncam = len(gt["campaigns"])
    print("=== 4.4.1 RAG 消融 (ρ=%d, 全量 %d 场) 重点 FP ===" % (RAG_RHO, ncam), flush=True)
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
        os.path.join(_ROOT, "results_441_rag_prf_summary.csv"), index=False, encoding="utf-8")
    pd.DataFrame(detail_rows).to_csv(
        os.path.join(_ROOT, "results_441_rag_ablation.csv"), index=False, encoding="utf-8")
    print("[OK] results_441_rag_prf_summary.csv, results_441_rag_ablation.csv", flush=True)


def run_442_export_one(G: nx.DiGraph, gt: dict, cid: int, pwo_rel: str, pw_rel: str, cache: dict) -> list:
    print("=== 4.4.2 语义裁剪 单战役 C_%02d ρ=%d ===" % (cid, PRUNING_RHO), flush=True)
    gtc = gt_single_campaign(gt, cid)
    cam = gtc["campaigns"][0]
    cap = captain_backward_edges(G, cam["alert_node"])
    rows = []
    p_wo = os.path.join(_ROOT, pwo_rel)
    _, _, _, _, _, _, _, _ = engine_llm_trace(
        G, gtc, cap, cache,
        enable_rag=True, semantic_pruning=False, gml_export_path=p_wo)
    Gwo = nx.read_graphml(p_wo)
    n0, e0 = Gwo.number_of_nodes(), Gwo.number_of_edges()
    rows.append({
        "Mode": "w/o Pruning (I_causal only)",
        "Rho_Noise": PRUNING_RHO,
        "Campaign": f"C_{cid:02d}",
        "Total_Nodes": n0,
        "Total_Edges": e0,
        "Compression_Ratio": "0.00%",
    })
    p_w = os.path.join(_ROOT, pw_rel)
    _, _, _, _, _, _, _, _ = engine_llm_trace(
        G, gtc, cap, cache,
        enable_rag=True, semantic_pruning=True, gml_export_path=p_w)
    Gw = nx.read_graphml(p_w)
    n1, e1 = Gw.number_of_nodes(), Gw.number_of_edges()
    comp = (e0 - e1) / e0 * 100 if e0 else 0.0
    rows.append({
        "Mode": "LLM-Trace (w/ Pruning)",
        "Rho_Noise": PRUNING_RHO,
        "Campaign": f"C_{cid:02d}",
        "Total_Nodes": n1,
        "Total_Edges": e1,
        "Compression_Ratio": f"{comp:.2f}%",
    })
    return rows


def run_442(G, gt):
    cache = load_cache()
    sc = PRUNING_SHOWCASE_CID
    rows_main = run_442_export_one(
        G, gt, sc,
        f"graph_wo_pruning_c{sc:02d}.graphml",
        f"graph_w_pruning_c{sc:02d}.graphml",
        cache,
    )
    all_rows = list(rows_main)
    for cid in _parse_pruning_extra_cids():
        if cid == PRUNING_SHOWCASE_CID:
            continue
        all_rows.extend(
            run_442_export_one(
                G, gt, cid,
                f"graph_wo_pruning_c{cid:02d}.graphml",
                f"graph_w_pruning_c{cid:02d}.graphml",
                cache,
            )
        )
    save_cache(cache)
    pd.DataFrame(all_rows).to_csv(
        os.path.join(_ROOT, "results_442_pruning_ablation.csv"), index=False, encoding="utf-8")
    print("[OK] results_442_pruning_ablation.csv, graph_*.graphml", flush=True)


if __name__ == "__main__":
    rho_build = RAG_RHO
    if RAG_RHO != PRUNING_RHO:
        print("[WARN] RAG_ABLATION_RHO=%s != PRUNING_ABLATION_RHO=%s，4.4.2 仍单独构图" % (RAG_RHO, PRUNING_RHO), flush=True)
    G, gt = build_provenance_graph(noise_ratio=rho_build)
    run_441(G, gt)
    if RAG_RHO == PRUNING_RHO:
        run_442(G, gt)
    else:
        G2, gt2 = build_provenance_graph(noise_ratio=PRUNING_RHO)
        run_442(G2, gt2)
