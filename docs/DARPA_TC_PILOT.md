# DARPA TC Pilot — Minimal External Validation (Not Full Reproduction)

Purpose: one-page defensibility that we **sampled** public provenance data; full LLM-Trace pipeline remains on the custom ZTA sandbox (§4.1).

## Scope (pilot only)

| Item | Pilot choice | Full study (out of scope here) |
|------|--------------|--------------------------------|
| Dataset | DARPA TC Engagement 3, **theia** or **cadets** JSON subset | All engagements, cross-host fusion |
| Volume | **1 attack scenario**, ≤ **5k** provenance edges after slice | ρ sweeps, 20 campaigns, choke-point synthesis |
| Task | Captain-style backward BFS + **optional** LLM edge scoring on **≤50** candidate pairs | Full MLE path + batch H_sem |
| Metrics | Precision/Recall on **published GT edge list** for scenario | F1 vs ρ, pipeline latency, token cost |
| API | `DRY_RUN=true` mock H_sem **or** ≤ **200** real LLM calls cap | Uncapped 4.3/4.4 runs |

## Procedure (≤1 person-day)

1. **Acquire:** download TC E3 theia/cadets provenance JSON + ground truth for one labeled attack (public TC repo / GAO-style scenario ID — record commit hash).
2. **Normalize:** map `(subject,predicate,object)` → unified event nodes `{eid,timestamp,action,src,dst}` compatible with `generate_dataset` edge schema (script: `tools/darpa_tc_import.py` — stub OK for pilot).
3. **Slice:** backward window from alert node, `I_causal` Δt = 3600s, cap **|E| ≤ 5000**.
4. **Baselines:** run existing `engine_siem` / `engine_watson` / `engine_captain` adapters on imported graph (no ZTA 4A/bastion fields — expect **schema gap**).
5. **LLM-Trace lite:** score top-50 candidate edges by temporal adjacency only; batch size 20; τ=0.85; **stop at budget**.
6. **Record:** single CSV row `{dataset, scenario, |V|, |E|, P, R, F1, llm_calls, wall_s, notes}`.

## Expected outcome (honest framing)

- **Likely:** SIEM/WATSON/Captain run; LLM-Trace lite improves precision on noisy fan-out vs WATSON, **below** custom-sandbox F1 (no LotL choke-point stress, no Text-to-SPL front-end).
- **Paper text:** “Pilot on DARPA TC confirms graph-pruning module generalizes to **foreign schema** with bounded API; **primary claims remain on ZTA dataset** where heterogeneity and dependency explosion are controlled.”

## Non-goals

- Replicating TC engagement-wide statistics, CADETS host-merge, or TC ground-truth disputes.
- Reporting MTTR / Text-to-SPL ESR on TC (no Splunk/SQL audit index).
- Replacing §4.3–§4.5 tables with TC numbers.

## Artifacts

- `results_darpa_tc_pilot.csv` (one row minimum)
- `docs/DARPA_TC_PILOT.md` (this file)
- Optional: 1 figure — imported subgraph before/after prune (same layout as §4.4 C08)
