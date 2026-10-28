# -*- coding: utf-8 -*-
"""Hub collision gate (C4). Exit non-zero if fail."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import networkx as nx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graph", type=Path, required=True)
    ap.add_argument("--min-degree", type=int, default=15)
    ap.add_argument("--hub-substr", default="appgw")
    args = ap.parse_args()
    data = json.loads(args.graph.read_text(encoding="utf-8"))
    G = nx.node_link_graph(data)
    # hub proxy: nodes with dst/host containing appgw or high degree
    degrees = []
    for n, d in G.nodes(data=True):
        deg = G.in_degree(n) + G.out_degree(n)
        degrees.append((n, deg, d.get("host"), d.get("action")))
    degrees.sort(key=lambda x: -x[1])
    top = degrees[:10]
    max_deg = degrees[0][1] if degrees else 0
    ok = max_deg >= args.min_degree
    report = {"ok": ok, "max_deg": max_deg, "min_degree": args.min_degree, "top": top[:5]}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not ok:
        sys.exit(2)


if __name__ == "__main__":
    main()
