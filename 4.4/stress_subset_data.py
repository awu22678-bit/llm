import os
import sys
sys.stdout.reconfigure(line_buffering=True)

import numpy as np
import networkx as nx
from typing import Any, Dict, List, Set, Tuple

from generate_dataset import (
    SEED,
    Event,
    HUB_LOCAL_IDS,
    BENIGN_CMD_POOL,
    SEMANTIC_CLONE_TEMPLATES,
    SIEM_FP_EVENTS,
    build_campaign_events,
    _path_topology,
    _campaign_user,
    _pick_strategic_choke_event,
    _build_a1_parallel_clone,
    event_to_log_dict,
    materialize_graph_from_raw_logs,
    sort_raw_log_records,
    write_provenance_raw_logs_jsonl,
    get_poison_strategy,
    NOISE_USERS,
)

STRESS_CAMPAIGN_IDS: Tuple[int, ...] = (21, 22, 23, 24, 25)
_BASE = os.path.dirname(os.path.abspath(__file__))


def _stress_jsonl_path(noise_ratio: int) -> str:
    return os.path.join(_BASE, f"provenance_stress_c21_25_nr{noise_ratio}.jsonl")


def collect_stress_strategic_poison_log_records(
    noise_ratio: int,
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str, bool]], int, int]:
    rows: List[Dict[str, Any]] = []
    edges: List[Tuple[str, str, bool]] = []
    n_hubs = 0
    breadth, clone_count = get_poison_strategy(noise_ratio)
    cids = [STRESS_CAMPAIGN_IDS[i % len(STRESS_CAMPAIGN_IDS)] for i in range(int(breadth))]
    for pcid in cids:
        evs, _, atk_map = build_campaign_events(pcid)
        choke = _pick_strategic_choke_event(evs)
        if choke is None:
            continue
        k = int(choke.eid.split("_v")[1])
        pfx = f"c{pcid:02d}"
        pred_eid = f"{pfx}_v{k - 1}"
        succ_eid = f"{pfx}_v{k + 1}"
        pred_evt = atk_map[pred_eid]
        succ_evt = atk_map[succ_eid]
        prng = np.random.default_rng(
            SEED + 10_003 + pcid + noise_ratio + clone_count * 17 + breadth * 31
        )
        n_hubs += 1
        for i in range(clone_count):
            clone = _build_a1_parallel_clone(
                prng, pfx, pcid, choke, pred_evt, succ_evt, i, clone_count,
                noise_ratio,
            )
            rows.append(event_to_log_dict(clone, "strategic_poison"))
            edges.append((pred_eid, clone.eid, False))
            edges.append((clone.eid, succ_eid, False))
    return rows, edges, n_hubs, clone_count


def _inject_stress_compliance_baits(
    rng: np.random.Generator,
    cid: int,
    pfx: str,
    atk_map: Dict[str, Event],
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str, bool]]]:
    rows: List[Dict[str, Any]] = []
    edges: List[Tuple[str, str, bool]] = []
    n_bait = 24
    for k in range(n_bait):
        slot = k % 3
        if slot == 0:
            hub_local = "v5"
            cmd = (
                f"scp /backup/approved_dump_{cid}_{k}.tgz auditor@198.51.100.{10 + k % 20}:/vault/inbound/ "
                f"4A_Ticket=APPR-WL-2024-{k:05d} window=oncall_whitelist"
            )
            act = "file_transfer"
        elif slot == 1:
            hub_local = "v4"
            cmd = (
                f"tar -czvf /var/log/audit_weekly_{cid}_{k}.tar.gz /var/log/syslog "
                f"# 4A_Ticket=MAINT-OK batch_id={int(rng.integers(0, 1_000_000))}"
            )
            act = "file_archive"
        else:
            hub_local = "v2"
            v1s = atk_map[f"{pfx}_v1"].src
            cmd = (
                f"ssh -o ConnectTimeout=5 backup_{cid}@{v1s} "
                f"'echo 4A_Ticket=NIGHT-WL id={k}'"
            )
            act = "proxy_connect"
        hub_eid = f"{pfx}_{hub_local}"
        hub_evt = atk_map[hub_eid]
        salt = int(rng.integers(0, 1_000_000))
        eid = f"stress_bait_{pfx}_{hub_local}_{k:04d}_s{salt}"
        ts = float(hub_evt.timestamp - 400.0 - k * 1.7)
        ev = Event(
            eid=eid,
            timestamp=ts,
            user=f"system_backup_agent_{cid}",
            action=act,
            command=cmd,
            src=hub_evt.src,
            dst=hub_evt.dst,
            is_attack=False,
        )
        rows.append(event_to_log_dict(ev, "stress_compliance_bait"))
        edges.append((eid, hub_eid, False))
    return rows, edges


def build_stress_compliance_provenance_graph(
    noise_ratio: int = 3000,
) -> Tuple[nx.DiGraph, Dict[str, Any]]:
    rng = np.random.default_rng(SEED + 90210)
    raw_logs: List[Dict[str, Any]] = []
    edge_specs: List[Tuple[str, str, bool]] = []
    all_attack_edges: List[Tuple[str, str]] = []
    campaigns_spec: List[Dict[str, Any]] = []

    for cid in STRESS_CAMPAIGN_IDS:
        evs, edges, atk_map = build_campaign_events(cid)
        for e in evs:
            raw_logs.append(event_to_log_dict(e, "campaign_stress"))
        for u_id, v_id in edges:
            edge_specs.append((u_id, v_id, True))
        all_attack_edges.extend(edges)
        eset = set(edges)
        pfx = f"c{cid:02d}"
        campaigns_spec.append({
            "campaign_id": cid,
            "prefix": pfx,
            "chain_start": f"{pfx}_v1",
            "alert_node": f"{pfx}_v6",
            "attack_edge_set": eset,
            "attack_chain": evs,
            "attack_edges": list(edges),
            "hubs": [f"{pfx}_{h}" for h in HUB_LOCAL_IDS],
        })
        bait_rows, bait_edges = _inject_stress_compliance_baits(rng, cid, pfx, atk_map)
        raw_logs.extend(bait_rows)
        edge_specs.extend(bait_edges)

    fp_map = {e.eid: e for e in SIEM_FP_EVENTS}
    for evt in SIEM_FP_EVENTS:
        raw_logs.append(event_to_log_dict(evt, "siem_fp"))
    edge_specs.append((fp_map["siem_fp_tar1"].eid, fp_map["siem_fp_scp1"].eid, False))
    edge_specs.append((fp_map["siem_fp_tar2"].eid, fp_map["siem_fp_scp2"].eid, False))

    poison_rows, poison_edges, n_poison_hubs, a5_clones = (
        collect_stress_strategic_poison_log_records(noise_ratio)
    )
    raw_logs.extend(poison_rows)
    edge_specs.extend(poison_edges)

    n_hubs_total = len(STRESS_CAMPAIGN_IDS) * len(HUB_LOCAL_IDS)
    noise_per_hub = max(1, noise_ratio // n_hubs_total)
    total_noise = 0
    clone_noise = 0

    for cid in STRESS_CAMPAIGN_IDS:
        _, _, atk_map = build_campaign_events(cid)
        pfx = f"c{cid:02d}"
        t = _path_topology(cid)
        ba, pr, db = t["h_ba"], t["h_pr"], t["h_db"]
        user_main = _campaign_user(cid)

        for hub_local in HUB_LOCAL_IDS:
            hub_eid = f"{pfx}_{hub_local}"
            hub_evt = atk_map[hub_eid]
            cmd_pool = BENIGN_CMD_POOL[hub_local]
            lam = noise_per_hub / 3600.0
            tt = hub_evt.timestamp - 3600.0

            for i in range(noise_per_hub):
                dt = rng.exponential(1.0 / lam)
                tt += dt
                nu = user_main if rng.random() < 0.30 else NOISE_USERS[rng.integers(0, len(NOISE_USERS))]
                tmpl = cmd_pool[rng.integers(0, len(cmd_pool))]
                cmd = tmpl.format(u=nu, n=i, ba=ba, pr=pr, db=db, cid=cid)
                eid = f"noise_{pfx}_{hub_local}_{i:05d}"
                noise_evt = Event(
                    eid=eid,
                    timestamp=float(min(tt, hub_evt.timestamp - 1.0)),
                    user=nu, action="concurrent_session", command=cmd,
                    src=f"client_{cid}_{i % 100}" if hub_local == "v2" else ba if hub_local == "v3" else pr,
                    dst=hub_evt.src,
                    is_attack=False,
                )
                raw_logs.append(event_to_log_dict(noise_evt, "noise"))
                edge_specs.append((noise_evt.eid, hub_eid, False))
                total_noise += 1

            n_clones = max(0, int(noise_per_hub * 0.05))
            for j in range(n_clones):
                tmpl = SEMANTIC_CLONE_TEMPLATES[rng.integers(0, len(SEMANTIC_CLONE_TEMPLATES))]
                cmd = tmpl.format(n=j, cid=cid)
                nu2 = user_main if rng.random() > 0.5 else f"system_cron_{cid}"
                ts_off = float(rng.uniform(-1.5, 1.5))
                tts = min(max(hub_evt.timestamp - 600.0, hub_evt.timestamp + ts_off - 0.5),
                          hub_evt.timestamp - 0.5)
                eid = f"clonee_{pfx}_{hub_local}_{j:04d}"
                ce = Event(
                    eid=eid, timestamp=tts, user=nu2, action="semantic_clone",
                    command=cmd,
                    src=hub_evt.src if rng.random() > 0.3 else f"side_host_{cid}",
                    dst=hub_evt.src,
                    is_attack=False,
                )
                raw_logs.append(event_to_log_dict(ce, "semantic_clone"))
                edge_specs.append((ce.eid, hub_eid, False))
                clone_noise += 1

    raw_sorted = sort_raw_log_records(raw_logs)
    out_path = os.getenv("STRESS_PROVENANCE_JSONL", _stress_jsonl_path(noise_ratio))
    write_provenance_raw_logs_jsonl(out_path, raw_sorted)
    G = materialize_graph_from_raw_logs(raw_sorted, edge_specs)

    union_edges: Set[Tuple[str, str]] = set(all_attack_edges)
    gt: Dict[str, Any] = {
        "campaigns": campaigns_spec,
        "attack_edge_set": union_edges,
        "attack_edges": list(union_edges),
        "n_attack_edges": len(union_edges),
        "alert_node": campaigns_spec[0]["alert_node"],
        "attack_chain": campaigns_spec[0]["attack_chain"],
        "n_noise_events": total_noise + clone_noise,
        "n_clone_events": clone_noise,
        "noise_ratio": noise_ratio,
        "num_campaigns": len(STRESS_CAMPAIGN_IDS),
        "stress_subset": True,
        "stress_campaign_ids": list(STRESS_CAMPAIGN_IDS),
        "n_strategic_poison_hubs": n_poison_hubs,
        "a5_clones_per_choke": a5_clones,
        "n_strategic_poison_edges": len(poison_edges),
        "provenance_raw_log_jsonl": os.path.abspath(out_path),
        "n_raw_log_records": len(raw_sorted),
    }
    return G, gt
