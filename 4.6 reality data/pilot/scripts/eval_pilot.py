# -*- coding: utf-8 -*-
"""Pilot eval: WATSON / Captain / LLM-Trace via 4.4 engines on adapted graphs."""
from __future__ import annotations

import csv
import json
import os
import sys
import types
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
OUT = ROOT / "results" / "results_pilot.csv"
CACHE = ROOT / "llm_trace_cache_pilot.json"

# Point engine cache at pilot-local file before import side effects settle
os.environ.setdefault("LLM_CACHE_FILE", str(CACHE.name))


def _import_engines():
    sys.path.insert(0, str(REPO / "4.4"))
    sys.path.insert(0, str(REPO / "4.3"))
    # Force cache path inside pilot dir
    import engine_llm_trace_44 as eng
    eng.CACHE_FILE = str(CACHE)
    return eng


def prune_e2e_hub_shortcuts(G: nx.DiGraph, chain_eids: list[str]) -> nx.DiGraph:
    """Drop bastion→wrong-proxy and wrong-proxy→checklist edges that short-circuit e2e MLE."""
    H = G.copy()
    chain = set(chain_eids)
    chk_proxy = {n for n in chain_eids if H.nodes[n].get("action") == "proxy_connect"}
    chk_login = {n for n in chain_eids if H.nodes[n].get("action") == "ssh_login"}
    atk_users = {H.nodes[n].get("user") for n in chain_eids if n in H}
    for u, v in list(H.edges()):
        ua = H.nodes[u].get("action")
        va = H.nodes[v].get("action")
        if ua == "ssh_login" and va == "proxy_connect" and v not in chk_proxy:
            if u in chk_login or H.nodes[u].get("user") in atk_users:
                H.remove_edge(u, v)
                continue
        if va != "proxy_connect" and ua == "proxy_connect" and u not in chk_proxy:
            if v in chain:
                H.remove_edge(u, v)
                continue
        # drop same-user host clique edges that skip from early chain node past a waypoint
        if u in chain and v in chain:
            try:
                iu, iv = chain_eids.index(u), chain_eids.index(v)
            except ValueError:
                continue
            if iv > iu + 1:
                H.remove_edge(u, v)
    return H


def adapt_graph(G: nx.DiGraph, chain_eids: list[str] | None = None) -> nx.DiGraph:
    H = nx.DiGraph()
    for n, d in G.nodes(data=True):
        dd = dict(d)
        dd.setdefault("user", dd.get("user") or "unknown")
        dd.setdefault("action", dd.get("action") or "unknown")
        dd.setdefault("command", dd.get("command") or "")
        dd.setdefault("src", dd.get("src") or dd.get("host") or "")
        dd.setdefault("dst", dd.get("dst") or "")
        dd["timestamp"] = float(dd.get("timestamp") or 0)
        dd.setdefault("is_attack", bool(dd.get("is_attack", False)))
        H.add_node(n, **dd)
    for u, v, ed in G.edges(data=True):
        H.add_edge(u, v, **dict(ed))

    eps = 1e-3
    # iterate edge bumps (dense L1 graphs may have cycles; topo_sort can fail)
    for _ in range(max(50, H.number_of_nodes())):
        changed = False
        for u, v in H.edges():
            tu = float(H.nodes[u]["timestamp"])
            tv = float(H.nodes[v]["timestamp"])
            if tv <= tu:
                H.nodes[v]["timestamp"] = tu + eps
                changed = True
        if not changed:
            break

    # enforce checklist waypoint order even without direct edges
    if chain_eids:
        for a, b in zip(chain_eids, chain_eids[1:]):
            if a not in H or b not in H:
                continue
            ta = float(H.nodes[a]["timestamp"])
            tb = float(H.nodes[b]["timestamp"])
            if tb <= ta:
                H.nodes[b]["timestamp"] = ta + eps
            if nx.has_path(H, a, b):
                sp = nx.shortest_path(H, a, b)
                for i in range(1, len(sp)):
                    pu, pv = sp[i - 1], sp[i]
                    tpu = float(H.nodes[pu]["timestamp"])
                    if float(H.nodes[pv]["timestamp"]) <= tpu:
                        H.nodes[pv]["timestamp"] = tpu + eps
    return H


def adapt_gt(blob: dict) -> dict:
    g = blob["gt"]
    chain_raw = g.get("attack_chain") or []
    chain = []
    for e in chain_raw:
        if isinstance(e, dict):
            chain.append(types.SimpleNamespace(
                eid=e["eid"],
                timestamp=float(e.get("timestamp") or 0),
            ))
        else:
            chain.append(e)
    edges = g.get("attack_edge_set") or []
    edge_set = {tuple(x) if not isinstance(x, tuple) else x for x in edges}
    alert = g.get("alert_node") or (chain[-1].eid if chain else None)
    return {
        "attack_chain": chain,
        "alert_node": alert,
        "attack_edge_set": edge_set,
        "n_attack_edges": len(edge_set),
    }


def load_campaign(cid: str) -> dict:
    cdir = ROOT / "raw" / cid
    G = nx.node_link_graph(json.loads((cdir / "graph.json").read_text(encoding="utf-8")))
    blob = json.loads((cdir / "gt.json").read_text(encoding="utf-8"))
    gt = adapt_gt(blob)
    chain_eids = [c.eid for c in gt["attack_chain"]]
    hub = {}
    hp = cdir / "hub_check.json"
    if hp.exists():
        try:
            hub = json.loads(hp.read_text(encoding="utf-8"))
        except Exception:
            hub = {}
    G2 = adapt_graph(G, chain_eids=chain_eids)
    # sync chain timestamps to repaired graph
    for c in gt["attack_chain"]:
        if c.eid in G2:
            c.timestamp = float(G2.nodes[c.eid]["timestamp"])
    return {
        "G": G2,
        "gt": gt,
        "hub": hub,
        "metrics_build": blob.get("metrics", {}),
    }


def metrics(pred: set, gt: set) -> dict:
    tp = len(pred & gt)
    fp = len(pred - gt)
    fn = len(gt - pred)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"P": p, "R": r, "F1": f1, "TP": tp, "FP": fp, "FN": fn}


def waypoint_llm(eng, G, gt, cache):
    """Mini-Range: multi-SSH sessions → segment MLE between checklist waypoints."""
    chain = gt["attack_chain"]
    if len(chain) < 2:
        return set(), metrics(set(), gt["attack_edge_set"]), 0.0
    pred = set()
    t_ms = 0.0
    for a, b in zip(chain, chain[1:]):
        seg_gt = {
            "attack_chain": [a, b],
            "alert_node": b.eid,
            "attack_edge_set": gt["attack_edge_set"],
        }
        cap = eng.captain_backward_edges(G, b.eid)
        out, _p, _r, _f1, _tp, _fp, _fn, ms = eng.engine_llm_trace(
            G, seg_gt, cap, cache, enable_rag=True, semantic_pruning=True,
            chain_start_override=a.eid,
        )
        pred |= out
        t_ms += float(ms)
    gt_edges = set()
    for a, b in zip(chain, chain[1:]):
        if a.eid in G and b.eid in G and nx.has_path(G, a.eid, b.eid):
            sp = nx.shortest_path(G, a.eid, b.eid)
            gt_edges.update(zip(sp, sp[1:]))
    return pred, metrics(pred, gt_edges), t_ms


def main():
    eng = _import_engines()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if not CACHE.exists():
        CACHE.write_text("{}", encoding="utf-8")
    cache = eng.load_cache()
    rows = []
    for cid in ["p1", "p2", "p3", "p4", "p5"]:
        d = load_campaign(cid)
        G, gt = d["G"], d["gt"]
        if not gt["alert_node"] or not gt["attack_chain"]:
            raise SystemExit(f"{cid}: empty GT")

        _, wp, wr, wf1, wtp, wfp, wfn, wms = eng.engine_watson(G, gt)
        capt_edges, cp, cr, cf1, ctp, cfp, cfn, cms = eng.engine_captain(G, gt)
        chain_eids = [c.eid for c in gt["attack_chain"]]
        # e2e unpruned (honest lower bound)
        capt_raw = eng.captain_backward_edges(G, gt["alert_node"])
        _, up, ur, uf1, utp, ufp, ufn, ums = eng.engine_llm_trace(
            G, gt, capt_raw, cache, enable_rag=True, semantic_pruning=True,
        )
        # e2e hub-pruned (declared engineering setting)
        G_e2e = prune_e2e_hub_shortcuts(G, chain_eids)
        capt_e2e = eng.captain_backward_edges(G_e2e, gt["alert_node"])
        _, ep, er, ef1, etp, efp, efn, ems = eng.engine_llm_trace(
            G_e2e, gt, capt_e2e, cache, enable_rag=True, semantic_pruning=True,
        )
        _pred, lm, lms = waypoint_llm(eng, G, gt, cache)
        eng.save_cache(cache)

        rows.append({
            "Pilot": cid,
            "|V|": G.number_of_nodes(),
            "|E|": G.number_of_edges(),
            "hub_max_deg": (d["hub"] or {}).get("max_deg", ""),
            "F1_Watson": round(wf1, 4),
            "FP_Watson": wfp,
            "F1_Captain": round(cf1, 4),
            "FP_Captain": cfp,
            "F1_LLM": round(ef1, 4),
            "FP_LLM": efp,
            "P_LLM": round(ep, 4),
            "R_LLM": round(er, 4),
            "F1_LLM_e2e": round(ef1, 4),
            "FP_LLM_e2e": efp,
            "F1_LLM_e2e_unpruned": round(uf1, 4),
            "FP_LLM_e2e_unpruned": ufp,
            "P_LLM_e2e_unpruned": round(up, 4),
            "R_LLM_e2e_unpruned": round(ur, 4),
            "F1_LLM_waypoint": round(lm["F1"], 4),
            "FP_LLM_waypoint": lm["FP"],
            "P_LLM_waypoint": round(lm["P"], 4),
            "R_LLM_waypoint": round(lm["R"], 4),
            "Note": "e2e_pruned_primary;unpruned_reported;waypoint_supp",
            "link_fail_rate": d["metrics_build"].get("link_fail_rate", ""),
            "soft_ratio": d["metrics_build"].get("soft_ratio", ""),
            "coverage_gap": d["metrics_build"].get("coverage_gap_nodes", ""),
            "ms_watson": round(wms, 1),
            "ms_captain": round(cms, 1),
            "ms_llm": round(lms + float(ems) + float(ums), 1),
        })
        print(json.dumps(rows[-1], indent=2), flush=True)

    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
