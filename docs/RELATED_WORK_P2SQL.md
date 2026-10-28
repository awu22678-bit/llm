# Related Work Note: ICSE'25 P2SQL vs Text-to-SQL Baselines

## ICSE 2025 — Prompt-to-SQL (P2SQL) Injections

Castro et al., *Prompt-to-SQL Injections in LLM-Integrated Web Applications: Risks and Defenses* (ICSE 2025).  
Focus: when LangChain/LlamaIndex-style middleware turns user chat into executable SQL, **unsanitized prompts become a SQL injection surface** (P2SQL), including indirect variants where malicious content lives in retrieved DB rows.

**Relevance to LLM-Trace:** our Text-to-SPL/SQL compiler sits in the same architectural slot (NL → executable query). P2SQL shows that **syntax-valid generation ≠ safe execution**; defenses (least-privilege DB roles, query rewriting, auxiliary LLM guard, in-prompt preloading) parallel our sandbox execution, schema binding, and RAG isolation — but target **web chatbots**, not SOC provenance graphs.

**Paper use (1–2 sentences):** cite P2SQL as the security mirror of Text-to-SQL; contrast with our **read-only audit queries + field-level schema locks + post-execution GT validation** (§4.2), and note residual **indirect prompt injection via log fields** (§3.1 / §5).

## Text-to-SQL Baselines (positioning, not reproduced)

| Line | Representative work | Role vs LLM-Trace |
|------|---------------------|-------------------|
| Spider / BIRD EM | Yu et al.; Li et al. (BIRD) | Single-DB academic NL→SQL; no multi-index Splunk, no compliance RAG, no security sandbox. |
| DIN-SQL / DAIL-SQL | Pourreza & Rafiei; Gao et al. | Decomposition + self-correction; comparable *mechanism* to our Markov reflexion, but no heterogeneous schema graph or SPL. |
| Code execution agents | SQL-PaLM, Tool-SQL variants | Tool-use loops; we restrict to **bounded audit templates** and physical executors (Splunk export + SQLite oracle). |

**Do not claim:** LLM-Trace SOTA on Spider EM. **Do claim:** cross-modal **ESR/EM under SOC constraints** (multi-backend, RAG compliance, adversarial hard+ stress in §4.2) — orthogonal to P2SQL’s injection taxonomy and to generic Text-to-SQL leaderboards.
