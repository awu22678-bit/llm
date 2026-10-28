# 5.6-sol handoff: high-judgment review tasks completed

Status (2026-09-09): the requested high-judgment pass is complete. The binding
decision is `camera_ready/R13_R14_SOL_DECISION_ZH.md`; the corrected zero-API
artifact is `r21-sol-sufficiency-20260909T1720` with manifest SHA-256
`463794CBBD0C9EC43C8F2CC5A3753CB1D47DE4FFA90298F46CD5F83A7D0C378A`.
The original task text below is retained as provenance, not as pending work.

Do not use `r20-sol-sufficiency-20260909T1700` for claims. It is retained
unchanged and marked superseded because its first fixture report used a
per-edge time test instead of the canonical alert-relative allowed-node scope.

This handoff is intentionally separate from the completed mechanical work. Do not overwrite the immutable artifacts. Read the listed manifests and source hashes before proposing changes.

## Handoff A — Reviewer 1.3 scientific sufficiency

Context: `camera_ready/artifacts/runs/r13-factorial-full-20260909T1300/` is the completed offline candidate-scope factorial. It evaluates a fixed, preconstructed synthetic graph with oracle chain starts. Scopes are `C_E` (full reverse closure, 3,268 summed edges, 2,905 unique fingerprints), `C_W` (time-window-only, 2,818 edges, 2,506 fingerprints), and `C_I` (deployed time-window plus entity filter, 2,818 edges, 2,506 fingerprints). Candidate truth recall is 1.0 in all scopes; `causal_drop=0`, so `C_W=C_I`. Uniform/Topology/EventRule F1 is .88 and frozen LLM F1 is .92 in all scopes. Shuffle means/p-values: `C_E=.88896/.0759`, `C_W=.88818/.0539`, `C_I=.88818/.0539`. Difference-in-differences is 0.

Task: assess whether this is a valid and sufficient response to the upstream-filter confound. Inspect `camera_ready/run_factorial_attribution.py`, `camera_ready/canonical_prediction.py`, `4.4/engine_llm_trace_44.py`, and the manifest. Check whether a new synthetic campaign or an entity-removal stress fixture is needed; if so, design a minimal protocol that does not use ground-truth labels at prediction time. Audit the timestamp omission in `semantic_fingerprint_key` (the prompt contains times, the historical fingerprint does not). Return a go/no-go recommendation, exact additional experiments, and precise manuscript wording. Do not call the result end-to-end or enterprise-valid without independent graph construction and non-oracle starts.

Mechanical audit result: the prompt exposes `time_u` and `time_v`, but changing either endpoint timestamp leaves the current fingerprint unchanged. The deployed generator also has `causal_drop_total=0`, so the present run contains no entity-filter removal. The prediction signature has no supervision parameter and supports explicit `preselected_edges`. Immutable diagnostic: `camera_ready/artifacts/runs/r16-boundary-audit-20260909T1600/`, manifest SHA-256 `1B562885692E468D4A27CF593D47A42F26E5BC7906E39E61F325FDBC8F2104FF`.

## Handoff B — Reviewer 1.4 reproducibility/public benchmark decision

Context: `camera_ready/artifacts/runs/r14-strict-audit-20260909T1330/` is a zero-API audit of archived `4.2/experiment_results_v2.csv` and `experiment_results_stress.csv`. Main schema-only first-attempt rates are 88.0/93.5/50.0/78.8% (easy/medium/hard/all); Full prototype rates are 100/100/70/91%. Stress Full is 64/75 at t=0 and 74/75 after repair. Baseline 2 is not a pure RAG intervention: it combines schema, retrieved rule, hard global constraints, and a keyword-triggered JOIN template. The strict audit originally grouped 63 main Full t=0 rows as overall-valid but SQLite-oracle-false; R21 decomposes them into 45 seeded-empty outcomes and 18 missing-table harness failures, neither of which is automatically a semantic error. Many complex SQL rows are oracle-skipped. The stress set shares the same `sql`/`splunk` schema signatures and is not an external/schema-disjoint benchmark. The current code-shape normalization reports 233 main and 58 stress lexical templates with 3 shared normalized skeletons; do not call it template-disjoint without reviewing the normalization.

Completed evaluator-boundary check: `camera_ready/artifacts/runs/r14-strict-audit-gtfree-20260909T1430/` replays archived $t=0$ code with `ground_truth_logic=''`, no model client, and no API calls. Rule-only rates are 350/496 (70.6%) schema-only, 353/455 (77.6%) Full, and 46/64 (71.9%) stress. This is not independent generation or a public benchmark; it only prevents the historical 100% from being described as a ground-truth-free RAG result.

Task: decide whether this evaluator-boundary replay is sufficient for the camera-ready or whether to construct a genuinely GT-free generation run or a public schema-disjoint benchmark. If adding data, freeze the test split before prompt development, ensure generation and repair never receive `ground_truth_logic`, and report syntax, repository predicates, execution/oracle, and denotation separately. Review whether the SQLite oracle is valid for JOIN/complex rows and whether its skips/false outcomes should be a separate table. Return a minimal reproducible plan and exact replacement text for Table 1, Appendix B, and Reviewer-1.4 response.

Mechanical audit result: `4.2/run_hetero_exp.py` contains 19 `ground_truth_logic` occurrences, including the baseline-2 JOIN repair branch and semantic/oracle evaluation. The no-GT replay does not regenerate these historical rows; it reports zero API calls and uses only the rule validator. The same boundary audit records the strict first-attempt denominators and GT-free replay counts. Treat this as a provenance warning, not as an independent benchmark.

## Handoff C — camera-ready build and claim audit

The revised source is `llncs_submit/main.tex`. The local Tectonic run reached 17-page XDV but could not emit PDF because the sandbox could not download `cmmi5.pfb`; no source error was observed, but a network-enabled or fully cached TeX environment is required before claiming a final PDF. Check page limit, duplicate labels, table float placement, overfull boxes, references, and all reported numbers against the R13/R14 manifests. Do not replace the existing C009 PDF until a new PDF is compiled and visually inspected.

## Acceptance criteria

1. Every new number has an immutable artifact path and SHA-256.
2. Prediction code has no ground-truth argument and fails closed on missing scores.
3. Any stronger claim is backed by an actually rerun, independent protocol; otherwise preserve the limitation.
4. Update `REVISION_LEDGER.md` with a new immutable change entry and retain prechange snapshots.
