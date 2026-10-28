# -*- coding: utf-8 -*-
import csv
import os
import sys

_ROOT5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)))
_ROOT44 = os.path.join(_ROOT5, "..", "4.4")
RHO = int(os.getenv("RHO100K_C05_NOISE", "100000"))
CID = 5


def _export_physical(G, edges, path: str) -> None:
    import networkx as nx

    H = nx.DiGraph()
    for u, v in edges:
        for n in (u, v):
            if n not in H and n in G:
                d = {k: str(v) for k, v in dict(G.nodes[n]).items()}
                H.add_node(n, **d)
        if u in G.nodes and v in G.nodes:
            H.add_edge(u, v)
    nx.write_graphml(H, path)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    os.environ["LLM_CACHE_FILE"] = os.path.join(OUT_DIR, "llm_semantic_cache_DISABLED.json")

    os.chdir(_ROOT44)
    if _ROOT44 not in sys.path:
        sys.path.insert(0, _ROOT44)

    from generate_dataset import build_provenance_graph

    import engine_llm_trace_44 as eng

    eng.save_cache = lambda _cache: None
    eng.load_cache = lambda: {}

    if eng.DRY_RUN and os.getenv("RHO100K_C05_ALLOW_DRY", "").lower() not in ("1", "true", "yes"):
        print('[ERR] DRY_RUN=true：设 DRY_RUN=false 或调试设 RHO100K_C05_ALLOW_DRY=1', flush=True)
        sys.exit(2)

    G, gt_full = build_provenance_graph(noise_ratio=RHO)
    g_nodes, g_edges = G.number_of_nodes(), G.number_of_edges()

    cam = next(c for c in gt_full["campaigns"] if c["campaign_id"] == CID)
    gtc = {
        "attack_chain": cam["attack_chain"],
        "alert_node": cam["alert_node"],
        "attack_edge_set": cam["attack_edge_set"],
        "attack_edges": list(cam["attack_edge_set"]),
        "n_attack_edges": len(cam["attack_edge_set"]),
        "campaigns": [cam],
    }

    cap = eng.captain_backward_edges(G, cam["alert_node"])
    captain_nodes = len({x for e in cap for x in e})
    captain_edges = len(cap)

    allowed = eng._campaign_time_allowed_nodes(G, gtc, eng.ICAUSAL_MAX_DT)
    window_drop = 0
    i_pruned = 0
    filtered_edges = []
    for u_id, v_id in cap:
        if u_id not in allowed or v_id not in allowed:
            window_drop += 1
            continue
        if eng.pre_filter_edge(G.nodes[u_id], G.nodes[v_id]):
            filtered_edges.append((u_id, v_id))
        else:
            i_pruned += 1
    icausal_kept = len(filtered_edges)

    _export_physical(G, cap, os.path.join(OUT_DIR, "c05_captain_backward.graphml"))

    gml_llm = os.path.join(OUT_DIR, "c05_llm_mle_path.graphml")
    cache: dict = {}
    out_llm, prec, rec, f1, tp, fp, fn, ms = eng.engine_llm_trace(
        G,
        gtc,
        cap,
        cache,
        enable_rag=True,
        semantic_pruning=True,
        gml_export_path=gml_llm,
    )
    llm_nodes = len({x for e in out_llm for x in e}) if out_llm else 0
    llm_edges = len(out_llm)

    row = {
        "rho": RHO,
        "campaign": "C_05",
        "G_nodes": g_nodes,
        "G_edges": g_edges,
        "captain_nodes": captain_nodes,
        "captain_edges": captain_edges,
        "icausal_window_dropped_edges": window_drop,
        "icausal_rule_pruned_edges": i_pruned,
        "icausal_kept_edges": icausal_kept,
        "llm_mle_path_nodes": llm_nodes,
        "llm_mle_path_edges": llm_edges,
        "precision": round(prec, 6),
        "recall": round(rec, 6),
        "f1": round(f1, 6),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "llm_trace_ms": round(ms, 2),
        "semantic_disk_cache": "disabled",
        "dry_run": str(eng.DRY_RUN),
    }
    out_csv = os.path.join(OUT_DIR, "c05_standalone_pipeline_stats.csv")
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        w.writeheader()
        w.writerow(row)
    print("[OK]", out_csv, gml_llm, flush=True)


if __name__ == "__main__":
    main()
