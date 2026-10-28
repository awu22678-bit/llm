# C022 — Evidence mapping and release-consistency audit

- Date: 2026-09-09
- Scope: camera-ready manuscript and reviewer response only
- Decision: narrow, evidence-preserving correction; no new experiment and no immutable run overwritten
- Negotiation basis: the two independent agent proposals were reconciled before editing. The common recommendation was to preserve the conservative scientific boundaries and repair only verifiable provenance inconsistencies.

## Change

`llncs_submit/main.tex` now distinguishes the immutable run for the primary comparison and within-campaign shuffle from the separate candidate-scope factorial. The evidence map now names the run associated with each table family rather than implying that every payload came from one run.

`camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md` now names both run IDs in its reproducibility paragraph.

## Evidence binding

- Primary comparison and within-campaign shuffle: `synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000`.
- Candidate-scope factorial: `r13-factorial-full-20260909T1300`.
- Candidate-scope manifest SHA-256: `162E7EB73D606CD3B15696BC910CC99F873706D2DA7B2A1336690501E249C11E`.
- Candidate-scope run status: complete; API calls: 0.
- Existing R21 sufficiency artifact remains binding for the R1.3/R1.4 boundary decision; it was not modified.

## Reviewer-closure self-assessment

- R1.1: PARTIAL — real enterprise validation remains absent; the claim is explicitly withdrawn.
- R1.2: PARTIAL — the collapse is retained as a dependent exploratory diagnostic, not a robustness estimate.
- R1.3: PARTIAL — fixed-graph conditional ranking and time-window scope are documented; entity-filter interaction remains untested because `causal_drop=0` and `C_W=C_I`.
- R1.4: PARTIAL — historical Text-to-SPL overclaim is corrected and strict/no-GT boundaries are archived; schema-disjoint and enterprise validation remain open.
- R1.5: PARTIAL — analyst-burden claims are withdrawn; no user study exists.
- R2: PASS — cost direction, implementation, rerun, and regression evidence are already archived by prior entries; this C022 change only repairs evidence mapping.

`PASS` here means the specific correction has passed the applicable source/test verification; it does not mean the unresolved reviewer concern has been empirically solved.

## Release boundary

The final PDF is not declared PASS unless the separate font/build gate passes. Existing XDV evidence does not substitute for a final PDF.
