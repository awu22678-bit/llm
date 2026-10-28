# F1 & MTTR canonical metrics (updated)

## F1 authority table

| Setting | Section | Source | F1 | Notes |
|---------|---------|--------|-----|-------|
| ρ=3000 four-system compare | §4.4.1 | `4.3/results_431.csv` | **0.96** | LLM-Trace; P=R=0.96; **main headline** |
| RAG ablation main set | §4.5.1 | `4.4/results_441_rag_prf_summary.csv` | **0.94 / 0.92** | w/ RAG vs w/o RAG; **not same run as 431** |
| RAG stress C_21–C_25 | §4.5.1 | `4.4/results_441_stress_rag_prf_summary.csv` | **1.0 / 0.6** | RAG decisive here |
| ρ=10000 | §4.4.2 | `4.3/results_432.csv` | **0.92** | robustness |
| Three-level L3 | §4.5.2 | `4.3/results_three_level_ablation.csv` | **0.96** | aligned with 431 |

### Cross-reference rule (P0)

- Abstract & §4.4.1 headline: **F1=0.96 @ ρ=3000** (`results_431.csv`).
- §4.5 RAG: **0.94 vs 0.92** on main set — explain: *RAG ablation re-run with enable_rag toggle; macro TP/FP differs from 431 by 2 edges*.
- Never write “RAG improves main F1 from 0.92 to 0.96”.

## Three-level ablation (`results_three_level_ablation.csv`)

| Stage | Macro F1 | FP | Interpretation |
|-------|----------|-----|----------------|
| L1 Captain BFS | 0.059 | 3168 | full predecessor closure |
| L2 I_causal edge-set | 0.059 | 3168 | temporal filter; **F1 unchanged** at edge-set metric |
| L3 LLM MLE path | 0.96 | 4 | single-path output; **F1 gain here** |

Per-campaign edge cardinality (ρ=3000): I_causal ~161–169 edges → MLE path **5 edges** (~97% compression).

## Latency

| Metric | Value | Protocol |
|--------|-------|----------|
| 20-campaign batch | 928 s | `results_431.csv` Time_ms |
| Single campaign cold | 15–18 s | `results_452_cost_qoa_summary.csv`; **n=1** |
| Captain simplified | 2 ms | `results_431.csv` |
| Multiseed C_08 | F1=1.0 (seeds 42–44) | `results_441_multiseed_summary.csv`; **n=3, one campaign only** |

## Token / LLM calls

- Engine does not log tokens yet; use **fingerprint classes ~139–152 / campaign** from `results_452_cost_qoa_summary.csv` as proxy.
- LLM wall-clock share ~99.5% of pipeline.
