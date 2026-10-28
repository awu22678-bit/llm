# Response to Reviewers

We thank the reviewers for identifying issues that materially affected both the method description and the strength of our claims. We audited the implementation, separated prediction from evaluation, reran the main experiment through immutable offline runners, and removed auxiliary results that could not be compared under the corrected protocol. The corrected main result is F1=0.92 for frozen binary LLM judgments versus 0.88 for three matched deterministic single-path controls. The gain consists of two campaign wins and 18 ties. A new candidate-scope factorial evaluates the full reverse closure ($C_E$), the alert-time-window scope ($C_W$), and the deployed filtered scope ($C_I$); all three give the same +0.04 F1, with 100% candidate recall and zero difference-in-differences on this generator. In 1,000 within-campaign score permutations, the filtered scope gives 53/1,000 trials at or above 0.92 ($p=0.0539$), while the full closure gives 75/1,000 ($p=0.0759$). We therefore report a conditional, benchmark-local effect and do not claim statistical significance, enterprise generalization, or reduced analyst burden.

Closure status for this revision: R1.3 is `PARTIAL` because the generator does not exercise an entity-filter-by-scorer interaction; R1.4 is `PARTIAL` because the corrected repository-local diagnostic does not establish schema-disjoint generation or denotation accuracy. These labels record the remaining evidence boundary rather than treating claim correction as full empirical closure.

## Reviewer 1

### Comment 1: Lack of validation on real enterprise provenance logs

We agree. The submitted manuscript overstated the evidential role of the mini-range pilot. Our audit further showed that its nominal five scenarios reuse only two underlying capture windows and that its graph adapter uses the ground-truth checklist for representative/waypoint selection and some timestamp repair. It is therefore neither an independent five-sample validation set nor a label-free end-to-end graph-construction study.

We revised the abstract, evaluation map, pilot section, discussion, and conclusion accordingly. The mini-range is now labelled an exploratory failure-mode diagnostic. We explicitly state that no enterprise-SOC generalization follows from it and that independent enterprise captures remain required future work.

**Residual boundary.** This revision does not add independent enterprise captures. The pilot remains limited to two reused capture windows and cannot provide external validity.

### Comment 2: F1=0 collapse and uncertain robustness

We agree and retain the failures rather than averaging them away. In the revised diagnostic, P2 has unpruned F1=0 and P4 has rule-pruned F1=0. We use these cases only to demonstrate brittleness under short-route poisoning and insider staging. Because the five scenario rows are dependent re-annotations of two captures, we do not estimate a failure frequency or confidence interval, and we no longer present the pilot as robustness validation.

**Residual boundary.** The two collapse cases remain part of the evidence. Their frequency in deployment cannot be estimated from dependent re-annotations of two captures.

### Comment 3: Counterfactual scores do not decouple upstream filtering

We agree with the distinction. Constant and shuffle controls on a fixed filtered candidate graph can isolate whether the assignment of scores changes downstream path selection, but they cannot attribute graph construction, candidate recall, or filtering decisions to the LLM.

We changed the contribution from end-to-end semantic isolation to conditional downstream ranking and added an upstream candidate-scope intervention. For each campaign we run the same scorer on $C_E$, $C_W$, and $C_I$, pass the selected edge set explicitly to the predictor (so it cannot silently reapply $I_{causal}$), fail closed on missing fingerprints, and report candidate recall, edge/fingerprint counts, paired deltas, and a difference-in-differences. The full legacy cache covers all 2,905 $C_E$ fingerprints; no default score is imputed. All three labelled scopes retain 100% truth-edge recall and produce F1=0.88 for the controls and 0.92 for frozen LLM scores. The $C_E$ shuffle mean is 0.88896 ($p=0.0759$); $C_W$ and $C_I$ both have mean 0.88818 ($p=0.0539$). However, the generator has zero entity-filter removals, so $C_W=C_I$: the experiment addresses restoration of time-window-excluded edges but does not test an entity-filter-by-scorer interaction. We therefore no longer describe the upstream-filter concern as fully resolved. The immutable performance artifact is `r13-factorial-full-20260909T1300`.

We also audited the timestamp/cache boundary without making model calls. The legacy v1 fingerprint omits time, while the single-edge prompt displays it and the batch scorer omits it. A hypothetical time-sensitive v2 requires 3,258 keys and has zero hits in the legacy cache, so we did not copy old scores or change the production key. An observable-only entity-disconnect fixture confirms that the predicate executes when anchors are broken, but it uses no LLM scores and is explicitly not a dataset-level performance experiment. Both no-go decisions and the mechanism-only fixture are archived in `r21-sol-sufficiency-20260909T1720`.

**Residual boundary.** The factorial varies the time-window boundary, but the generator removes zero edges under the entity-anchor predicate ($C_W=C_I$). It therefore does not test an entity-filter-by-scorer interaction; closing that gap requires a preregistered entity-disjoint evaluation with newly scored candidates.

### Comment 4: Reproducibility and the 100% Text-to-SPL/RAG result

We agree. Code inspection showed that the retrieval implementation is keyword-triggered Top-1 with a character-bigram cosine fallback, not the BM25+dense Top-k pipeline described in the submitted manuscript. More importantly, 45 hard SQL rows in the archived 500-row result were repaired after the code inspected ground_truth_logic and injected a JOIN-specific message. Baseline 2 also adds hard global constraints and a keyword-triggered JOIN template, so it is a Full-prototype condition rather than a pure RAG-only ablation.

We removed the 500/500 headline. A strict immutable zero-API audit now counts only rows that terminate successfully at the first attempt, before any ground-truth-triggered repair, and reports syntax, repository predicate, and SQLite fields separately. The $t=0$ generation call itself does not receive ground truth, but the reported `overall_valid` field includes the repository ground-truth predicate validator. The matched schema-only first-attempt rates are 88.0%, 93.5%, 50.0%, and 78.8% (easy/medium/hard/all); the Full-prototype rates are 100.0%, 100.0%, 70.0%, and 91.0%. On the separate 75-row stress file, the corresponding first-attempt result is 64/75 (85.3%), rather than the repair-assisted 74/75. The audit also confirms that the stress set uses the same two schema types and is not a public or schema-disjoint benchmark. The immutable artifact is `r14-strict-audit-20260909T1330`. We no longer claim enterprise-schema generalization or public-benchmark comparability.

We further audited the SQLite field. Among 205 main Full-prototype $t=0$ SQL rows, 130 pass a weak seeded-witness check, 45 return an empty seeded result, 18 fail because the simple harness does not create `bastion_log`, and 12 complex rows are skipped; all 26 stress Full-prototype $t=0$ SQL rows are skipped. Empty seeded results are not automatically semantic errors, missing-table outcomes are harness failures, and skips are unscored. Negative controls also show that the weak witness can accept queries that omit the requested predicates. Consequently, we report none of these categories as denotation accuracy. This decomposition is in `r21-sol-sufficiency-20260909T1720`.

As an additional evaluator-boundary check, we replayed archived $t=0$ code with `ground_truth_logic=''` and no model client. The rule-only replay accepts 350/496 (70.6%) schema-only rows, 353/455 (77.6%) Full-prototype rows, and 46/64 (71.9%) stress rows, with zero API calls. This is not a new generation or an independent benchmark, but it makes explicit that the historical 100% value cannot be read as a ground-truth-free RAG result. The replay is archived as `r14-strict-audit-gtfree-20260909T1430`.

**Residual boundary.** This revision does not add a public or schema-disjoint benchmark. The repository-local validators and weak SQLite witness do not establish denotation accuracy on unseen enterprise schemas.

### Comment 5: Analyst burden is not empirically validated

We agree. We removed the 30--45 minute comparison and all claims of reduced completion time, cognitive load, or decision burden. The revised paper reports only the directly measured output-cardinality difference: the filtered candidate set averages 140.9 edges, whereas each method emits one five-edge path. We explicitly state that this is not evidence of user benefit and that a controlled analyst study is required.

**Residual boundary.** No controlled analyst study was conducted. Output-cardinality reduction is not evidence of time saved, lower cognitive load, or improved decision quality.

## Reviewer 2

### Comment: The submitted cost function appears to prefer lower semantic scores

The reviewer is correct. For minimum-cost search, the submitted expression w(e)=-log(1-p(e)) assigns a larger cost to a higher p(e) and reverses the intended ranking. We treated this as an algorithmic error, not merely a typographical clarification.

The corrected implementation clips p(e) to [1e-5, 1-1e-5] and uses w(e)=-log(p(e)). Thus higher semantic consistency produces lower cost, and minimizing the sum is equivalent to maximizing the product of the clipped edge scores. NaN, infinity, and scores outside [0,1] are rejected.

We reran all main tables using the corrected implementation, a label-free alert-relative filter, deterministic tie-breaking, and a complete immutable frozen score table. The corrected result is F1=0.92, not the submitted 0.96. Unit tests verify monotonic direction, numerical boundaries, invalid-input rejection, Dijkstra path choice, and additive/product equivalence. The method section explicitly records the correction so readers can distinguish the submitted formula from the camera-ready algorithm.

**Residual boundary.** None for this comment. The algorithmic error is corrected, the affected results were rerun, and regression tests bind the manuscript formula to the implementation.

## Final residual closure

This revision narrows the paper to a conditional, benchmark-local estimate on fixed graphs with oracle-supplied starts. It corrects the path-cost error (Reviewer 2), removes unsupported enterprise and analyst-benefit claims (Reviewer 1.1 and 1.5), retains the pilot collapses as failure-mode evidence (Reviewer 1.2), adds a candidate-scope factorial while preserving the unresolved entity-filter interaction (Reviewer 1.3), and replaces the historical 100% Text-to-SPL headline with first-attempt repository-local diagnostics (Reviewer 1.4). Independent captures, entity-disjoint scoring, schema-disjoint Text-to-SPL evaluation, and an analyst study remain future evidence requirements rather than claims of this paper.

## Additional audit corrections

During the audit we found and corrected issues beyond the explicit reviews:

1. The synthetic experiment starts from pre-authored event-to-event dependency edges; graph construction is not evaluated.
2. The primary experiment uses an oracle-provided first attack event as chain start. Legacy automatic-start results used benchmark-specific information and were removed.
3. A result previously labelled as a DARPA TC comparison was produced by the synthetic generator and contained no DARPA provenance records. The table and associated claim were removed.
4. Historical backend and latency tables used incompatible caches and an earlier path engine; they were removed.
5. The lightweight baselines are now named Uniform, Topology-HubPenalty, and EventTypeIP-Rule and are not described as official implementations of Captain, WATSON, or NoDoze.
6. The frozen 0.12/0.88 values are described as binary ranking scores, not calibrated probabilities or a statistical maximum-likelihood model.
7. The limitations now include single-path length preference, parallel-branch recall, generator-prompt co-adaptation, and prompt-injection risks from attacker-controlled log fields and retrieved text.

## Reproducibility and validation

The corrected path run (`synthetic-oracle-rho3000-binary-scores-shuffle1000-20260908T1000`), the separate candidate-scope factorial (`r13-factorial-full-20260909T1300`), strict Text-to-SPL audit, no-GT replay, boundary audit, and 5.6-sol sufficiency audit are immutable, hash-manifested, zero-API artifacts. The complete engineering suite is rerun after each source change; exact-scope, strict-metric, manuscript-binding, no-GT replay, timestamp migration, entity-fixture, and SQLite-scope regressions bind the reported boundaries to their artifacts. The camera-ready source is compiled with the pinned portable Tectonic 0.17.0 toolchain and receives a separate page-layout and visual inspection before release.
