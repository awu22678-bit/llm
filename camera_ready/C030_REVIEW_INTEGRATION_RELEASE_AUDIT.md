# C030 Reader-Facing Review Integration and Release Audit

Date: 2026-09-10 (UTC+8)

Scope: integrate all six reviewer concerns into a self-contained camera-ready manuscript. This revision changes wording, notation consistency, section labels, regression assertions, and release packaging only. It does not add an experiment, regenerate an LLM score, modify an immutable result, or change any reported table value.

## Editorial rule

The manuscript must read as an independent research paper. Reviewer numbers and revision-process phrases belong in `RESPONSE_TO_REVIEWERS_DRAFT.md`, not in the paper. The manuscript therefore states each methodological issue directly, describes the evidence already available, and identifies any residual validity gap without claiming empirical closure that the data do not support.

## Review-by-review integration

| Concern | Manuscript integration | Evidence status after C030 |
|---|---|---|
| R1.1 enterprise-log external validity | The abstract, contribution boundary, evaluation map, mini-range section, Discussion, and Conclusion state that the primary graph is synthetic; the five scenario rows reuse two capture windows; graph construction is annotation-assisted; and no enterprise-SOC generalization follows. | `PARTIAL`: the claim is corrected, but no independent enterprise capture was added. |
| R1.2 complete F1 collapse | The mini-range section retains P2 at unpruned F1=0 and P4 at rule-pruned F1=0, interprets them as brittleness diagnostics, and explicitly declines to infer a deployment failure frequency or confidence interval. | `PARTIAL`: the failure is exposed and bounded, but its real-world frequency remains unknown. |
| R1.3 upstream-filter confounding | The existing `C_E/C_W/C_I` result is presented as a candidate-scope sensitivity analysis. The predictor receives each selected scope directly and fails closed on missing scores. The paper states that `C_W=C_I`, so the result tests restoration of time-window-excluded edges but not an entity-filter-by-scorer interaction. | `PARTIAL`: the time-window scope is tested; the entity-filter interaction remains untested. |
| R1.4 unreproducible 100% Text-to-SPL ESR | The repair-assisted 500/500 aggregate is excluded from the primary metric. The manuscript reports first-attempt 455/500 (91.0%), hard-query 105/150 (70.0%), stress 64/75 (85.3%), and a no-GT/no-API validator replay. It labels the datasets self-generated and not public, schema-disjoint, or denotation-validating. | `PARTIAL`: the historical overclaim is removed, but no external schema-disjoint benchmark was added. |
| R1.5 unvalidated analyst-burden benefit | Figure 1, the operational evidence boundary, Discussion, and Conclusion distinguish output-cardinality compression from analyst benefit. The paper explicitly states that no controlled analyst study was conducted and that fewer output edges do not prove faster or better decisions. | `PARTIAL`: the claim is corrected, but analyst benefit remains unmeasured. |
| R2 path-cost direction | The method defines `w(e)=-log(clip(p(e)))`, explains that larger semantic scores produce lower costs, and states that `-log(1-p(e))` would reverse the intended ordering and is not used. Probability-cost tests bind the implementation to this ordering. | `PASS`: formula, implementation, results statement, and regression tests are aligned. |

## Reader-facing changes

- Removed `Reviewer 1.3 identifies ...` from the manuscript.
- Replaced stale `I_causal` references in that paragraph with the notation defined in the current method, `C_I`.
- Renamed the subsection to `Candidate-Scope Sensitivity Analysis` and replaced causal-sounding `bounds` wording with an observed benchmark-local difference-in-differences statement.
- Removed phrases such as `submitted version`, `earlier submitted expression`, and `camera-ready evidence` from the manuscript.
- Recast the formula correction as a direct mathematical contrast rather than a submission-history note.
- Recast excluded legacy tracks as non-comparable evidence rather than as a revision narrative.
- Added a manuscript regression test that forbids reviewer-number and submission-history language while requiring the reader-facing attribution boundary.

## Engineering verification

- No empirical runner or score-generation command was executed.
- Full regression suite: 56/56 tests passed.
- Pinned compiler: Tectonic 0.17.0, cached resources only.
- Final PDF: 18 pages, letter size, no empty pages.
- LaTeX log: zero `Overfull`, undefined-control-sequence, undefined-reference, undefined-citation, or emergency-stop hits. Existing non-fatal `Underfull` warnings remain in narrow bibliography lines.
- PDF font audit: 26 font resources, all embedded.
- Visual inspection: pages 1, 8, 12, and 15 checked after rendering; the abstract, candidate-scope section, mini-range/Discussion transition, and appendix remain readable with no clipping.
- ZIP contains exactly `main.tex`, `llncs.cls`, and `figures/image1.pdf`; extracted files match the authoritative source byte-for-byte.
- The isolated ZIP build produced 18 pages with zero `Overfull` or unresolved references/citations.
- Acceptance-loop Step 0 passed on attempt 1; state file: `.claude/skills/acceptance-loop/state/c030_reader_facing_review_integration.json`.

## Release hashes

- `llncs_submit/main.tex`: `D39D11AB9C87E857585735598FC77DFDFFF03129443709CAF041E8F9021A0B9A`
- `camera_ready/tests/test_manuscript_claims.py`: `18F46CC938FFDA2339E846EDD2218AFC9E2A28D87F6C07B42D0F787E806BC938`
- `llncs_submit/figures/image1.pdf`: `8A73DAA3DAF34D9B7F203B32C7D4CC94F1F299BD5A12CAC547E68118E8A1A2FB`
- `ISPEC2026_LLM_Trace_Camera_Ready.pdf`: `269540261E29FD4AE74FEB5FBCD9F583128D2FBE11A87B0A119A1495A07C9F5B`
- `ISPEC2026_LLM_Trace_LaTeX_Submission.zip`: `1B392A8DF05B5BAC4670F62C48A420A2F6C86A209154C235E63E0305AC37EC9D`

## Recovery

The complete pre-C030 C029 source, PDF, ZIP, and ledger were preserved before editing under `camera_ready/archive/C029_pre_C030_reader_facing_review_integration/`.

## Scientific conclusion

C030 improves manuscript self-containment and aligns each reviewer concern with the evidence already present. It does not upgrade the empirical closure status: R1.1--R1.5 remain `PARTIAL`, while R2 remains `PASS`.
