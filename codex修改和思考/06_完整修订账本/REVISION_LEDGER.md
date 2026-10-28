# ISPEC 2026 camera-ready revision ledger

- Revision ID: `20260908T083917_P0`
- Workspace: `F:\llm_trace_exp`
- Baseline snapshot: `prechange/`
- Baseline manifest: `prechange_manifest_sha256.csv`
- Baseline manifest SHA-256: `223490BA44F509C3B1273C62E3F764986DA705BE66E11CAAEEF1A7EDF48BF13B`
- Baseline files: 242
- Baseline bytes: 53,887,224

## Preservation policy

1. Files under `prechange/` are immutable evidence and must not be edited.
2. Existing experiment CSV files and LLM caches are never overwritten by camera-ready runs.
3. Each implementation step receives its own change entry, patch, test log, result directory, and SHA-256 manifest.
4. A paper claim may be revised only after the corresponding engineering gate passes.
5. Failed or inconclusive tests remain archived and are not converted into positive claims.

## Priority gates

| Gate | Scope | Status |
|---|---|---|
| P0-A | Probability-to-cost formula and numerical bounds | Passed |
| P0-B | Prediction/evaluation separation and removal of ground-truth leakage | Passed |
| P0-C | Deterministic candidate ordering and path tie-breaking | Passed |
| P0-D | Canonical runner, immutable outputs, and run manifest | Passed |
| P1 | Offline baselines, counterfactuals, repeated shuffles, per-campaign results | Passed |
| P2 | Pilot, Text-to-SPL, DARPA, baseline naming, and claim corrections | Passed |
| P3 | Camera-ready manuscript and reviewer response | Passed (content); administrative metadata pending |

## Change entries

### C000 — baseline evidence freeze

- Action: copied the current `4.3/`, `4.4/`, and `scripts/` trees; selected manuscript sources; the submitted PDF; and the existing DARPA-result CSV.
- Verification: generated SHA-256 for every copied file and a hash for the manifest itself.
- Scientific interpretation: none. This entry preserves the pre-revision state only.

### C001 — probability-to-cost correction

- Modified: `4.4/engine_llm_trace_44.py`
- Added: `camera_ready/tests/test_probability_cost.py`
- Formula: finite scores are clipped to `[1e-5, 1-1e-5]`, then mapped with `w(e)=-log(p(e))`.
- Rejected inputs: NaN and positive/negative infinity.
- Test result: 6/6 tests passed under Python 3.14.3 and NetworkX 3.6.1.
- Tested properties: monotonic direction, strict monotonic grid, finite boundaries, invalid-input rejection, Dijkstra path choice, and additive/product equivalence.
- Evidence directory: `changes/C001_probability_cost/`
- Evidence manifest SHA-256: `354BAB659084C4AD0613D635ECB54C3595C63F95636F50F0CA598A1D821CE20F`
- Scientific interpretation: implementation direction is now consistent with the intended maximum-product path objective. No paper result has been rerun or claimed at this stage.

### C001b — probability-domain guard

- Change: finite values outside `[0,1]` now raise `ValueError` rather than being silently clipped.
- Test result: 7/7 probability tests passed.
- Evidence directory: `changes/C001b_probability_domain/`
- Evidence manifest SHA-256: `E5555999D1FD9BFEA260491EE1274F886454188A6045F27C8D467FA2BEABED56`
- Archival note: this two-line engine guard was applied during the same working interval as C002; the complete engine after-state is preserved under C002.

### C002 — label-free prediction boundary

- Modified: `4.4/engine_llm_trace_44.py`
- Added: `camera_ready/canonical_prediction.py`, package marker, and label-boundary tests.
- Change: replaced the full-ground-truth time envelope with a fixed alert-relative lookback.
- Change: canonical prediction accepts an explicit alert, start, candidates, and score table; it accepts no ground-truth object.
- Change: prediction fails closed if graph/node/edge metadata contains supervision fields.
- Change: offline mode fails on a missing frozen score instead of calling the API or substituting a default.
- Test result at initial archive point: 12/12 tests passed with zero API calls.
- Legacy integrity result: only the allow-listed `4.4/engine_llm_trace_44.py` differed from the prechange snapshot.
- Evidence directory: `changes/C002_label_free_prediction/`
- Evidence manifest SHA-256: `19B85AC54CF1AD43620852EAF49DF9D50EEB9598CA050B517F82FB36BFA8BA91`
- Scientific interpretation: prediction can now be tested conditionally on an explicit start without using attack-chain labels internally. This does not make an oracle-provided start deployable.

### C003 — deterministic path selection

- Modified: `camera_ready/canonical_prediction.py`
- Added: `camera_ready/tests/test_determinism.py`
- Change: candidate edges and semantic fingerprints receive stable ordering.
- Change: equal-cost paths are resolved by observable event fields; node ID is only a last resort for observationally identical events.
- Test result: 15/15 tests passed, including 50 insertion orders, five `PYTHONHASHSEED` values, node relabelling, and equal-weight ties.
- Evidence directory: `changes/C003_determinism/`
- Evidence manifest SHA-256: `219B8EACC6376D66E5CFB6136528F9B00353C61D6E8FC056424E414D9D61FD0A`
- Scientific interpretation: the toy-path output is stable under tested construction-order perturbations. Full synthetic results have not yet been rerun.

### C004 — immutable canonical runner and safe dataset I/O

- Modified: `4.4/generate_dataset.py`
- Added: `camera_ready/artifacts.py`, `camera_ready/evaluation.py`, `camera_ready/run_canonical.py`, and artifact/I/O tests.
- Change: the generator supports `write_raw_logs=False`; canonical validation no longer overwrites legacy raw JSONL files.
- Change: runs publish atomically from `.partial`, reject duplicate run IDs, retain failed runs as `.failed`, hash every payload, and scan for secret values.
- Test result: 20/20 runner tests passed before the I/O extension.
- I/O test history: first collection failed because the test lacked the `4.4` import path; the failure log is retained. After the import-only fix, 3/3 I/O tests passed.
- Published self-check: `camera_ready/artifacts/runs/p0-selfcheck-20260908T0900`, status `complete`, API calls `0`, VCS truthfully recorded as `none`.
- Duplicate-run result: rejected with exit code `1`; the original published run remained unchanged.
- Secret scan: zero hits. Dependency check: no broken requirements. Legacy artifact check: passed.
- Published run tree-manifest SHA-256: `86B7FCE53E986A76F366984371B7AFD1D3B8E0E1209A3239643CF769AE533D3E`
- Evidence directory: `changes/C004_immutable_runner/`
- Evidence manifest SHA-256: `EE1838773DE77545E941693808EB07726E93BB2174BC186EAA119048C033D8A4`
- Scientific interpretation: the artifact mechanism is engineering-validated. It does not validate any paper accuracy claim by itself.

### C005 — canonical offline synthetic experiment

- Added: `camera_ready/experiments.py`, `camera_ready/build_frozen_score_table.py`, baseline and score-table tests, and the synthetic-offline runner mode.
- Baselines: Uniform, static Topology-HubPenalty, and EventTypeIP-Rule. All construct the full filtered graph before computing indegree and use deterministic path tie-breaking.
- Score coverage audit: the legacy `4.3/llm_trace_cache.json` covered 2506/2506 required RAG fingerprints; the two main `4.4` caches covered 0/2506 because they use different semantic-context hashes.
- Mixed-score diagnostic: using the legacy values unchanged produced LLM F1 `0.94` versus baseline F1 `0.88`, but the input mixes coarse `0.12/0.88` judgments with path-refined `0/1` scores and is not the primary result.
- Canonical score derivation: thresholded the fully covered legacy judgments at `0.5` and mapped them uniformly to `0.12/0.88`; distribution is 2420 negative and 86 positive fingerprints. This is explicitly a binary judgment table, not calibrated probability evidence.
- Canonical oracle-start result at rho=3000: Uniform `0.88`, Topology-HubPenalty `0.88`, EventTypeIP-Rule `0.88`, and LLM-FrozenScores `0.92` micro F1.
- Per-campaign comparison against EventTypeIP-Rule: 2 wins, 18 ties, 0 losses. Exact-path recovery: 16/20 versus 14/20.
- Counterfactual: 1000 within-campaign shuffles; mean F1 `0.88818`, 95% empirical interval `[0.88, 0.92]`; 53/1000 reached or exceeded `0.92`; plus-one one-sided empirical p=`0.053946`.
- Interpretation gate: report only an observed `+0.04` conditional improvement on this synthetic, preconstructed-graph, oracle-start workload. Do not claim statistical significance, enterprise generalization, or calibrated maximum likelihood.
- Determinism: the first 100 shuffle outputs under `PYTHONHASHSEED=42` and `7` were byte-equivalent after canonical serialization; SHA-256 `212CFD4E0D8DC4F602FACBC5C665F5E47EBA156BD12AE3A1178AA1F93D03835B`.
- Tests: 27/27 passed. All canonical result manifests verified; API calls `0`; score-table input hash unchanged; secret canary hits `0`.
- Evidence directory: `changes/C005_offline_experiment/`
- Evidence manifest SHA-256: `28CDBD4CD8E294AE1FBBFAA6B9B63B6136AD1E5837A7F7D3A1643B2F5A059CA4`
- Published artifact index: `changes/C005_offline_experiment/published_artifact_index.csv`.

### C006 — manuscript core correction

- Modified: `llncs_submit/main.tex`.
- Scope: corrected the probability-to-cost definition, removed the ground-truth-dependent prediction description, aligned the primary tables with the immutable C005 run, and narrowed the abstract/introduction claims to a conditional preconstructed-graph, oracle-start result.
- Primary claim after correction: LLM-FrozenScores F1 `0.92` versus `0.88` for all three deterministic controls; 2 campaign wins and 18 ties.
- Counterfactual after correction: 1,000 within-campaign shuffles, 53/1,000 at or above the observed `0.92`, plus-one one-sided empirical p=`0.053946`; this is not reported as statistically significant.
- Compile history: an initial wrapper attempt failed because the evidence directory did not yet exist; the first actual Tectonic compile then failed on a missing math delimiter in the gain-boundary note. Both failures were retained. After fixing only the LaTeX delimiter, retry 2 compiled successfully with no fatal or unresolved-reference errors.
- Compiled PDF: `camera_ready/builds/C006_core/main.pdf`, SHA-256 `C2ADC86B3575C7DC9B1336A117285E00E48730D4D4A4FF0C680E382124DB868A`.
- Archival history: the first diff-export attempt failed because PowerShell supplied an empty `git diff --output` argument. The explicit-path retry succeeded; `git diff --no-index` exit code `1` denotes an expected non-empty diff.
- Evidence directory: `changes/C006_paper_core/`.
- Evidence manifest SHA-256: `CD8A4D5C2D45C4384EC12EE5FF3A52CB3C23357B65CF6508A07444BD747379F2`.
- Scientific interpretation: the core manuscript now agrees with the validated C005 experiment. Legacy auxiliary sections still required a separate evidence cleanup and were not treated as corrected by this entry.

### C007 — evidence cleanup and manuscript self-validation

- Modified: llncs_submit/main.tex.
- Added: camera_ready/tests/test_manuscript_claims.py.
- Removed from the paper's evidence chain: the non-factorial RAG stress table, historical cost/latency table, legacy automatic chain-start tables, vocabulary/ID stress tables tied to incompatible caches, the falsely labelled DARPA comparison, and API-versus-local tables produced by an earlier engine.
- Text-to-SPL correction: disclosed 500 rows but only 391 unique intents/318 unique logic strings, 45 ground-truth-triggered JOIN repairs, the actual keyword Top-1 plus character-bigram fallback, and 74/75 stress-set performance. The 500/500 result is retained only as repository regression coverage, not enterprise-schema validation.
- Mini-range correction: renamed as an exploratory diagnostic; disclosed that P1--P3 reuse one capture and P4--P5 reuse a second, and that graph construction uses checklist/waypoint/timestamp annotations. The F1=0 collapses are retained and no prevalence or generalization claim is made.
- Reviewer-1 isolation correction: the shuffle test is explicitly conditional on the fixed filtered candidate graph and is not described as end-to-end LLM attribution.
- Analyst-burden correction: no time-saving or cognitive-load claim remains; only the measured output-cardinality difference is reported.
- Security boundary: added prompt-injection, structured serialization, instruction/data separation, least-privilege, and auditable fallback requirements as unvalidated deployment work.
- Reproducibility appendix: points to the immutable C005 run/score table and the validated module entry point; per-campaign values are bound to the canonical CSV.
- Compile result: 16-page PDF, no overfull boxes, fatal LaTeX errors, undefined control sequences, or unresolved-reference hits. Remaining underfull warnings arise primarily in bibliography wrapping.
- PDF SHA-256: 666D75B22F21000439E2CB6D65B2A252D482387D82E7541F409899FD2B0A7132.
- Source SHA-256: 65C0AEAE965DFBC15049E2AFD008025ACDE58E0AC8B4FE0A924B30C767BD3406.
- Tests: 31/31 passed, including four manuscript-to-artifact claim regressions.
- Artifact verification: canonical run and frozen score-table manifests verified.
- Legacy integrity: exactly the two approved 4.4 code files and the manuscript differ from baseline. Two test-refreshed legacy bytecode files were restored byte-for-byte before the final audit.
- Retained failures: direct script invocation failed with ModuleNotFoundError (module invocation is the validated entry point); pdftotext was unavailable; bundled Python lacked fitz, so the successful fallbacks were pypdf for extraction and pdfplumber for rendering.
- Evidence directory: changes/C007_evidence_cleanup/.
- Evidence manifest SHA-256: DAED9AB07DD1484F5027C686D1226AFF84621BCDCC815C7C63438CBCC6F8D88B.
- Scientific interpretation: the remaining main result is an observed +0.04 conditional improvement with empirical p=0.054; it is not statistically significant at 0.05 and does not establish enterprise validity, end-to-end graph construction, or reduced analyst burden.

### C008 — label-isolated Text-to-SPL recomputation

- Added: camera_ready/recompute_text_to_spl_diagnostic.py and camera_ready/tests/test_text_to_spl_diagnostic.py.
- Published immutable run: camera_ready/artifacts/runs/text-to-spl-label-isolation-20260908T2250.
- Input: archived baseline-2 rows in 4.2/experiment_results_v2.csv and 4.2/experiment_results_stress.csv.
- Counting rule: only rows that terminate successfully at markov_iters=0 count as first-attempt successes. Later successes are separated because the implementation's retry trigger inspects ground_truth_logic.
- Main result: 455/500 first-attempt successes (91.0%); hard stratum 105/150 (70.0%). Forty-five repair-assisted successes are excluded from the revised table.
- Stress result: 64/75 first-attempt successes (85.3%); 10 additional repair-assisted successes; one of 11 repair attempts remains unsuccessful.
- API calls: 0.
- Duplicate protection: the repeated run ID was rejected with exit code 1 and the manifest remained byte-identical.
- Artifact manifest SHA-256: 9BB765BAEF54A66D48D29F4FF6525C3E8ADC8744750F16C04382C85EDF906740.
- Manuscript change: Table 1 and Appendix B now report the first-attempt 91.0%/85.3% diagnostics and explicitly exclude the former 500/500 headline.
- Tests: 34/34 passed.
- Compile: 16 pages; no overfull, fatal, undefined-control, or unresolved-reference hits.
- PDF SHA-256: 7D90384C4C7D1DD2637DB423817F12DC94F86EB214C51A07BD944C07E2CDFB99.
- Source SHA-256: 3F799648AF5FAA0AA98719B3688FB42017D7BCB23208B369D37B41CB2C6DB18F.
- Evidence directory: changes/C008_text_to_spl_recalc/.
- Evidence manifest SHA-256: 7FB3D615C4DB753F02843E9DC1F4A6BCF765E588822E1448CB2FFFC1800B9F0D.
- Scientific interpretation: these rates are repository-specific validator diagnostics, not semantic-equivalence estimates or enterprise-schema generalization.

### C009 — final content candidate and reviewer-response package

- Added: camera_ready/REVISION_ANALYSIS_ZH.md and camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md.
- Final content source: llncs_submit/main.tex, SHA-256 E0741F4F35648C0B52F24F3060568F73786C4AC9E51EFD278C4A4AB7E6EAD85B.
- Final content PDF: llncs_submit/LLM_Trace_ISPEC2026_camera_ready_draft.pdf, SHA-256 B78BEC5893108BA340659351CF81CE9ABA1D8124C31768C3C19375794643E34D.
- Tests: the first invocation used the wrong working directory and failed before collection; its log is retained. The repository-root retry passed 35/35 tests.
- Citation audit: cited numeric references and bibliography entries both cover exactly 1--33.
- Compile: 16 pages; no overfull, fatal, undefined-control, or unresolved-reference/citation hits.
- PDF audit: key corrected sections/values are extractable; zero hits for 0.96, unresolved ??, DARPA schema, or reviewer-directed prose.
- Visual audit: all 16 pages rendered and inspected through four contact sheets; no clipping, unexpected blank page, or boundary overflow observed.
- Artifact audit: canonical path run, Text-to-SPL diagnostic run, and frozen score table all verified.
- Legacy integrity: only the two approved 4.4 sources and the manuscript differ from baseline.
- Evidence directory: changes/C009_final_candidate/.
- Evidence manifest SHA-256: CCF5E1B6727302886A959135DE04235A4B90AACCFADEA51B6B1AF2485331B1BF.
- Administrative boundary: author identity, affiliation, emails/ORCID, copyright, final page limit, and upload instructions were not provided and were not invented. The PDF remains explicitly labelled as a draft until those fields are completed.

### C010 — reviewer-comment closure audit and test-count synchronization

- Added: `camera_ready/REVIEW_CLOSURE_AUDIT_ZH.md`.
- Corrected: stale `34/34` text in `camera_ready/REVISION_ANALYSIS_ZH.md` and `camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md`; C009 and the fresh repository-root run both pass `35/35` tests.
- Reviewer coverage result: all 6 comments have explicit manuscript and response coverage. Only the path-cost defect is fully solved by code, rerun, and tests; the five Reviewer-1 concerns are responsibly bounded or partially tested, with enterprise validation, broader real captures, full-factorial isolation, cross-schema benchmarking, and a user study still outstanding.
- Artifact verification: canonical path run, Text-to-SPL diagnostic run, and frozen score table verified.
- C009 verification: 37/37 declared payload hashes matched; the current manuscript source and PDF remain byte-identical to C009.
- PDF state: unchanged, 16 pages, SHA-256 `B78BEC5893108BA340659351CF81CE9ABA1D8124C31768C3C19375794643E34D`.
- Legacy integrity: the fresh test run regenerated two `4.4/__pycache__` files; both were restored byte-for-byte from the immutable prechange snapshot. Only the three approved content files differ from baseline.
- Evidence directory: `changes/C010_review_closure_audit/`.
- Evidence manifest rows: 4/4 verified.
- Evidence manifest SHA-256: `3B5592C941A44F26AB6E6AC07AD5EB5A0AE0F22FEAD2FB4200A820AA42FB0593`.
- Scientific interpretation: the camera-ready response is complete, but the manuscript must continue to present the result as conditional and benchmark-local rather than implying that every evidence gap has been empirically eliminated.

### C011 — Reviewer 1.3 candidate-scope factorial

- Added `camera_ready/preflight_factorial_coverage.py` and `camera_ready/run_factorial_attribution.py`.
- Added an explicit `preselected_edges` prediction branch that validates an exact candidate scope, does not silently reapply `I_causal`, rejects supervision fields, and fails closed on missing semantic scores.
- Coverage gate: legacy cache covers all 2,905 full-closure fingerprints; current filtered table covers 2,506. A complete immutable full-closure binary score table was derived without API calls.
- Published run: `camera_ready/artifacts/runs/r13-factorial-full-20260909T1300`.
- Run manifest SHA-256: `162E7EB73D606CD3B15696BC910CC99F873706D2DA7B2A1336690501E249C11E`.
- Result: C_E/C_W/C_I all have 100% truth-edge recall; controls F1=.88 and frozen LLM F1=.92; C_E/C_I difference-in-differences=0.000. Shuffle p-values are .0759 (C_E) and .0539 (C_W/C_I).
- Important boundary: the generator has `causal_drop=0`, so C_W=C_I. This resolves the specified filter confound only on the fixed graph/oracle-start benchmark, not end-to-end attribution.
- Tests: 42/42 passed after C012 integration; R13-specific exact-scope and fast frozen-path replay tests pass.
- Evidence manifest SHA-256: `131A7E63141203B66F152790EA5E95DC223382C0F42101B28265FF33902FD886`.
- Evidence directory: `changes/C011_r13_factorial/`.

### C012 — Reviewer 1.4 strict Text-to-SPL evaluation audit

- Added `camera_ready/strict_text_to_spl_audit.py` and strict-metric regression tests.
- Published run: `camera_ready/artifacts/runs/r14-strict-audit-20260909T1330`.
- Run manifest SHA-256: `E37B4CEE0A9B6FE453FCA9DA48B17CA015A0633EC870A0C08ED89FE06809FB1D`.
- Matched first-attempt rates: schema-only 88.0/93.5/50.0/78.8% and Full prototype 100/100/70/91.0% for easy/medium/hard/all. Stress Full is 64/75 (85.3%) at t=0 and 74/75 after repair.
- Syntax, repository predicate, and SQLite-oracle fields are reported separately. 63 Full-prototype t=0 rows are overall-valid but oracle-false; complex-query oracle skips are retained rather than hidden.
- Baseline 2 is labelled Full prototype, not a pure RAG ablation. The stress set shares the same two schema signatures and is not presented as public/schema-disjoint validation.
- Evidence manifest SHA-256: `BC32660BC6C4567C01015401BD3776883BC282A7410794B57EC3329F3E46A2BD`.
- Evidence directory: `changes/C012_r14_strict_evaluation/`.

### C013 — integrated manuscript, handoff, and build boundary

- Integrated R13/R14 numbers and limitations into `llncs_submit/main.tex`, `RESPONSE_TO_REVIEWERS_DRAFT.md`, and `REVISION_ANALYSIS_ZH.md`.
- Added `camera_ready/HANDOFF_TO_5_6_SOL.md` with unresolved high-judgment tasks, acceptance criteria, and exact artifact paths.
- Local Tectonic reached 17-page XDV with warnings but PDF emission failed because the offline cache lacked `cmmi5.pfb`; no source-level fatal error or unresolved reference was observed. Existing C009 PDF remains untouched.
- Evidence manifest SHA-256: `2F4CDA9C9DC4E20BD2B0000AA46FF60DE608C63D387993095893596577E35E96`.
- Evidence directory: `changes/C013_integration_and_handoff/`.

### C014 — ground-truth-free Text-to-SPL replay boundary

- Added a zero-API replay evaluator that passes archived $t=0$ code through the repository rule validator with `ground_truth_logic=''` and no model client. This is an evaluator-boundary check, not a new generation or independent benchmark.
- Rule-only replay results: schema-only 350/496 (70.6%), Full prototype 353/455 (77.6%), and stress Full 46/64 (71.9%). The historical 100% value is therefore not described as a ground-truth-free RAG result.
- Updated the manuscript, reviewer response, Chinese revision analysis, 5.6-sol handoff, and regression tests to bind these values to the immutable artifact.
- Published run: `camera_ready/artifacts/runs/r14-strict-audit-gtfree-20260909T1430/`.
- Run manifest SHA-256: `CC26567A3F13CCB26248690DF8AD050B05A4690D1807D26DA52F6A8531E5AA04`.
- Tests: 44/44 passed after the no-GT replay and manuscript-binding checks.
- Evidence manifest SHA-256: `595248990FF1E2BF5D874AC7370877CECD2DAB5B034BE93CC4EE3B61A260EAEB`.
- Evidence directory: `changes/C014_r14_gtfree_boundary/`.

### C015 — reviewer-closure audit synchronization

- Synchronized `camera_ready/REVIEW_CLOSURE_AUDIT_ZH.md` with the R13 candidate-scope factorial, R14 strict audit, C014 no-GT replay, current 44/44 test run, and the latest 17-page XDV/PDF-font build boundary.
- Archived the current `main.log`; the source reaches XDV but PDF emission remains blocked by missing `cmmi5.pfb` in the offline cache. The C009 PDF remains untouched.
- Evidence manifest SHA-256: `7FFF1F40FBAF782A15C85945FA9FC509914AAE594A04B22BC619BDDA67E73E4B`.
- Evidence directory: `changes/C015_closure_audit_sync/`.

### C016 — R1.3/R1.4 mechanical boundary audit

- Added a read-only audit for the timestamp-sensitive prompt/fingerprint boundary, candidate-scope diagnostics, prediction supervision-parameter boundary, historical `ground_truth_logic` call sites, and strict/GT-free Text-to-SPL provenance.
- Confirmed mechanically that the prompt exposes `time_u/time_v`, but changing either endpoint timestamp leaves the current fingerprint unchanged; the current generator has `causal_drop_total=0`; and `predict_single_path` has no supervision argument.
- Confirmed `4.2/run_hetero_exp.py` contains 19 `ground_truth_logic` occurrences, including the baseline-2 JOIN repair and semantic/oracle evaluation. This is a provenance warning, not a new independent generation result.
- Immutable audit run: `camera_ready/artifacts/runs/r16-boundary-audit-20260909T1600/`.
- Run manifest SHA-256: `1B562885692E468D4A27CF593D47A42F26E5BC7906E39E61F325FDBC8F2104FF`.
- Tests: 46/46 passed after adding timestamp and prediction-boundary regression tests.
- Evidence manifest SHA-256: `1D8400DF67A1F08F7B1BE834667BDE867148A150215138FCDF3F0C0D02D72F14`.
- Evidence directory: `changes/C016_boundary_audit/`.

### C017 — closure-audit count synchronization

- Corrected the reviewer-closure audit's stale 44/44 sentence to the current 46/46 test run and linked the C016 boundary audit.
- Evidence manifest SHA-256: `2ED6E3ADFB46139F87D879D6E7FD4A7FBCF05AF8199F7F95DBB9C76BACFE6131`.
- Evidence directory: `changes/C017_closure_count_sync/`.

### C018 — deterministic missing-score regression

- Fixed a hash-seed-dependent test that removed an arbitrary score and could accidentally remove an already time-window-filtered edge, causing a false test failure.
- The test now removes the score for the known retained `s -> good` edge and passes 46/46 under `PYTHONHASHSEED=1`, `7`, and `42`.
- Evidence manifest SHA-256: `134B3758A7E95ED5B695E7FD36A51A89489E65CF1E53C2C619D85F3E302E1DA9`.
- Evidence directory: `changes/C018_deterministic_missing_score_test/`.

### C019 — closure-audit archive pointer synchronization

- Corrected the closure-audit pointer so its current 46/46 statement refers to the C017/C018 archives rather than the earlier C016 snapshot.
- Evidence manifest SHA-256: `EB3A1C4BE760C9C423E3EBF5A906F90819D8461B3DEA7B3121B59FACEF40E5CB`.
- Evidence directory: `changes/C019_closure_archive_pointer_sync/`.

### C020 — R1.3/R1.4 high-judgment sufficiency decision and evidence narrowing

- Added `camera_ready/audit_review_sufficiency.py`, an immutable zero-API audit for the timestamp-key migration gate, an observable-only entity-disconnect mechanism fixture, SQLite-oracle scope decomposition, and negative controls.
- Published the corrected binding run `camera_ready/artifacts/runs/r21-sol-sufficiency-20260909T1720/`; run manifest SHA-256 is `463794CBBD0C9EC43C8F2CC5A3753CB1D47DE4FFA90298F46CD5F83A7D0C378A`, payload SHA-256 is `3DF6AAE3513F22EB3C8644A0B12F782C52D92FF5FCA48430A0324CA90ABE7BBD`, and `api_calls=0`.
- Preserved the earlier `r20-sol-sufficiency-20260909T1700/` byte-for-byte. A sibling superseded pointer records that its fixture used a non-canonical per-edge time computation; it must not support paper claims. The corrected R21 fixture imports production `_alert_time_allowed_nodes`, and regression tests bind formal `C_W_edges_total=2818` and `window_drop_total=450`.
- R1.3 decision: the published `C_E/C_W/C_I` result remains only a fixed-graph conditional ranking result because `causal_drop=0` and `C_W=C_I`. The entity fixture is mechanism/regression evidence only. A hypothetical timestamp-sensitive v2 requires 3,258 keys and has zero legacy cache hits, so production v1 is unchanged and no scores were fabricated or copied.
- R1.4 decision: no legitimate frozen schema-disjoint/denotation benchmark can be formed from repository resources. Main Full t=0 SQL is decomposed as 130 weak-witness pass + 45 seeded-empty + 18 missing-table harness failure + 12 complex skip; all 26 stress Full t=0 SQL rows are skipped. Historical no-GT replay remains explicitly a replay, not new generation.
- Updated the manuscript, reviewer response, Chinese revision/audit documents, handoff, audit wording, and manuscript-binding tests so each claim is limited to its supporting artifact.
- Tests: 53/53 passed in 34.827 seconds. The five canonical R13/R14/R14-GT-free/R16/R21 run directories verified.
- Compile boundary: cached Tectonic produced a 17-page XDV; log scan found zero fatal/undefined, duplicate-label, overfull, or unresolved-reference hits, with underfull warnings retained. No final PDF is claimed because the offline font-cache gate remains separate.
- Current manuscript source SHA-256: `9CDC2D6E9FDB8B0026C958A1DC439D800D0C03F824D0810FF3EF9128431524CF`.
- Evidence manifest SHA-256: `D108D593CBD0F102E4D3D7B640476DED50ABF9F175BBAA1E3809BB543AA202B4`.
- Evidence directory: `changes/C020_sol_r13_r14_decision/`.

### C021 — R1.3/R1.4 empirical-closure reality check

- Added `camera_ready/R13_R14_EMPIRICAL_CLOSURE_REALITY_CHECK_ZH.md` to record the distinction between implementation/claim correction and positive empirical closure.
- Recorded R1.3 as partially empirically addressed: the time-window component is tested, but the entity-filter-by-LLM interaction remains open because the original generator has `C_W=C_I` and `causal_drop=0`.
- Recorded R1.4 as a corrected historical result with an open external-evidence gap: schema-disjoint generation, executable denotation evaluation, and enterprise-schema generalization remain unvalidated.
- Defined minimum acceptance gates for any future claim that R1.3 or R1.4 is fully solved, plus deadline-aware priorities.
- This change is documentation-only: no manuscript source, experiment, score cache, or immutable run was modified.
- Decision document SHA-256: `B7C79BCE34D4223FFF03566D11AB8D874E8CE4034F854EE04AED3EEB8886BB58`.
- Evidence manifest SHA-256: `8D5417E59594EC910921674444A9DF5B4978BE95635C1F1FE673669740CBC347`.
- Evidence directory: `changes/C021_r13_r14_empirical_closure_reality_check/`.

### C022 — evidence mapping and release-consistency audit

- Corrected `llncs_submit/main.tex` so the primary/counterfactual run and the candidate-scope factorial are identified as separate immutable runs rather than being implicitly conflated.
- Updated the canonical evidence map to associate the primary tables with `synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000` and the candidate-scope table with `r13-factorial-full-20260909T1300`.
- Updated `camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md` to name both run IDs in the reproducibility statement.
- No experiment, frozen cache, or prior immutable run was modified. No new scientific number was introduced.
- Self-assessment: R1.1/R1.2/R1.3/R1.4/R1.5 remain PARTIAL because their external or causal empirical gaps remain; R2 remains PASS from prior code/rerun/test evidence. This C022 item repairs provenance presentation only.
- C022 audit record: `codex修改和思考/C022_evidence_mapping_audit.md`.

### C023 — claim governance verification, README creation, and delivery audit

- Ran `python -m pytest camera_ready/tests/ -v` → **54 passed, 16 subtests passed** (exit 0). Test count increased from 53/53 to 54/54 due to a new test added in the boundary audit (R21 sufficiency). No regression introduced.
- Gate V1: Scanned `llncs_submit/main.tex` for forbidden overclaims. All occurrences of "statistically significant", "end-to-end", "enterprise-SOC", "pure RAG", "DARPA" and "automatic chain start" are in correct negative/limited context (listed as exclusions, not positive claims). No forbidden overclaims found.
- Gate V2: Verified R1.3/R1.4 status consistency between `main.tex` and `camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md`. Both documents correctly state R1.3 as "partial empirical solution" and R1.4 as "error corrected, external evidence open". No full-resolution claims found in either document.
- Conclusion: `llncs_submit/main.tex` requires **no content changes**. The existing manuscript already correctly expresses all conditional scope limiters, p-value disclaimers, and applicability boundaries required by the camera-ready.
- Gate V3 (LaTeX): Tectonic compiler not available in the current Windows environment (`tectonic.exe` not found; TeX Live / MiKTeX not installed). Final PDF generation is blocked by environment limitation, not by source errors. The XDV build from C020 passed source-level checks; the C009 16-page PDF (`SHA256: B78BEC58...`) remains the last successfully generated artifact. PDF delivery is a separate environment step pending TeX installation.
- Created `f:\llm_trace_exp\README.md` as the root project说明书 per user workspace rule.
- main.tex SHA-256: `863082e1275ac2f411cfee075cee25c76f2ba03d55d7fb765fc0d2bb92923b14`
- Tests: 54/54 PASS (updated from 53/53)
- Modified files: `README.md` (new), `REVISION_LEDGER.md` (C023 entry appended)
- Not modified: `llncs_submit/main.tex`, `camera_ready/RESPONSE_TO_REVIEWERS_DRAFT.md`, any frozen artifact
- Gate V1 result: PASS
- Gate V2 result: PASS
- Gate V3 result: PARTIAL (LaTeX compiler unavailable; source passes XDV-level checks)
- Self-assessment: The submission is ready at the evidence and manuscript content level. Remaining blockers are administrative (author names, TeX build) and outside the scope of evidence correction.
- C023 agent session: dual-Agent consult (Phase 1), unified plan (Phase 2), Phases 3-5 executed in this session.

### C024 — limited wording polish

- Applied a narrow wording pass to clarify repository-local retrieval scope and reviewer-response boundaries.
- No experiment, frozen artifact, score, table value, or scientific conclusion changed.
- Regression result remained **54 passed, 16 subtests passed**.

### C025 — author metadata and publishing declarations

- Replaced anonymous placeholders with Anda Wu and Yonggang Gong, Beijing Technology and Business University, author emails, and the corresponding-author marker.
- Added funding, data/code availability, generative-AI-use, and competing-interest declarations.
- Added Anda Wu's verified ORCID `0009-0005-3338-3890`; Yonggang Gong's ORCID remains intentionally blank.
- No scientific result or immutable experiment artifact changed.

### C026 — bibliography repair, PDF build, and delivery acceptance

- Audited all 33 bibliography entries and confirmed that references 1--33 are each cited in the manuscript.
- Corrected publisher/venue/DOI metadata where authoritative sources confirmed mismatches, including CAPTAIN, the LLM-security survey, NoDoze, POIROT, KAIROS, ProvDetector, MORSE, StreamSpot, UNICORN, PrioTracker, THREATRACE, SHADEWATCHER, RapSheet, LogPPT, NIDS-GPT, the free-rider study, and SNIPER.
- Reworded the RapSheet related-work sentence to match its tactical-provenance method and changed the appendix evidence table to wrapping columns, eliminating a 27.33 pt overfull box.
- Built with pinned portable Tectonic 0.17.0. Final PDF: 18 pages; main content 12 pages; appendix starts on page 13; references start on page 16.
- PDF checks: zero Overfull boxes, zero text-boundary violations, all fonts embedded, no empty pages, and high-resolution visual review PASS.
- ISPEC 2026 rule verified from the official CFP: at most 16 main-content pages and at most 20 total pages.
- Final tests: **54 passed, 16 subtests passed**.
- `llncs_submit/main.tex` SHA-256: `52b83879d5aae94c12c945d3d376519ce0b85a8f670aa312a51ce18a4b2679a6`.
- `ISPEC2026_LLM_Trace_Camera_Ready.pdf` SHA-256: `278ca05297528faf8a3bccac5135ec1fda329db5d02df89cde27743490a6020e`.
- Rebuilt the minimal submission archive with exactly `main.tex`, `llncs.cls`, and `figures/image1.png`; archive integrity and byte-for-byte source/image equality checks passed. ZIP SHA-256: `343a136bfdc05e5e28872ff21c9b511459ab97bcbb3eb148b2c1b8d67df58919`.
- Extracted that ZIP into an isolated directory and compiled it independently with Tectonic 0.17.0: exit 0, 18 pages, and no `Overfull` boxes. The independently built PDF hash differs from the release PDF because PDF build metadata is nondeterministic; source and package integrity are the acceptance criteria.
### C027 — secondary authoritative bibliography audit and regression lock

- Reconciled the delayed independent bibliography audit against the current C026 manuscript rather than blindly applying findings derived from older values. Most reported issues (including refs. 6, 10, 13--23, and 30) were already corrected in C026.
- Corrected the seven residual authoritative metadata errors only: ref. 1 (DARPA year and current program URL), ref. 2 (NIST SP 800-207 authors), ref. 4 (Sigma authors/title), ref. 11 (Practical Whole-System Provenance Capture, SoCC 2017), ref. 24 (LogGPT authors), ref. 32 (SAQL authors/title/URL), and ref. 33 (DeepLog DOI).
- Preserved refs. 3 and 7 because their current manuscript entries are defensible and differ from the stale values described by the audit. No unrelated bibliography entry, scientific result, figure, table, or reviewer-response claim was changed.
- Added a bibliography metadata regression test that requires the corrected values and forbids the seven superseded values. Final tests: **55 passed, 16 subtests passed**.
- Built with pinned portable Tectonic 0.17.0: exit 0, 18 pages, zero `Overfull` boxes, and no empty text pages.
- Rebuilt the minimal archive with exactly `main.tex`, `llncs.cls`, and `figures/image1.png`; byte-for-byte archive checks passed. An isolated extraction compiled independently to 18 pages with zero `Overfull` boxes.
- `llncs_submit/main.tex` SHA-256: `1e1c479c4876d13de9ec5e69d9aa32ad5378329f0fb53550999f6690a6b56a9e`.
- `ISPEC2026_LLM_Trace_Camera_Ready.pdf` SHA-256: `f0bc20822d65c34fda12b2797fd001bc44dcddc882e278e516142b70a8382ddf`.
- `ISPEC2026_LLM_Trace_LaTeX_Submission.zip` SHA-256: `4ed1fd44d35cf7781279034278bda39fc242516be890782d471a7af7171201ef`.
- Scientific closure remains unchanged: R1.3 and R1.4 are PARTIAL; R2 is PASS. C027 is a citation-integrity and delivery-maintenance revision.

### C028 — native-language polish, evaluation-boundary figure, and final release

- Completed two independent read-only editorial/scientific-risk reviews before modification and reconciled them into one bounded plan: preserve every scientific value and closure boundary; polish only templated or repetitive prose; redraw only Figure 1; clarify two table labels; and expand Discussion/Conclusion without adding claims.
- Polished the abstract, introduction, contribution statements, discussion, conclusion, and reviewer response into direct, restrained US academic English. A stock-phrase scan found no checked AI-style phrases.
- Redrew Figure 1 as a grayscale-safe four-stage workflow whose dashed boundary encloses only the preconstructed graph input and evaluated path-ranking stages. The figure and caption explicitly exclude graph construction, start inference, enterprise generalization, and analyst benefit.
- Clarified that $C_W=C_I$, renamed Table 5 to `Imperfect-match campaigns and exact-path wins`, and changed Table 8's delta header to `Delta vs. shuffle mean`. No score, table value, immutable run ID, or experiment artifact changed.
- Expanded the conclusion into four evidence-aligned paragraphs: measured result, non-claims, methodological contribution, and next evidence priorities. Reviewer closure remains R1.1--R1.5 `PARTIAL` and R2 `PASS`.
- Corrected the camera-ready deadline to **2026-09-13**, following the explicit acceptance email rather than the stale 2026-09-15 project note.
- Step 0 freeze/scope gate passed; continuation queue exhausted successfully (1/1); final tests: **55 passed, 16 subtests passed**.
- Built with pinned Tectonic 0.17.0: 18 pages, no empty pages, zero `Overfull`, zero undefined references/citations. Figure 1 attachment-specific visual review passed. One unrelated generic vision report was rejected because it hallucinated a different paper and venue.
- Rebuilt the minimal ZIP with exactly `main.tex`, `llncs.cls`, and `figures/image1.png`; an isolated extraction compiled to 18 pages with zero `Overfull` and matched all three authoritative files byte-for-byte.
- C027 release artifacts were preserved under `camera_ready/archive/C027_pre_C028/` with their original hashes.
- `llncs_submit/main.tex` SHA-256: `b437744800ffa4450cb09b1f4ed36049c513e67eec7205cd6fb311f2f5629e08`.
- `llncs_submit/figures/image1.png` SHA-256: `327f8f37f9c53835db3f696dc556fd6a5dbd00a1f44d3e7d9bbd306e64f77b52`.
- `ISPEC2026_LLM_Trace_Camera_Ready.pdf` SHA-256: `7992d8c3a31df4605538ecb6011f56082b8f0b7e2cb4261f072194d87a72c747`.
- `ISPEC2026_LLM_Trace_LaTeX_Submission.zip` SHA-256: `6dfa993754f3483eaa74f80133568f4a1621932defa717e1046be5a77b9e7fc2`.
- Detailed audit: `camera_ready/C028_NATIVE_LANGUAGE_FIGURE_RELEASE_AUDIT.md`.

### C029 — AI-paper Figure 1 vector redesign and release revalidation

- Used the user-supplied AI-paper figure only as a visual-language reference and retained the C028 manuscript as the factual authority.
- Rebuilt Figure 1 as four compact numbered cards with original line-art, a shared candidate/ranked graph topology, a highlighted single path, and explicit role labels: front-end context, auxiliary diagnostic, fixed input, and evaluated ranking.
- Preserved the scientific boundary: the dashed primary-experiment boundary starts at the preconstructed graph input; graph construction, start inference, enterprise generalization, and analyst benefit remain outside validated scope.
- Replaced the LaTeX raster binding with `figures/image1.pdf` at exact text width. The figure is a 4.80 x 2.34 in vector PDF with embedded fonts and zero raster objects; a deterministic 300-DPI PNG and editable SVG are also retained.
- Added deterministic generator and mechanical figure verifier. Two consecutive runs matched for PDF, PNG, and SVG; all figure gates passed, including grayscale and 7-pt print-size checks.
- Full regression: 55/55 tests passed. Pinned cached Tectonic build and isolated ZIP build both produced 18 pages with zero `Overfull`, undefined references/citations, or fatal TeX errors.
- Acceptance-loop Step 0 passed on attempt 1 and confirmed the frozen Pilot/scope anchor remains intact.
- The C029 ZIP contains exactly `main.tex`, `llncs.cls`, and `figures/image1.pdf`, byte-for-byte matched to the authoritative source tree.
- C028 is recoverable under `camera_ready/archive/C028_pre_C029_ai_figure/`.
- Release hashes: main source `2383AF2C...`, vector figure `8A73DAA3...`, PDF `AB57EB90...`, ZIP `283E7432...`.
- Scientific closure is unchanged: R1.1--R1.5 remain PARTIAL; R2 remains PASS.
- Detailed audit: `camera_ready/C029_AI_PAPER_FIGURE_RELEASE_AUDIT.md`.

### C030 — reader-facing integration of all reviewer concerns

- Integrated Review 1.1--1.5 and Review 2 across the manuscript without adding experiments, regenerating scores, changing frozen artifacts, or altering reported numerical results.
- Removed reviewer-number and submission-history language from the paper. The reviewer response remains the only document organized by reviewer identifiers.
- Recast the existing `C_E/C_W/C_I` result as a candidate-scope sensitivity analysis, standardized the paragraph on the current `C_I` notation, and replaced the overstrong `bounds` wording with a benchmark-local observed difference-in-differences statement.
- Recast the path-cost correction as a self-contained mathematical contrast: `-log(clip(p(e)))` is used; `-log(1-p(e))` would reverse the ordering and is not used.
- Preserved the evidence boundary: R1.1--R1.5 remain `PARTIAL`; R2 remains `PASS`.
- Added a reader-facing manuscript regression check. Final suite: 56/56 tests passed.
- Tectonic 0.17.0 build: 18 pages, zero Overfull, no unresolved references/citations, no empty pages, and all 26 font resources embedded.
- The minimal three-file ZIP was extracted and compiled independently; all package inputs match the authoritative source byte-for-byte.
- Acceptance-loop Step 0 passed on attempt 1; state: `.claude/skills/acceptance-loop/state/c030_reader_facing_review_integration.json`.
- Pre-C030 recovery archive: `camera_ready/archive/C029_pre_C030_reader_facing_review_integration/`.
- Detailed audits: `camera_ready/C030_REVIEW_INTEGRATION_RELEASE_AUDIT.md` and `codex修改和思考/C030_六项审稿问题全文读者自洽整合与验收.md`.
- Release hashes: source `D39D11AB...`, PDF `26954026...`, ZIP `1B392A8D...`.
