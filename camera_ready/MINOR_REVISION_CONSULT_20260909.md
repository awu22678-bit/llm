# EI Minor Revision Consultation Record

Date: 2026-09-09
Scope: low-effort camera-ready wording revision; no new experiments or numerical changes.

## Independent proposals

- Consultant A recommended a small visible wording pass in `llncs_submit/main.tex`, `camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md`, and `README.md`, while keeping all empirical artifacts frozen.
- Consultant B recommended no scientific-content changes because R1.3/R1.4 limitations are already explicit; only optional audit traceability was considered useful.

Both consultants independently agreed that no new R1.3/R1.4 experiment should be added before submission, no author identity should be invented, and Pilot gates must not be represented as paper-acceptance gates.

## Reconciliation and decision

The difference concerns only whether a visible textual revision is worthwhile. The unified decision is a minimal wording-only pass:

1. Rename the Text-to-SPL subsection so its repository-local diagnostic status is visible in the heading.
2. Add explicit `PARTIAL` closure sentences to the R1.3 and R1.4 reviewer responses.
3. Update `README.md` with the C024 scope and remaining release gates.
4. Do not change results, tables, claims, experiment artifacts, or frozen paths.

## Risks and rollback

The main risk is introducing inconsistent wording or changing page layout. Changes are limited to a heading and short response/README sentences. Rollback is deletion of those exact additions. No experiment or data rollback is required.

## Acceptance criteria

- Step 0 Pilot freeze gate exits 0 before and after the wording pass.
- `python -m pytest camera_ready/tests/ -q` exits 0.
- R1.3 remains `PARTIAL`; R1.4 remains `PARTIAL`.
- The paper contains no restored 500/500, F1=0.96, statistical-significance, enterprise-generalization, or denotation-accuracy claim.
- Frozen paths listed in `4.6 reality data/pilot/FREEZE_MAIN.txt` are untouched.

## Secondary packaging-risk consultation

Final validation found an obsolete unpacked manuscript at `llncs_submit/temp_unzip/main.tex` containing superseded claims such as F1=0.96. Two additional independent read-only consultants agreed that leaving it under the submission directory created an avoidable recursive-packaging risk. The directory had no repository references and was not protected by `FREEZE_MAIN.txt`.

The unified decision was to move the directory unchanged to `camera_ready/archive/temp_unzip_v36_prepolish/`. This is a reversible location-only change: the authoritative source remains `llncs_submit/main.tex`, and rollback consists of moving the archived directory back to `llncs_submit/temp_unzip/`.

## Gate conclusion

`PASS` to proceed with the bounded wording and packaging-safety revision. This is not a claim that R1.3/R1.4 empirical closure or the final submission package is complete.
