# Paper table/figure ↔ CSV mapping

Canonical paths relative to repo root. **`note` semantics** apply only where a `note` column exists.

## 4.3 — RQ2 / E_prov robustness

| Table/Figure ID | CSV path | Key columns | `note` / field semantics |
|-----------------|----------|-------------|--------------------------|
| Table 4-3-1, Fig 4-3-1 | `4.3/results_431.csv` | `System`, `Precision`, `Recall`, `F1_Score`, `TP`, `FP`, `FN`, `Time_ms` | No `note` column. One row per baseline (SIEM, WATSON, Captain, LLM-Trace) at **ρ=3000** on the 20-campaign / 100-GT-edge suite. `Time_ms` is end-to-end batch wall clock for that system run (LLM-Trace includes cold API + cache effects). |
| Table 4-3-2, Fig 4-3-2 | `4.3/results_432.csv` | `System`, `Noise_Ratio`, `A5_Clones`, `N_A1_Total`, `Precision`, `Recall`, `F1_Score` | No `note` column. **Noise_Ratio** = ρ. **A5_Clones** = clone depth from `get_poison_strategy(ρ)`. **N_A1_Total** = total injected clone events at that ρ. Four systems × seven ρ levels. |

## 4.4 — RAG & pruning ablation

| Table/Figure ID | CSV path | Key columns | `note` / field semantics |
|-----------------|----------|-------------|--------------------------|
| Table 4-4-1 (macro) | `4.4/results_441_rag_prf_summary.csv` | `Mode`, `Enable_RAG`, `FP`, `FN`, `TP`, `Precision`, `Recall`, `F1` | No `note` column. Micro-aggregate over **20 campaigns / 100 GT edges** for RAG on vs off. |
| Table 4-4-1 (detail) | `4.4/results_441_rag_ablation.csv` | `Campaign_ID`, `Mode`, `FP`, `FN`, `TP`, `H_sem_throat`, `Path_Retained`, `Recall`, `Precision`, `F1` | No `note` column. Per-campaign rows. **H_sem_throat**: cached semantic score on throat edge. **Path_Retained**: all 5 GT edges ⊆ predicted path. |
| Table 4-4-1 stress (macro) | `4.4/results_441_stress_rag_prf_summary.csv` | same as 441 summary | Stress subset **C_21–C_25 / 25 GT edges**. |
| Table 4-4-1 stress (detail) | `4.4/results_441_stress_rag_ablation.csv` | same as 441 detail | Per-campaign stress rows. |
| Table 4-4-2 | `4.4/results_442_pruning_ablation.csv` | `Mode`, `Rho_Noise`, `Campaign`, `Total_Nodes`, `Total_Edges`, `Compression_Ratio` | No `note` column. **w/o Pruning** = I_causal subgraph export; **w/ Pruning** = MLE single-path chain. **Compression_Ratio** = edge-count reduction vs w/o. |

## 4.5 — Complexity & pipeline latency

| Table/Figure ID | CSV path | Key columns | `note` / field semantics |
|-----------------|----------|-------------|--------------------------|
| Table 4-5-1 | `4.5/table_4_5_1_C08.csv` | `Campaign`, `Configuration`, `Subgraph_Scale__V_E_`, `Compression_Ratio`, `BFS_Frontier_Sequence_d0_to_5` | No `note` column. **C_08, ρ=3000**. Frontier = undirected BFS layer counts depths 0–5. TeX mirror: `4.5/table_4_5_1_C08.tex`. |
| Table 4-5-2, Fig 4-5-2 (paper canonical) | `4.5/results_452_pipeline_p95_ms.csv` | `Battle`, `T_compile_ms`, `T_retrieval_ms`, `T_LLM_prune_ms`, `T_total_s`, `note` | **Filename is legacy** (`p95_ms`); read **`note`**, not the filename. See [4.5/README.md](../4.5/README.md). |
| Table 4-5-2 (fresh measurement) | `4.5/results_452_pipeline_p95_ms_measured.csv` | same as above | Default output of `run_452_pipeline_bench.py` / `run_452_rho_compare_bench.py` (`PIPELINE_452_OUT`). Do **not** overwrite the canonical file unless intentionally publishing new numbers. |
| Table 4-5-2 (multi-ρ) | `4.5/results_452_pipeline_rho_comparison.csv` | `rho`, `Battle`, `T_compile_ms`, `T_retrieval_ms`, `T_LLM_prune_ms`, `T_total_s`, `note` | Long-form ρ sweep. Wide pivot: `results_452_pipeline_rho_comparison_wide.csv`. |

### `note` tokens for 452 CSVs

Semicolon-separated. Interpret in order:

| Token | Meaning |
|-------|---------|
| `measured` | Wall-clock instrumentation (not placeholder). |
| `single_shot` | **n=1** repetition — single cold-start point estimate; **not** a statistical P95. |
| `p95` | **n>1** — segment latencies are P95 over repetitions. |
| `illustrative` / `illustrative_reference_only` | Placeholder row from `run_exp1_complexity_validation.py`; not timed. |
| `n=<int>` | Repetition count (`PIPELINE_452_N`). |
| `rho=<int>` | Background noise density. |
| `cache=fresh_campaign` | Campaign-scoped cache policy label. |
| `clear_each_rep=True` | Disk semantic fingerprint cache truncated before each rep. |
| `dry_run=True` / `False` | Mock vs real API path. |
| `api_mock` / `api_http` | Client backend used for LLM segment. |

**Segment columns:** `T_retrieval_ms` = `build_provenance_graph(ρ)`; `T_compile_ms` = GT slice + captain backward edges; `T_LLM_prune_ms` = `engine_llm_trace(..., semantic_pruning=True)` including cache write.

## Related scripts

| Section | Generator |
|---------|-----------|
| 4.3 | `4.3/run_43_exp.py` |
| 4.4 | `4.4/run_44_exp.py`, `4.4/run_44_stress.py` |
| 4.5.1 | `4.5/run_451_bfs_frontier.py`, `4.5/run_exp1_complexity_validation.py` |
| 4.5.2 | `4.5/run_452_pipeline_bench.py`, `4.5/run_452_rho_compare_bench.py`, `4.5/run_exp1_complexity_validation.py` (fig only) |
