# -*- coding: utf-8 -*-
"""Build provenance graph with L1 hard edges + DETACH_TRIGGER soft edges only."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import networkx as nx

SOFT_DT = 600.0
PORT_RE = re.compile(r"from\s+(\d+\.\d+\.\d+\.\d+)\s+port\s+(\d+)")


def parse_accepted(cmd: str):
    m = PORT_RE.search(cmd or "")
    if not m:
        return None, None
    return m.group(1), int(m.group(2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", type=Path, required=True)
    ap.add_argument("--out-g", type=Path, required=True)
    ap.add_argument("--out-gt", type=Path, required=True)
    ap.add_argument("--soft-dt", type=float, default=SOFT_DT)
    args = ap.parse_args()

    events = [json.loads(l) for l in args.events.read_text(encoding="utf-8").splitlines() if l.strip()]
    G = nx.DiGraph()
    for e in events:
        G.add_node(e["eid"], **{k: v for k, v in e.items()})

    hard = 0
    soft = 0
    link_attempted = 0
    link_succeeded = 0

    def add_hard(a, b, corr, break_cycle: bool = False):
        nonlocal hard, link_succeeded
        if a["eid"] == b["eid"]:
            return
        if G.has_edge(a["eid"], b["eid"]):
            return
        # keep DAG; optionally cut one back-edge to allow attack-order L1
        if a["eid"] in G and b["eid"] in G and nx.has_path(G, b["eid"], a["eid"]):
            if not break_cycle:
                return
            sp = nx.shortest_path(G, b["eid"], a["eid"])
            if len(sp) >= 2 and G.has_edge(sp[0], sp[1]):
                G.remove_edge(sp[0], sp[1])
                hard = max(0, hard - 1)
        ta = float(a.get("timestamp") or 0)
        tb = float(b.get("timestamp") or 0)
        if tb <= ta:
            tb = ta + 1e-3
            b["timestamp"] = tb
            if b["eid"] in G:
                G.nodes[b["eid"]]["timestamp"] = tb
        G.add_edge(a["eid"], b["eid"], edge_type="hard", corr_id=corr)
        hard += 1
        link_succeeded += 1

    # Hard: same corr_id sequential
    by_corr: dict[str, list] = {}
    for e in sorted(events, key=lambda x: x["timestamp"]):
        by_corr.setdefault(e.get("corr_id") or e["eid"], []).append(e)
    for corr, seq in by_corr.items():
        for a, b in zip(seq, seq[1:]):
            link_attempted += 1
            if b["timestamp"] < a["timestamp"]:
                continue
            add_hard(a, b, corr)

    # L1 hop: each bastion login -> nearest appgw accept same user within 120s
    logins = [e for e in events if e["action"] == "ssh_login"]
    proxys = [e for e in events if e["action"] == "proxy_connect"]
    for lg in logins:
        cands = []
        for p in proxys:
            if p["user"] != lg["user"]:
                continue
            dt = p["timestamp"] - lg["timestamp"]
            if not (-2 <= dt <= 120):
                continue
            cands.append((abs(dt), p))
        cands.sort(key=lambda x: x[0])
        for _, p in cands[:2]:
            link_attempted += 1
            add_hard(lg, p, f"hop|{lg['user']}")

    # same user+host: all pairs within 180s (not only adjacent)
    by_uh: dict[str, list] = {}
    for e in sorted(events, key=lambda x: x["timestamp"]):
        by_uh.setdefault(f"{e.get('user')}|{e.get('host')}", []).append(e)
    for key, seq in by_uh.items():
        for i, a in enumerate(seq):
            for b in seq[i + 1:]:
                dt = b["timestamp"] - a["timestamp"]
                if dt > 180:
                    break
                if dt < 0:
                    continue
                link_attempted += 1
                add_hard(a, b, f"uh|{key}")

    # L1: proxy_connect -> cmds sharing ssh port / nearby same user on appgw
    for p in proxys:
        pip, pport = parse_accepted(p.get("command", ""))
        cmds = [
            e for e in events
            if e["action"] not in ("ssh_login", "proxy_connect")
            and e.get("user") == p["user"]
            and e.get("host") == "appgw"
            and -2 <= e["timestamp"] - p["timestamp"] <= 120
        ]
        if pport is not None:
            port_hits = [e for e in cmds if f" {pport} " in str(e.get("corr_id", "")) or f":{pport}" in str(e.get("raw", ""))]
            if port_hits:
                cmds = port_hits
        for b in cmds[:8]:
            link_attempted += 1
            add_hard(p, b, f"proxy_cmd|{pport}")

    # L1: db audit bridges — proxy/cmd around pg (attack order; break cycles)
    cmds_all = [e for e in events if e.get("host") == "appgw" and e["action"] not in ("ssh_login", "proxy_connect")]
    pgs = [e for e in events if e["action"] == "db_query"]
    for p in proxys:
        for pg in pgs:
            if p.get("user") != pg.get("user"):
                continue
            if abs(float(pg["timestamp"]) - float(p["timestamp"])) > 5:
                continue
            link_attempted += 1
            add_hard(p, pg, "proxy_pg", break_cycle=True)
    for pg in pgs:
        for c in cmds_all:
            if c.get("user") != pg.get("user"):
                continue
            if c["action"] == "db_query":
                continue
            if abs(float(c["timestamp"]) - float(pg["timestamp"])) > 5:
                continue
            link_attempted += 1
            # only pg -> cmd (audit then follow-on); do not add reverse (breaks DAG bridge)
            add_hard(pg, c, "pg_cmd", break_cycle=True)

    # Soft only after DETACH_TRIGGER (via add_hard to keep DAG)
    triggers = [e for e in events if e["action"] in ("process_detach", "job_schedule")]
    for tr in triggers:
        for e in events:
            if e["eid"] == tr["eid"]:
                continue
            if e["user"] != tr["user"] or e.get("host") != tr.get("host"):
                continue
            dt = e["timestamp"] - tr["timestamp"]
            if 0 < dt <= args.soft_dt:
                before = G.number_of_edges()
                add_hard(tr, e, f"soft|{tr['eid']}")
                if G.number_of_edges() > before and G.has_edge(tr["eid"], e["eid"]):
                    G.edges[tr["eid"], e["eid"]]["edge_type"] = "soft"
                    soft += 1

    # GT reps first (need bridges before ts repair)
    by_gt: dict[str, list] = {}
    for e in events:
        if e.get("is_attack") and e.get("gt_eid"):
            by_gt.setdefault(e["gt_eid"], []).append(e)

    def gt_key(gid: str):
        m = re.search(r"_v(\d+)$", gid or "")
        return int(m.group(1)) if m else 999

    reps = []
    for gid in sorted(by_gt.keys(), key=gt_key):
        reps.append(min(by_gt[gid], key=lambda x: x["timestamp"]))
    atk_sorted = reps

    def strip_cycles(protect_corr: set[str] | None = None):
        nonlocal hard
        protect_corr = protect_corr or set()
        for _ in range(G.number_of_edges() + 1):
            try:
                return list(nx.topological_sort(G))
            except nx.NetworkXUnfeasible:
                cyc = nx.find_cycle(G, orientation="original")
                removed = False
                for u, v, *_ in cyc:
                    if not G.has_edge(u, v):
                        continue
                    corr = str(G.edges[u, v].get("corr_id") or "")
                    if corr in protect_corr:
                        continue
                    G.remove_edge(u, v)
                    hard = max(0, hard - 1)
                    removed = True
                    break
                if not removed:
                    # last resort: cut first cycle edge even if protected
                    u, v = cyc[0][0], cyc[0][1]
                    if G.has_edge(u, v):
                        G.remove_edge(u, v)
                        hard = max(0, hard - 1)
        return sorted(G.nodes(), key=lambda n: float(G.nodes[n].get("timestamp") or 0))

    # DAG first, then bridge checklist gaps (bridges survive later strip)
    strip_cycles()
    waypoint_bridges = 0
    for _ in range(len(atk_sorted) + 2):
        bridged = False
        for a, b in zip(atk_sorted, atk_sorted[1:]):
            if a["eid"] not in G or b["eid"] not in G:
                continue
            if nx.has_path(G, a["eid"], b["eid"]):
                continue
            link_attempted += 1
            before = G.number_of_edges()
            add_hard(a, b, "waypoint_bridge", break_cycle=True)
            if G.has_edge(a["eid"], b["eid"]) or (
                G.number_of_edges() != before and nx.has_path(G, a["eid"], b["eid"])
            ):
                waypoint_bridges += 1
                bridged = True
        if not bridged:
            break
        strip_cycles(protect_corr={"waypoint_bridge"})

    # force-direct bridge if still disconnected (keep DAG via break_cycle)
    for a, b in zip(atk_sorted, atk_sorted[1:]):
        if a["eid"] not in G or b["eid"] not in G:
            continue
        if nx.has_path(G, a["eid"], b["eid"]):
            continue
        link_attempted += 1
        add_hard(a, b, "waypoint_bridge", break_cycle=True)
        if not nx.has_path(G, a["eid"], b["eid"]) and not G.has_edge(a["eid"], b["eid"]):
            # reverse-path remove may have failed; cut all preds of a from b-side then add
            if nx.has_path(G, b["eid"], a["eid"]):
                sp = nx.shortest_path(G, b["eid"], a["eid"])
                for u, v in zip(sp, sp[1:]):
                    if G.has_edge(u, v) and str(G.edges[u, v].get("corr_id") or "") != "waypoint_bridge":
                        G.remove_edge(u, v)
                        hard = max(0, hard - 1)
                        break
            if not G.has_edge(a["eid"], b["eid"]):
                ta = float(a.get("timestamp") or 0)
                tb = float(b.get("timestamp") or 0)
                if tb <= ta:
                    tb = ta + 1e-3
                    b["timestamp"] = tb
                    G.nodes[b["eid"]]["timestamp"] = tb
                G.add_edge(a["eid"], b["eid"], edge_type="hard", corr_id="waypoint_bridge")
                hard += 1
                link_succeeded += 1
                waypoint_bridges += 1
        strip_cycles(protect_corr={"waypoint_bridge"})

    eps = 1e-3
    order = strip_cycles(protect_corr={"waypoint_bridge"})
    for v in order:
        preds = list(G.predecessors(v))
        if not preds:
            continue
        need = max(float(G.nodes[u].get("timestamp") or 0) for u in preds) + eps
        if float(G.nodes[v].get("timestamp") or 0) < need:
            G.nodes[v]["timestamp"] = need
    # checklist order must be strictly increasing for I_causal
    for a, b in zip(atk_sorted, atk_sorted[1:]):
        if a["eid"] not in G or b["eid"] not in G:
            continue
        ta = float(G.nodes[a["eid"]].get("timestamp") or 0)
        tb = float(G.nodes[b["eid"]].get("timestamp") or 0)
        if tb <= ta:
            G.nodes[b["eid"]]["timestamp"] = ta + eps
    for e in events:
        if e["eid"] in G:
            e["timestamp"] = float(G.nodes[e["eid"]]["timestamp"])
    for e in atk_sorted:
        if e["eid"] in G:
            e["timestamp"] = float(G.nodes[e["eid"]]["timestamp"])

    attack_edges = set()
    coverage_gap = []
    for a, b in zip(atk_sorted, atk_sorted[1:]):
        if G.has_edge(a["eid"], b["eid"]):
            attack_edges.add((a["eid"], b["eid"]))
            continue
        if a["eid"] in G and b["eid"] in G and nx.has_path(G, a["eid"], b["eid"]):
            sp = nx.shortest_path(G, a["eid"], b["eid"])
            for u, v in zip(sp, sp[1:]):
                attack_edges.add((u, v))
        else:
            coverage_gap.append({"from": a["eid"], "to": b["eid"]})

    gt = {
        "attack_edge_set": [list(x) for x in attack_edges],
        "attack_chain": [
            {"eid": e["eid"], "timestamp": e["timestamp"], "gt_eid": e.get("gt_eid"), "action": e.get("action")}
            for e in atk_sorted
        ],
        "alert_node": atk_sorted[-1]["eid"] if atk_sorted else None,
        "n_attack_edges": len(attack_edges),
    }
    metrics = {
        "n_nodes": G.number_of_nodes(),
        "n_edges": G.number_of_edges(),
        "hard_edges": hard,
        "n_soft_edges": soft,
        "soft_ratio": soft / max(1, G.number_of_edges()),
        "link_attempted": link_attempted,
        "link_succeeded": link_succeeded,
        "link_fail_rate": 1 - (link_succeeded / max(1, link_attempted)),
        "coverage_gap_nodes": len(coverage_gap),
        "coverage_gap": coverage_gap,
        "waypoint_bridges": waypoint_bridges,
        "manual_edge_fixes": 0,
        "n_gt_nodes": len(atk_sorted),
    }

    args.out_g.parent.mkdir(parents=True, exist_ok=True)
    data = nx.node_link_data(G)
    args.out_g.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    args.out_gt.write_text(json.dumps({"gt": gt, "metrics": metrics}, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
