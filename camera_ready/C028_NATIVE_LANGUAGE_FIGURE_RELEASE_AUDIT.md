# C028 Native-Language, Figure, and Release Audit

Date: 2026-09-10 (UTC+8)
Scope: bounded camera-ready polish after acceptance; no new experiment and no change to frozen empirical artifacts.

## Negotiation record

Two independent read-only reviews were completed before modification: an editorial/figure review and a scientific-risk/release review. Both used the available inherited model; no unavailable model name was claimed and no agent modified files.

### Agreement

- Keep every reported number and reviewer-closure boundary unchanged.
- Rewrite only sentences that sound templated, repetitive, or less idiomatic to a US academic reader.
- Make Figure 1 expose the evaluated boundary rather than imply end-to-end validation.
- Expand the conclusion only to separate result, non-claims, methodological contribution, and future evidence.
- Preserve R1.3 and R1.4 as `PARTIAL`, and R2 as `PASS`.
- Do not touch any path listed in `4.6 reality data/pilot/FREEZE_MAIN.txt`.

### Resolved difference

One review favored minimal copy-editing; the other favored a more explicit limitation structure. The unified decision was a narrow structural polish: retain all claims and values, redraw only Figure 1, clarify two table labels/captions, and split Discussion/Conclusion into evidence-aligned paragraphs. No new scientific claim was admitted.

Negotiation gate: `PASS`.

## Implemented changes

- Polished the abstract, introduction, contribution statements, discussion, and conclusion for direct native academic English.
- Replaced repetitive hedging with explicit subjects and evidence boundaries; removed common AI-style stock phrases.
- Redrew Figure 1 as a grayscale-safe four-stage workflow. The dashed boundary encloses only graph input and path ranking; graph construction, start inference, enterprise generalization, and analyst benefit are explicitly outside the evaluated scope.
- Renamed Table 5 to `Imperfect-match campaigns and exact-path wins` and Table 8's delta column to `Delta vs. shuffle mean`.
- Clarified that `C_W=C_I`, so the candidate-scope factorial does not test an entity-filter-by-scorer interaction.
- Expanded the conclusion into four paragraphs: measured result, non-claims, methodological contribution, and next evidence priorities.
- Strengthened the reviewer response with an explicit residual boundary for each comment.

C027-to-C028 source diff: 27 insertions and 21 deletions in `main.tex`; the scientific values and immutable run identifiers are unchanged.

## Verification evidence

- Step 0 freeze/scope gate: `PASS`.
- Continuation queue: exhausted successfully, 1/1 task complete.
- Regression suite: `55 passed, 16 subtests passed`.
- Pinned compiler: Tectonic 0.17.0, exit 0.
- Final PDF: 18 pages; no empty pages; uniform 612 x 792 pt page size.
- LaTeX log: 0 `Overfull`, 0 undefined references, 0 undefined citations. Nineteen `Underfull` warnings occur in narrow appendix/reference material and do not cross page boundaries.
- Figure 1 content-specific visual review: `PASS`; no clipping, overlap, colored-only distinction, or false end-to-end boundary.
- Isolated ZIP extraction and compilation: 18 pages, 0 `Overfull`, 0 undefined references/citations.
- Package contents are exactly `main.tex`, `llncs.cls`, and `figures/image1.png`; all three match the authoritative files byte-for-byte.
- AI-style phrase scan found no occurrences of the checked stock phrases (`delve`, `leverage`, `seamlessly`, `groundbreaking`, `cutting-edge`, `notably`, `importantly`, and related forms).

A generic high-resolution vision review was rejected as invalid because it hallucinated a different paper title and venue. It is not used as acceptance evidence. The accepted visual evidence is the PDF structure/text mapping plus the attachment-specific Figure 1 review.

## Release hashes

- `llncs_submit/main.tex`: `b437744800ffa4450cb09b1f4ed36049c513e67eec7205cd6fb311f2f5629e08`
- `llncs_submit/figures/image1.png`: `327f8f37f9c53835db3f696dc556fd6a5dbd00a1f44d3e7d9bbd306e64f77b52`
- `ISPEC2026_LLM_Trace_Camera_Ready.pdf`: `7992d8c3a31df4605538ecb6011f56082b8f0b7e2cb4261f072194d87a72c747`
- `ISPEC2026_LLM_Trace_LaTeX_Submission.zip`: `6dfa993754f3483eaa74f80133568f4a1621932defa717e1046be5a77b9e7fc2`

The prior C027 PDF and ZIP remain archived under `camera_ready/archive/C027_pre_C028/` with their original hashes.

## Reviewer closure after C028

- R1.1: `PARTIAL` — no independent enterprise capture.
- R1.2: `PARTIAL` — collapse cases retained; deployment frequency unknown.
- R1.3: `PARTIAL` — time-window scope tested, entity-filter interaction untested because `C_W=C_I`.
- R1.4: `PARTIAL` — 100% claim removed; no public/schema-disjoint denotation benchmark.
- R1.5: `PARTIAL` — unsupported benefit claim removed; no analyst study.
- R2: `PASS` — cost direction corrected, affected results rerun, and tests bind formula to implementation.

Overall release status: `PASS` for a bounded camera-ready package. This status does not upgrade unresolved empirical reviewer comments to full closure.
