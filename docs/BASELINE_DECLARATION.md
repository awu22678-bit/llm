# Baseline Declaration

## Simplified In-Repo Reimplementations

The baselines compared in §4.3–§4.4 are **simplified, self-contained reimplementations** in this repository. They capture the *core graph-construction paradigm* of each reference system for controlled ablation on the synthetic provenance benchmark. They are **not** drop-in replacements for the official implementations and omit training pipelines, tag propagation, behavior clustering, and production SOC integrations present in the original works.

| Baseline | In-repo module | Simplification |
|---|---|---|
| **SIEM** | `engine_siem()` in `4.4/engine_llm_trace_44.py` | Two static regex rules (DB-dir tar + public-IP scp) + 300 s temporal co-occurrence linking |
| **WATSON** | `engine_watson()` in `4.4/engine_llm_trace_44.py` | 600 s sliding-window + entity-intersection edge linking (no KG semantics, no behavior clustering) |
| **Captain** | `engine_captain()` / `captain_backward_edges()` in `4.4/engine_llm_trace_44.py` | Alert-rooted reverse BFS over the full predecessor closure (no adaptive tag propagation or gradient-tuned rules) |

Implementation entry point: `4.4/engine_llm_trace_44.py` (also referenced from `4.3/run_43_exp.py`).

## Official References

### WATSON

- **Paper:** Zeng J, Chua Z-L, Chen Y, et al. *WATSON: Abstracting Behaviors from Audit Logs via Aggregation of Contextual Semantics.* NDSS 2021.
- **DOI:** https://doi.org/10.14722/ndss.2021.24549
- **PDF:** https://www.ndss-symposium.org/wp-content/uploads/ndss2021_7A-3_24549_paper.pdf
- **Related materials:** https://github.com/jun-zeng/Audit-log-analysis (audit-rule examples; not the full WATSON prototype)

### Captain (CAPTAIN)

- **Paper:** Shen M, Li W, Li Z, Sekar R, Liu Y, Chen Y. *Incorporating Gradients to Rules: Towards Lightweight, Adaptive Provenance-based Intrusion Detection.* NDSS 2025.
- **NDSS page:** https://www.ndss-symposium.org/ndss-paper/incorporating-gradients-to-rules-towards-lightweight-adaptive-provenance-based-intrusion-detection/
- **PDF:** https://www.ndss-symposium.org/wp-content/uploads/2025-822-paper.pdf
- **arXiv:** https://arxiv.org/abs/2404.14720
- **Official repo:** https://github.com/LexusWang/CAPTAIN

### SIEM

No single canonical open-source reference; the in-repo SIEM baseline is a **minimal two-rule lower bound** (signature FSA + time-window chaining), not a representative commercial SIEM engine.

## RAG Ablation Narrative (§4.4.1)

Source: `4.4/results_441_rag_prf_summary.csv`, `4.4/results_441_stress_rag_prf_summary.csv` (ρ=3000).

### Main set (C_00–C_19, 100 GT edges)

| Mode | F1 |
|---|---|
| LLM-Trace (w/ RAG) | **0.94** |
| w/o RAG | **0.92** |

On the full 20-campaign main benchmark, RAG does not move aggregate F1 materially: **0.94** (w/ RAG) vs **0.92** (w/o RAG).

### Stress subset (C_21–C_25, 25 GT edges)

| Mode | F1 |
|---|---|
| LLM-Trace (w/ RAG) | **1.00** |
| w/o RAG | **0.60** |

Under the stress campaigns (`4.4/stress_subset_data.py`, IDs 21–25) with harder semantic camouflage at hub nodes, disabling RAG drops F1 from **1.00 → 0.60** (w/o RAG: TP=15, FP=10, FN=10 across 5 campaigns; per-campaign F1=0.6 on all C_21–C_25).

**Takeaway:** RAG is flat on the main set (0.94/0.92) but decisive on stress (0.6→1.0), indicating retrieval helps specifically when hub-level semantic clones exceed the model's zero-shot discrimination margin.
