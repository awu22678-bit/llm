# -*- coding: utf-8 -*-
"""
多 ρ（默认 3000 vs 100000）拓扑/剪枝对照：在 4.4 目录生成带后缀的 GML（不覆盖原 graph_*_c08.graphml），在 4.5 写出对比 CSV。
沿用 generate_dataset 噪声逻辑，仅改变 build_provenance_graph(noise_ratio=ρ)。

环境变量：
  RHO_COMPARE_LIST=3000,100000
  COMPARE_CAMPAIGN_IDS=8        或 5,8（多场会成倍增加 LLM 调用）
  SKIP_EXPORT_IF_PRESENT=1      若目标 GML 已存在则跳过 export（仅重算 BFS 表）
  DRY_RUN                       与 engine 一致；真实导出须 false 并消耗 API

输出（均在 4.5）：
  results_45_rho_pruning_compare.csv
  results_45_rho_bfs_frontier_compare.csv
  results_45_rho_topology_summary.csv

4.4 目录新增 GML：
  graph_wo_pruning_c{cc}_nr{rho}.graphml
  graph_w_pruning_c{cc}_nr{rho}.graphml

每张 (ρ,战役) 使用独立空缓存 JSON：llm_trace_cache_45compare_r{rho}_c{cid}.json ，避免命中主缓存。
"""
from __future__ import annotations

import csv
import os
import sys
from collections import deque

_ROOT5 = os.path.dirname(os.path.abspath(__file__))
_ROOT44 = os.path.join(_ROOT5, "..", "4.4")

OUT_PRUNE = os.path.join(_ROOT5, "results_45_rho_pruning_compare.csv")
OUT_BFS = os.path.join(_ROOT5, "results_45_rho_bfs_frontier_compare.csv")
OUT_SUMMARY = os.path.join(_ROOT5, "results_45_rho_topology_summary.csv")


def _parse_int_list(s: str, default):
    s = (s or "").strip()
    if not s:
        return list(default)
    out = []
    for x in s.split(","):
        x = x.strip()
        if x.isdigit():
            out.append(int(x))
    return out or list(default)


def _gml_names(cid: int, rho: int) -> tuple:
    pfx = f"c{cid:02d}"
    wo = f"graph_wo_pruning_{pfx}_nr{rho}.graphml"
    w = f"graph_w_pruning_{pfx}_nr{rho}.graphml"
    return wo, w


def _root(cid: int) -> str:
    return f"c{cid:02d}_v1"


def bfs_layer_sizes_directed(G, root: str) -> list:
    if root not in G:
        return []
    seen = {root}
    cur = [root]
    out = []
    while cur:
        out.append(len(cur))
        nxt = []
        for u in cur:
            for v in G.successors(u):
                if v not in seen:
                    seen.add(v)
                    nxt.append(v)
        cur = nxt
    return out


def bfs_layer_sizes_undirected(G, root: str) -> list:
    G_u = G.to_undirected()
    if root not in G_u:
        return []
    dist = {root: 0}
    q = deque([root])
    while q:
        u = q.popleft()
        for v in G_u.neighbors(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    m = max(dist.values()) if dist else 0
    layer = [0] * (m + 1)
    for d in dist.values():
        layer[d] += 1
    return layer


def main():
    rhos = _parse_int_list(os.getenv("RHO_COMPARE_LIST", ""), (3000, 100000))
    cids = _parse_int_list(os.getenv("COMPARE_CAMPAIGN_IDS", ""), (8,))
    skip_if = os.getenv("SKIP_EXPORT_IF_PRESENT", "0").lower() in ("1", "true", "yes")

    os.chdir(_ROOT44)
    if _ROOT44 not in sys.path:
        sys.path.insert(0, _ROOT44)

    import networkx as nx

    from generate_dataset import build_provenance_graph

    import engine_llm_trace_44 as eng
    import run_44_exp as r44

    prune_rows = []
    bfs_rows = []

    for rho in rhos:
        r44.PRUNING_RHO = rho
        print(f"=== build_provenance_graph rho={rho} ===", flush=True)
        G, gt = build_provenance_graph(noise_ratio=rho)

        for cid in cids:
            wo_rel, w_rel = _gml_names(cid, rho)
            wo_abs = os.path.join(_ROOT44, wo_rel)
            w_abs = os.path.join(_ROOT44, w_rel)

            if skip_if and os.path.isfile(wo_abs) and os.path.isfile(w_abs):
                print(f"[skip export] rho={rho} C_{cid:02d}", flush=True)
            else:
                cache_path = os.path.join(_ROOT44, f"llm_trace_cache_45compare_r{rho}_c{cid:02d}.json")
                with open(cache_path, "w", encoding="utf-8") as fp:
                    fp.write("{}")
                eng.CACHE_FILE = cache_path
                cache = eng.load_cache()
                ext = r44.run_442_export_one(G, gt, cid, wo_rel, w_rel, cache)
                eng.save_cache(cache)
                for row in ext:
                    row = dict(row)
                    row.insert(0, "Rho_Noise", rho) if False else None
                    # Dict insertion order: put rho first
                    prune_rows.append({"rho": rho, **row})

            # BFS on exported files
            import networkx as nx

            root = _root(cid)
            camp = f"C_{cid:02d}"
            for label_tag, rel in (("w/o_Pruning_wo", wo_rel), ("w/Pruning_w", w_rel)):
                path = os.path.join(_ROOT44, rel)
                if not os.path.isfile(path):
                    print("[skip bfs] missing", path, flush=True)
                    continue
                Gg = nx.read_graphml(path)
                ld = bfs_layer_sizes_directed(Gg, root)
                lu = bfs_layer_sizes_undirected(Gg, root)
                nv, me = Gg.number_of_nodes(), Gg.number_of_edges()
                for mode, arr in (("Forward_BFS_Directed", ld), ("Undirected_Physical_Tree", lu)):
                    bfs_rows.append(
                        {
                            "rho": rho,
                            "campaign": camp,
                            "graph": label_tag,
                            "BFS_mode": mode,
                            "n_nodes": nv,
                            "n_edges": me,
                            "root": root,
                            "num_layers": len(arr),
                            "layer_count_json": repr(arr),
                        }
                    )

    os.chdir(_ROOT5)

    if prune_rows:
        with open(OUT_PRUNE, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(
                f,
                fieldnames=[
                    "rho",
                    "Mode",
                    "Rho_Noise",
                    "Campaign",
                    "Total_Nodes",
                    "Total_Edges",
                    "Compression_Ratio",
                ],
            )
            w.writeheader()
            w.writerows(prune_rows)

    if bfs_rows:
        with open(OUT_BFS, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(
                f,
                fieldnames=[
                    "rho",
                    "campaign",
                    "graph",
                    "BFS_mode",
                    "n_nodes",
                    "n_edges",
                    "root",
                    "num_layers",
                    "layer_count_json",
                ],
            )
            w.writeheader()
            w.writerows(bfs_rows)

    # 窄表：每场 × ρ 的 w/o 无向波前 + w/ 规模（主文用）
    summary = []
    for rho in rhos:
        for cid in cids:
            camp = f"C_{cid:02d}"
            wo_u = None
            w_u = None
            n_wo = e_wo = n_w = e_w = None
            for r in bfs_rows:
                if r["rho"] != rho or r["campaign"] != camp:
                    continue
                if r["BFS_mode"] != "Undirected_Physical_Tree":
                    continue
                if r["graph"] == "w/o_Pruning_wo":
                    wo_u = r["layer_count_json"]
                    n_wo, e_wo = r["n_nodes"], r["n_edges"]
                elif r["graph"] == "w/Pruning_w":
                    w_u = r["layer_count_json"]
                    n_w, e_w = r["n_nodes"], r["n_edges"]
            cr = ""
            for pr in prune_rows:
                if pr["rho"] == rho and pr["Campaign"] == camp and "Pruning" in pr["Mode"] and "w/" in pr["Mode"]:
                    cr = pr["Compression_Ratio"]
            summary.append(
                {
                    "rho": rho,
                    "campaign": camp,
                    "n_nodes_wo": n_wo,
                    "n_edges_wo": e_wo,
                    "undirected_frontier_wo": wo_u,
                    "n_nodes_w": n_w,
                    "n_edges_w": e_w,
                    "undirected_frontier_w": w_u,
                    "edge_compression_ratio": cr,
                }
            )

    if summary:
        with open(OUT_SUMMARY, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
            w.writeheader()
            w.writerows(summary)

    print("[OK]", OUT_PRUNE, OUT_BFS, OUT_SUMMARY, flush=True)


if __name__ == "__main__":
    main()
