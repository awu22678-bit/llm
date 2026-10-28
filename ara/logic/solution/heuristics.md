# Heuristics

## H01: Reconcile delayed audits against the current source
- **Rationale**: Audit findings can be correct for an earlier version yet stale for the present manuscript. Compare each finding to current text first; classify it as already fixed, still wrong, or defensibly different before editing.
- **Provenance**: ai-executed
- **Sensitivity**: high
- **Code ref**: [`llncs_submit/main.tex`, `camera_ready/tests/test_manuscript_claims.py`]

## H02: Lock corrected metadata with positive and negative assertions
- **Rationale**: Require authoritative replacement strings and explicitly forbid superseded strings so later editing cannot silently restore known errors.
- **Provenance**: ai-executed
- **Sensitivity**: medium
- **Code ref**: [`camera_ready/tests/test_manuscript_claims.py`]

## H03: Validate the submitted archive, not only the working tree
- **Rationale**: A correct local PDF does not prove that the uploaded ZIP is complete. Extract the exact ZIP into an isolated directory and compile it independently.
- **Provenance**: ai-executed
- **Sensitivity**: high
- **Code ref**: [`ISPEC2026_LLM_Trace_LaTeX_Submission.zip`, `camera_ready/HANDOFF_CAMERA_READY.md`]
