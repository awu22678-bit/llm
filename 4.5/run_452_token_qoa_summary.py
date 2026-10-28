# -*- coding: utf-8 -*-
from __future__ import annotations

import csv
import json
import os
import re

_ROOT = os.path.dirname(os.path.abspath(__file__))
_ROOT44 = os.path.join(_ROOT, "..", "4.4")
IN_PIPE = os.path.join(_ROOT, os.getenv("PIPELINE_452_IN", "results_452_pipeline_p95_ms_measured.csv"))
if not os.path.isfile(IN_PIPE):
    IN_PIPE = os.path.join(_ROOT, "results_452_pipeline_p95_ms.csv")
IN_TABLE = os.path.join(_ROOT, "table_4_5_1_C08.csv")
IN_BFS = os.path.join(_ROOT, "results_451_bfs_frontier.csv")
OUT = os.path.join(_ROOT, "results_452_cost_qoa_summary.csv")

_VE_RE = re.compile(r"\|V\|=(\d+)\s*\|E\|=(\d+)")


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _parse_ve(s: str):
    m = _VE_RE.search(s or "")
    if not m:
        return None, None
    return int(m.group(1)), int(m.group(2))


def _load_table_c08():
    out = {}
    if not os.path.isfile(IN_TABLE):
        return out
    with open(IN_TABLE, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("Campaign") != "C_08":
                continue
            cfg = (row.get("Configuration") or "").lower()
            v, e = _parse_ve(row.get("Subgraph_Scale__V_E_", ""))
            if v is None:
                continue
            if "w/o" in cfg or "only" in cfg:
                out["before"] = (v, e)
            elif "w/" in cfg or "pruning" in cfg:
                out["after"] = (v, e)
    return out


def _load_bfs(campaign: str):
    if not os.path.isfile(IN_BFS):
        return None, None
    before = after = None
    with open(IN_BFS, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("campaign") != campaign:
                continue
            if row.get("BFS_mode") != "Forward_BFS_Directed":
                continue
            v, e = int(row["n_nodes"]), int(row["n_edges"])
            g = row.get("graph", "")
            if g == "w/o_Pruning_wo":
                before = (v, e)
            elif g == "w/Pruning_w":
                after = (v, e)
    if before and after:
        return before, after
    return None, None


def _load_graphml_pair(campaign: str):
    cc = campaign.replace("C_", "").strip()
    wo = os.path.join(_ROOT44, f"graph_wo_pruning_c{int(cc):02d}.graphml")
    w = os.path.join(_ROOT44, f"graph_w_pruning_c{int(cc):02d}.graphml")
    if not (os.path.isfile(wo) and os.path.isfile(w)):
        return None, None
    try:
        import networkx as nx

        G0 = nx.read_graphml(wo)
        G1 = nx.read_graphml(w)
        return (G0.number_of_nodes(), G0.number_of_edges()), (
            G1.number_of_nodes(),
            G1.number_of_edges(),
        )
    except Exception:
        return None, None


def _topology(campaign: str, table_c08: dict):
    if campaign == "C_08" and table_c08.get("before") and table_c08.get("after"):
        return table_c08["before"], table_c08["after"], "table_4_5_1_C08.csv"
    g = _load_graphml_pair(campaign)
    if g[0] and g[1]:
        return g[0], g[1], "graphml_4.4"
    b = _load_bfs(campaign)
    if b[0] and b[1]:
        return b[0], b[1], "results_451_bfs_frontier.csv"
    return (None, None), (None, None), "topology_unavailable"


def _cache_stats(campaign: str, rho: int = 3000):
    path = os.path.join(_ROOT44, f"llm_trace_cache_452_bench_{campaign}_r{rho}.json")
    if not os.path.isfile(path):
        path = os.path.join(_ROOT44, f"llm_trace_cache_452_bench_{campaign}.json")
    if not os.path.isfile(path):
        return None, "no_cache_file"
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        n_fp = len(data) if isinstance(data, dict) else 0
        return n_fp, f"cache_fp_count={n_fp};tokens_not_logged"
    except Exception as ex:
        return None, f"cache_read_error:{ex}"


def _llm_pct(row: dict):
    tc = _f(row.get("T_compile_ms"))
    tr = _f(row.get("T_retrieval_ms"))
    tl = _f(row.get("T_LLM_prune_ms"))
    if None in (tc, tr, tl):
        return None
    tot = tc + tr + tl
    return round(100.0 * tl / tot, 2) if tot else None


def run():
    table_c08 = _load_table_c08()
    pipe = {}
    with open(IN_PIPE, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            b = row.get("Battle") or ""
            if b.startswith("C_"):
                pipe[b] = row

    fieldnames = [
        "campaign",
        "T_total",
        "T_LLM_pct",
        "nodes_before",
        "edges_before",
        "nodes_after",
        "edges_after",
        "node_reduction_pct",
        "tokens_in",
        "tokens_out",
        "tokens_total",
        "api_fingerprint_classes",
        "note",
    ]
    rows = []
    for campaign in sorted(pipe.keys(), key=lambda x: (len(x), x)):
        prow = pipe[campaign]
        before, after, topo_src = _topology(campaign, table_c08)
        nb, eb = before if before else (None, None)
        na, ea = after if after else (None, None)
        nred = None
        if nb and na and nb > 0:
            nred = round(100.0 * (nb - na) / nb, 2)

        t_total = _f(prow.get("T_total_s"))
        t_llm_pct = _llm_pct(prow)
        fp_n, cache_note = _cache_stats(campaign)
        ti = prow.get("tokens_in", "")
        to = prow.get("tokens_out", "")
        tt = prow.get("tokens_total", "")

        notes = [str(prow.get("note") or "").strip()]
        notes.append(f"topology={topo_src}")
        notes.append(cache_note)
        if not tt:
            notes.append("tokens_in/out/total=NA")
        else:
            notes.append(f"tokens_p95={tt}")

        rows.append(
            {
                "campaign": campaign,
                "T_total": t_total,
                "T_LLM_pct": t_llm_pct,
                "nodes_before": nb,
                "edges_before": eb,
                "nodes_after": na,
                "edges_after": ea,
                "node_reduction_pct": nred,
                "tokens_in": ti if ti != "" else "",
                "tokens_out": to if to != "" else "",
                "tokens_total": tt if tt != "" else "",
                "api_fingerprint_classes": fp_n if fp_n is not None else "",
                "note": ";".join(x for x in notes if x),
            }
        )

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    return OUT, rows


if __name__ == "__main__":
    path, rows = run()
    for r in rows:
        print(r["campaign"], r["T_total"], r["T_LLM_pct"], r["node_reduction_pct"], flush=True)
    print("wrote", path, flush=True)
