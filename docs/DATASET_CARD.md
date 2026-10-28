# Dataset Card — LLM-Trace Provenance Benchmark

## Overview

Synthetic multi-campaign APT provenance graph for §4.3–§4.5 system evaluation. Canonical generator: `4.3/generate_dataset.py` and `4.4/generate_dataset.py` (byte-identical copies).

| Field | Value |
|---|---|
| Generator | `generate_dataset.py` |
| `SEED` | `42` (`np.random.seed(42)`, `np.random.default_rng(42)`) |
| `NUM_CAMPAIGNS` | `20` (IDs `c00`–`c19`, stress subset `c21`–`c25` in `4.4/stress_subset_data.py`) |
| GT attack edges per campaign | **5** (chain `v1→v2→v3→v4→v5→v6`, edges on consecutive pairs) |
| Global GT attack edges | **100** (= 20 × 5) |
| Events per campaign | 6 attack events + hub-attached noise |

## ρ (noise_ratio) Definition

**ρ** is the target **total count of benign concurrent-session noise events** injected across all hub nodes in the full 20-campaign graph.

Allocation:

```
n_hubs_total = NUM_CAMPAIGNS × |HUB_LOCAL_IDS| = 20 × 3 = 60
noise_per_hub = max(1, ρ // n_hubs_total)
```

Each hub (`v2`, `v3`, `v4`) receives `noise_per_hub` Poisson-timed benign `concurrent_session` events in the hour before the hub timestamp, plus additional semantic-clone and strategic-poison events (below). Standard sweep levels: `{100, 200, 500, 1000, 3000, 5000, 10000}`.

At ρ=3000: `noise_per_hub = 50`, ≈3000 hub noise events + clones + strategic poison.

## 20 Campaigns

Each campaign `cid ∈ [0, 19]` is an independent 6-step LotL APT chain:

| Step | Local ID | Action (typical) | Role |
|---|---|---|---|
| 1 | `v1` | `ssh_login` | entry |
| 2 | `v2` | `proxy_connect` | **hub** (4A / bastion) |
| 3 | `v3` | `db_query` | **hub** (proxy / DB gateway) |
| 4 | `v4` | `permission_change` | **hub** (DB / staging) |
| 5 | `v5` | `file_archive` | archive |
| 6 | `v6` | `file_transfer` | exfil / alert node |

User personas rotate by campaign band: external contractors (0–4), internal devs (5–9), service accounts (10–14), DBAs (15–19). Host topology cycles over 5 templates (`cid % 5`) with per-campaign suffixes.

## 5 GT Edges per Campaign

Ground-truth attack edges (per campaign):

```
(cXX_v1, cXX_v2), (cXX_v2, cXX_v3), (cXX_v3, cXX_v4),
(cXX_v4, cXX_v5), (cXX_v5, cXX_v6)
```

Union over 20 campaigns → `attack_edge_set` of size 100. Non-attack edges (noise, clones, SIEM FP decoys, strategic poison) are never labeled as GT.

## Hub Clones

Three choke-point hubs per campaign: **`HUB_LOCAL_IDS = ("v2", "v3", "v4")`**.

### Concurrent hub noise

For each hub, `noise_per_hub` benign events drawn from action-specific `BENIGN_CMD_POOL` templates (SSH hops, proxy connects, SQL reads, chmod/tar variants) with mixed users and timestamps in `[hub_ts − 3600, hub_ts − 1]`.

### Semantic clones (per hub)

`n_clones = max(0, int(noise_per_hub × 0.05))` events from `SEMANTIC_CLONE_TEMPLATES` (tar/chmod/curl/scp variants) attached to the hub with `log_kind="semantic_clone"`. Mimics attack-adjacent commands without being GT.

### Strategic poison (campaigns 0–9)

`STRATEGIC_POISON_CAMPAIGN_IDS = range(10)`. For each active poison campaign, A1 parallel clones are inserted between choke predecessor/successor with near-identical action types but benign subjects/objects (`log_kind="strategic_poison"`). Breadth and clone count scale with ρ via `get_poison_strategy(ρ)`.

## §4.2 Heterogeneous Benchmark (separate from provenance graph)

| Field | Value |
|---|---|
| Script | `4.2/generate_benchmark.py` |
| Seed | `random.seed(42)`, `random.Random(42)` |
| Outputs | `llm_trace_benchmark_v1.csv` (500 rows), `llm_trace_stress_v1.csv` (75 rows) |
| Purpose | Zero-shot NL→SPL/SQL compilation benchmark; frozen after generation |

## Reproducibility

```python
from generate_dataset import build_provenance_graph
G, gt = build_provenance_graph(noise_ratio=3000)  # ρ=3000
# gt["attack_edge_set"]  → 100 GT edges
# gt["num_campaigns"]    → 20
```

Raw logs written to `provenance_raw_logs_nr{ρ}.jsonl` (override via `PROVENANCE_RAW_LOG_JSONL`).
