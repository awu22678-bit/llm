# Paper Compression Guide — Sections to Cut

Target: journal page limit without losing RQ1–RQ3 claims. Cut prose first; keep tables/figures that carry numbers.

## 1. Introduction & Abstract
- **Cut**: second-pass ZTA/SOC background (§1 ¶1–2 duplicate §2).
- **Cut**: four-contribution bullet re-listing after abstract.
- **Keep**: semantic gap + dependency explosion + Text-to-SPL one-liner + headline F1/MTTR.

## 2. Related Work (§2)
- **Cut**: SIEM→UEBA chronological survey (merge to 1 paragraph).
- **Cut**: Captain/ORTHRUS forward-detection detail (1 sentence + citation).
- **Move to appendix**: Text-to-SQL survey beyond P2SQL pointer (see `RELATED_WORK_P2SQL.md`).
- **Keep**: provenance dependency explosion + “post-detection trace gap.”

## 3. Threat Model & Design (§3)
- **Cut**: §3.1 residual-risk essay (3 bullets → 1 compact paragraph).
- **Cut**: §3.3 CoT/Self-Reflexion walkthrough (figure + 5 lines).
- **Cut**: §3.4 full complexity trade-off derivation (keep final O(c·d) claim + cost sentence).
- **Keep**: RAG poisoning + indirect prompt injection (one paragraph each).

## 4. Evaluation Setup (§4.1)
- **Cut**: DARPA TC limitation paragraph (replace with 2 sentences + cite pilot doc).
- **Cut**: §4.1.2 telemetry pipeline / out-of-band collection engineering detail.
- **Cut**: §4.1.3 LotL injection narrative (keep ρ, 20×5 GT, choke-point sketch only).
- **Keep**: baselines (WATSON, Captain, SIEM), metrics list (ESR/EM, P/R/F1, MTTR, token/latency).

## 4.2 Metrics & Compiler Exp
- **Cut**: metric definitions already in §4.1 (dedupe).
- **Cut**: stress-set (75 hard+) subsection if main table fits; cite CSV only.
- **Cut**: Markov iteration formula unless reviewer asked.
- **Keep**: 3-way ablation table (Vanilla / +Schema / Full) + one interpretation paragraph.

## 4.3 End-to-End Trace
- **Cut**: per-system algorithm prose (SIEM/WATSON/Captain) — table + 1 paragraph.
- **Cut**: full ρ sweep narrative; report ρ=3000 headline + one high-ρ row.
- **Keep**: F1 vs noise figure/table, LLM-Trace vs baselines.

## 4.4 Ablations (RAG / Pruning)
- **Cut**: stress compliance subset (C21–C25) unless space for one figure.
- **Cut**: duplicate pruning showcase on both C05 and C08 (pick C08 only).
- **Keep**: RAG ablation PRF summary + pruning ablation one table.

## 4.5 Complexity & Latency
- **Cut**: §4.5.1 BFS frontier layer-by-layer discussion (keep one table).
- **Cut**: multi-ρ pipeline comparison wide CSV discussion (single ρ=3000 stack bar).
- **Cut**: ρ=100k standalone appendix experiment (code stays; paper cites pilot scale only).
- **Keep**: topology compression ratio + pipeline segment timing (T_retrieval / T_compile / T_LLM_prune).

## 5. Discussion & Limitations
- **Cut**: expand each limitation to full subsection (4 × half-page → 4 × 1 paragraph).
- **Merge**: §5.2 prompt injection + §5.3 context window → “LLM robustness limits.”
- **Keep**: economic/latency cost (SOC post-incident positioning).

## 6. Conclusion
- **Cut**: restate contributions list; 1 short paragraph only.

## Appendix / References
- **Cut**: duplicate graph snapshots, redundant Captain/WATSON citations.
- **Move out**: full benchmark template taxonomy, Splunk field dictionary.
