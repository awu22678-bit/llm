# extract n=851 chars=49107 media=5
0|LLM-Trace: Single-Path Semantic Attribution on Application-Layer Provenance Graphs for Zero-Trust Tier-2/3 Compliance Auditing
1|—Semantic Score Counterfactuals, Chain-Start Perturbations, and Same-Layer Real-Capture Lower Bounds
2|Anonymous submission — ISPEC 2026 (Information Security Practice and Experience)
3|Abstract
4|After Zero Trust deployment, Tier-2/3 audits often yield oversized provenance subgraphs with many false-positive edges that are hard to review. We study explainable attack-edge path attribution under hub noise at account/session granularity (no natural-person mapping) and propose LLM-Trace: RAG-assisted cross-source retrieval, LLM semantic scoring on reverse-closure candidates, and MLE single-path extraction. On a synthetic application-layer benc...
5|Keywords: Zero Trust · compliance auditing · provenance graph · single-path semantic attribution · large language model
6|1 Introduction
7|This article discusses the application layer logs relied upon for Tier-2/3 compliance auditing in a zero-trust environment, including bastion machine sessions, 4A privileged operations, and database audits; nodes contain business semantics such as accounts, approval policies, and data classification, which are not at the same abstraction level as system call-level traceability such as DARPA Transparent Computing [10]. §5.9 uses DARPA slices as a negative comparison of the semantic level.
8|Zero Trust Architecture (ZTA) requires continuous verification of endpoints and identities [1]. Analysts need to write SPL/SQL/DSL among heterogeneous sources such as bastion machines, 4A, and database review, which requires high manual costs. Living-off-the-Land (LotL) attack [9] weakens the recall and interpretability of rule-based Alert-only foil [8]; after the log size is expanded, a single cross-source correlation often takes 30–45 minutes in a SOC work order.
9|The existing provenance graph route is still difficult to satisfy three points at the same time: Session-window foil-like wide window abstraction [2] introduces a large number of benign edges at throat nodes; Captain-like reverse closure [3] has thousands of false positives under high background density, and high recall but cannot be audited; pure LLM generated queries lack executable verification [4][5]. Compilable retrieval, false positive comp...
10|Therefore, this article proposes LLM-Trace: inject compliance constraints with RAG [7], compile the query through Text-to-SPL, batch semantic scoring on the reverse subgraph and extract the MLE single path (chain-start → alarm; parallel forks are not covered). Large models only process approximately 100 edge-level candidates after closure to control overhead.
11|(1) Mechanism contribution: Under the same candidate closure and single-path output, semantic weighting is used to compress throat misconnections; the main table fair comparison F1=0.96 (+4pp); the offline counterfactual shows that scrambling/constantizing the semantic score will reduce the recurrence track F1 from 0.98 to 0.88/0.90 (this recurrence track is different from the main table pipeline and must not be mixed).
12|(2) Deployment contribution: Provide an alarm-driven chain-start setting pedigree (last hop anchoring/automatic inference/longest path comparison), and report that automatic inference under ultra-deep benign chains can be invalid; avoid mistaking the GT chain-start evaluation upper bound as a production default.
13|(3) Boundary contribution: use system call comparison to mark inapplicable areas; use semantic counterfactuals to separate LLM and single-path constraints; use ultra-deep benign chains to quantify the vulnerability of the chain-start formula; use the same layer real-capture to report no pruning lower bound and pruning engineering settings.
14|2 Related Work
15|Provenance graphs and attack detection. CamFlow organizes system calls and file/network events into a system-wide traceability graph [11]; HOLMES and POIROT detect APT through information flow correlation and attack pattern alignment [12][13]; Kairos, ProvDetector, and MORSE further study anomaly detection and alarm triage on the traceability graph [14][15][16]. Most of the above works use kernel-level causal dependencies to define node and edge ...
16|Real-time detection and post-event tracing. Captain combines gradient rules with traceability graph GNN to achieve adaptive detection [3]; ThreaTrace and ShadeWatcher carry out threat tracking based on GNN and recommendation models respectively [18][19]; ​​NoDoze and RapSheet focus on traceability alarm triage and correlation mining [20][21]. This article does not reuse its dedicated model training route, but uses Captain's reverse BFS closure to...
17|LLM and security analysis. The review work summarizes the main application directions of LLM in network security [4]; LogGPT and prompt log parsing research test the feasibility of LLM in understanding log semantics [22][23]. In recent years, ISPEC has also implemented practical work using GPT for anomaly detection and intrusion detection [28][30]. Complex attack traffic detection also emphasizes interpretability and liability [29]. Text-to-SQL p...
18|3 Method
19|Figure 1 LLM-Trace overall architecture and four-stage pipeline (intent capture and RAG → Text-to-SPL → Reverse-closure foil → MLE single path pruning)
20|3.1 Threat model and problem definition
25|3.2  Intent Capture and RAG Compliance Injection
27|3.3 Text-to-SPL compilation and execution
29|3.4 Provenance graph construction and Reverse-closure foil
31|3.5 Spatiotemporal filtering and MLE single path
35|Fair single-path baseline: (i) L2-SP extracts the shortest path single chain on the I_causal subgraph with a hub penalty of w=1+0.1·indeg(v) (results_captain_singlepath.csv); (ii) L2-SP-Rule reduces weight by event type prior (ssh_login, file_transfer, etc., concurrent_session) on the same subgraph weighted) weighted shortest path, representing a stronger LLM-free heuristic (results_captain_singlepath_rule.csv).
37|4 Experimental settings
44|- L2-SP: I_causal subgraph hub penalizes the shortest path, no LLM.
45|- L2-SP-Rule: I_causal subgraph event prior weighted shortest path, no LLM.
49|4.1 LLM and Reproducibility Configuration
51|Local deployment supplementary experiment (§5.11): Under the same pipeline and 20 campaign settings, Qwen2.5-7B-Instruct (vLLM, RTX 4090 24GB) is used as an open weight replacement backend; the results are only used for deployment boundary analysis and do not replace Table 3.
54|4.2 Evaluation Protocol
55|In order to avoid mixed reading of numbers caused by multiple sets of engine paths and cache strategies, the only main conclusion numbers in the full text are Table 3 (GT chain-start fair single path F1=0.96) and Table 10 (T1b deployment track F1=0.96). The 0.98 in Table 4/Table 18 only represents the campaign-by-campaign/offline cache reproduction track, which is used for gain subset and counterfactual analysis and must not replace the main conclusion. See Appendix A for complete mapping.
56|5 Experimental results and analysis
58|5.1 Retrieval Front-End (Brief)
76|5.2 End-to-end comparison: False positive compression and path reviewability
77|As shown in Table 2, Alert-only foil targets LotL attack F1=0[8][9]. Session-window foil's FP peaked at 50,000[2]. Captain-simplified total closure FP is as high as 3168[3].
78|LLM-Trace outputs a single MLE path, FN=4 (parallel attack branch is not covered), FP is reduced from 3168 to 4, and F1 is 0.96.
79|Table 2 Multi-edge closure FP explosion foil comparison (ρ=3000, 20 campaign aggregation; not a fair single-path F1 comparison)
105|0.960
106|0.960
107|0.960
111|Figure 3 Comparison of Precision/Recall/F1 of the attack edges of the four systems (corresponding to the full closure comparison setting in Table 2; see Table 3 for the fair single path).
114|5.3 Single-path fair comparison and conditional gain
115|Table 3 compares the three systems under single path setting (GT chain-start, evaluation upper bound). L2-SP F1=0.92, FP=8 in the warehouse; L2-SP-Rule F1=0.90, FP=10; LLM-Trace F1=0.96, FP=4. +4pp / +6pp respectively relative to the simplified single-path baseline of the same graph and granularity; this increment must not be extrapolated to beyond the official Captain system, nor to the UEBA 1-hop deployment track (§5.7).
116|Table 4 divides subsets according to Captain performance: S_gain is the four campaigns with Captain F1<1.0. The macro +4pp mainly comes from S_gain (ΔF1=+0.40); the remaining 16 Captain games are already F1=1.0, and there is no increase in LLM. This gain cannot be extrapolated to UEBA 1-hop deployment rails (§5.7).
117|Case C_08: There are still 161 candidate edges after I_causal; L2-SP mistakenly selects the concurrent_session clone edge at the hub; LLM-Trace combines the RAG strategy and command object semantics to output 5 edges and retain the v1→v6 attack chain. [7][2]
118|Table 3 Single-path fairness comparison (ρ=3000)
126|L2-SP-Rule
128|0.9000
129|0.9000
130|0.9000
133|L2-SP
135|0.9200
136|0.9200
137|0.9200
142|0.9600
143|0.9600
144|0.9600
148|Table 4 Conditional gain boundary (GT chain-start, ρ=3000)
153|ΔF1
156|0.92
157|0.98
166|0.92
167|0.98
174|Note: S_gain is only divided according to L2-SP (GT chain-start). The full set of LLM F1=0.98 comes from the replay track of the battle, which is different from the main number 0.96 pipeline in Table 3, and must not be mixed. The main number for external references and summaries should always be 0.96.
175|Fact: The +4pp against the simplified single-path baseline within the bin is almost entirely from the subset of campaigns where the heuristic is not fully scored; there is also local regression (see below).
176|Battle-by-campus anatomy (recurrence track, different from the main digital pipeline in Table 3): Captain F1=0.6→LLM F1=1.0 (Δ=+0.4) on S_gain={C_00,C_01,C_02,C_04}; C_08 is a qualitative success case of the throat hub (full score for both parties). At the same time, the regression must be reported: Captain F1=1.0 and LLM F1=0.6 (Δ=-0.4) on C_03, indicating that semantic pruning does not gain everywhere. This type of error is absorbed by the main...
177|Table 20 Campaign-by-campaign gain and regression examples (GT chain-start recurrence track; extracted from results_per_campaign_gain_boundary.csv)
198|C_03
213|Note: Table 20 is used to show gain concentration and local regression, and does not constitute the second set of main conclusions; external references are still subject to 0.96 in Table 3.
214|5.4 Three-level ablation and topology pruning
215|Table 5 first shows the closure expansion according to the edge set size: L1/L2 is evaluated with multi-edge sets (indicating that FP is not auditable). After L2 enables I_causal, the average |E| is still the same as L1 (163; C_08 is 161), and the throat noise cannot be removed by hard filtering. In order to block the protocol doubt that "L3 transition is only due to changing to a single path", a isomorphic single path comparison is added: L2-SP=...
216|Table 5 Ablation results (including isomorphic single-path control L2-SP / L2-SP-const)
235|0.960
237|L2-SP
239|0.92
241|L2-SP-const
243|0.90
245|Note: Table 5 is recommended to be read as a five-element protocol: L1/L2=multilateral set (unreviewability); L2-SP=Table 3 L2-SP (F1=0.92); L2-SP-const=Table 18 constant (F1=0.90); L3=Table 3 LLM-Trace (F1=0.96). The semantic increment only refers to the last three lines.
246|Figure 4 Comparison of three-level ablation F1 and FP (ρ=3000); FP is log scale
247|Fact: Spatiotemporal hard filtering does not reduce the number of false positive edges in the throat; under the isomorphic single-path protocol, the single path without LLM topology is about 0.90–0.92, and the main table rises to 0.96 after adding non-uniform semantic points.
248|5.5 RAG ablation and semantic cloning stress test
249|On the main set, RAG on/off F1 is about 0.94/0.92, gain margin. Main set 0.94 vs 0.92 The difference is small because the main set rule thread is already encoded in the event type.
250|But on the pressure subset C_21–C_25, F1=0.6 without RAG, and F1=1.0 with RAG on [7]. This demonstrates that the core value of RAG lies in combating cloning attacks that are highly literal and similar to compliance operations.
251|Table 6 Stress-subset RAG ablation
277|5.5b Semantic counterfactual ablation
279|Table 18 Semantic score counterfactual (ρ=3000, 20 campaign aggregation; offline cache)
288|0.98
289|0.98
290|0.98
308|Fact: On the offline cache recurrence track, original F1=0.98; constant=0.90; shuffle=0.88. Relative to constant/shuffle, the cache semantic score still brings a gain of about 8–10 percentage points; after constantization, F1 is still close to the topological single-path baseline magnitude, indicating that the single-path constraint itself contributes greatly. This section verifies the necessity of the mechanism without rewriting the main conclus...
309|5.6 Cost and latency trade-off
310|L2-SP only takes about 94 ms/20 campaigns. The LLM-Trace deployment delay is based on the API cold run in Table 15 (the total wall clock of 20 campaigns is about 736 s). Single campaign C_08 cold start P95 wall clock is 10.51 s (§4.5 segmented actual measurement).
311|Table 7 Accuracy—Cost Pareto (ρ=3000, 20 campaigns)
317|L2-SP
318|0.92
322|L2-SP-Rule
323|0.90
328|0.96
332|Figure 5 Pipeline segmentation delay P95 (API cold start execution, semantic cache hit ≈0%)
333|Table 8 Practical cost comparison (single campaign level)
345|Table 15, empty cache, mean over 20 campaigns
350|L2-SP
353|No LLM, F1≤0.92
355|5.7 Chain-Start Deployment Ladder
356|Table 3 takes the GT chain-start v1 (the initial compromised node marked in each battle, oracle) as the upper bound for evaluation; production must infer v_start from the alarm and closure topology (see §3.1 for the formula). Table 9 reruns the same single-path pipeline for four settings on ρ=3000, 20 campaigns: GT upper bound (=Table 3); T1b deployment (depth/hub/weak prior argmax on source point set S, recommended track); T2 control (longest-pa...
357|Table 9 Summary of deployment ladders at the chain-start (ρ=3000, 20 campaigns)
365|0.92
366|0.96
371|0.96
383|T1b chain-start 20/20 (Appendix A2), so the LLM is still 0.96; Captain 0.88 is the difference between the inferred pipeline and the I_causal implementation in Table 3. T2 chain-start 0/20, LLM and Captain under T1a are both 0.33 (the chain-start is too close, semantic pruning is invalid).
385|Table 10 reproduces the fair comparison of Table 3 under the T1b chain-start. In terms of naming, Inferred means that the chain-start is automatically inferred from the §3.1 formula, and GT v1 is no longer used; FullAPI means that LLM side-steps the complete engine_llm_trace process (including path refine, DRY_RUN=false), and the semantics are mainly based on the main experimental cache, and the API can still be called in case of miss. The LLM-Tr...
386|Table 10 Fair comparison of T1b automatic inference chain-start (synthetic baseline deployment track)
394|L2-SP-Inferred
403|0.960
404|0.960
405|0.960
408|On the T1b deployment rail, compared to the simplified single-path baseline in the same set warehouse, LLM increased from 0.88 to 0.96 (+8pp), which is in the same direction as Table 3; the chain-start 20/20 is only established in the synthetic benchmark, the real topology needs to be verified (§5.8), and the ultra-deep benign chain can reduce the recovery rate to 0.
409|Fact: F1 is still 0.96 when the chain-start is automatically inferred; F1 drops to 0.33 (same magnitude as the baseline) when the chain-start is anchored at the end of the jump.
410|5.8 Co-adaptation test
411|Lexical layer: Rename the 3 types of actions (file_archive→data_bundle, etc.), but do not change the LLM prompt hardcoding. Captain-Rule a priori still refers to the old words, and F1 maintains 0.90; LLM maintains 0.94 through RAG alias bridging, and drops to 0.88 without bridging (Table 11). Topology/ID layer: For T1b chain-start inference, the node ID is blinded and the suffix hub penalty is removed (Table 12); the chain-start recovery rate is ...
412|Table 11 Vocabulary perturbation (GT chain-start, ρ=3000)
422|0.900
423|0.900
424|0.900
433|Note: Table 11 is a simplified scoring path (without path refine), baseline F1=0.94; Table 3 main experiment F1=0.96 is a complete pipeline. See Appendix A for caliber.
434|Table 12 Blind test of chain-start recovery rate (ρ=3000, 20 campaigns)
451|Fact: After the action is renamed, F1=0.94 when there is alias mapping; the chain-start recovery rate is still 20/20 after node ID blinding.
454|Table 19 T1b chain-start recovery rate: ultra-deep benign chain disturbance (ρ=3000)
491|5.9 External validity: DARPA hierarchical comparison
492|LLM-Trace F1_LLM≈0.057[10] on DARPA TC system call level slice (ρ=1000): This result definition method is not suitable for semantic-free syscall graphs, rather than failures in the target domain. The main conclusion only applies to application layer compliance logs with business semantics such as account/policy/command objects.
493|Table 13 DARPA schema slices
508|0.0571
510|Fact: F1≈0.057 on system call slice; illustrates that the method is not applicable to the underlying graph without business semantics.
511|5.10 External Validity: Same-Layer Real-Capture Pilot (n=3)
512|The previous section used system call data to mark the inapplicable domain; this section uses real collection at the same abstraction layer to do a small-scale positive comparison. The pilot collects real session and command logs on the docker-compose range (bastion→appgw→db/web), shares the host clock, and uses session/port aligned L1 hard edge; soft edge is only enabled after DETACH_TRIGGER. The campaign includes shared throat concurrency, shor...
513|The evaluation protocol is aligned with the synthetic main experiment: the main report is e2e after pruning, while the unpruned lower bound is forced to be reported; waypoint F1 is supplemented. Identity granularity remains account/session.
514|Table 17 Same-layer real-capture pilot (n=3). Main-text reports unpruned e2e lower bound; pruned e2e is rule-on sensitivity only.
522|F1_LLM_e2e_unpruned
551|Note: F1_LLM/F1_LLM_e2e is e2e after declarative hub bypass pruning; F1_LLM_e2e_unpruned is the naked lower bound on the same graph without such pruning. p1/p3 without pruning, F1=0.5, p2=0.0; after pruning, all three are 1.0. No pruning is still no worse than (and often much higher than) the simplified reverse-closure foil (≈0.006–0.025). The main conclusion does not use this table to replace the synthesis table. CSV: 4.6 reality data/pilot/results/results_pilot.csv.
552|Fact: e2e F1∈{0.0,0.5} without pruning; F1=1.0 after pruning; simplified reverse-closure foil≈0.006–0.025. Engineering Implications: True throat bypass breaks naked e2e, lightweight session/agent alignment rules are declarable practice components, not hidden data cheats.
553|5.11 Local deployment and backend sensitivity
554|The main experiment (Table 3) uses DeepSeek-V4-Flash API, F1=0.96. To evaluate the deployable boundary under the constraint that the data does not go out of the domain, the local Qwen2.5-7B-Instruct (vLLM, RTX 4090 24GB, semantic cache cold start) is supplemented under the same pipeline (GT chain-start, ρ=3000, 20 campaigns).
555|The motivations include: (1) Compliance isolation requires that logs cannot be exported to third-party APIs; (2) Production traceability is mainly based on cold running, and the warm-cache lower bound is not suitable; (3) V4-Flash local deployment requires H200 or 2×A100 80GB-class hardware, and 24GB GPUs are evaluated with the 7B model, which is not equivalent.
556|Table 14 Backend sensitivity: accuracy comparison (ρ=3000, 20 campaigns, GT chain-start)
566|0.96
572|Qwen2.5-7B-Instruct
573|0.90
579|Table 15 Cold run delay comparison (20 campaign total wall clocks)
590|0.96
593|Qwen2.5-7B-Instruct
596|0.90
599|Table 16 Spot-check campaign F1 (ΔF1≤1pp as acceptable local-deployment threshold)
603|ΔF1
620|There are 6 more FPs and 6 more FNs locally than API (F1 decreases by 6pp); degradation is concentrated in C_00–C_03/C_05, and C_08 is consistent with API (F1=1.0). Cold running single battle wall clock API is about 33–42 s, local time is about 14–18 s.
621|Deployment level: (T0) API fixed responsibility track F1=0.96; (T1) Local 7B preliminary screening track F1=0.90; (T2) Small and medium-sized models cannot be regarded as equivalent replacements for V4-Flash.
622|Fact: After replacing the local 7B with the same pipeline, F1=0.90 (6 percentage points lower than the main API result), and the total cold run time is shorter.
623|6 Discussion and limitations
625|Limitations: The main results are still synthesizing the application layer benchmark; the real sampling pilot n=3, and the full score after pruning cannot be extrapolated to enterprise SOC generalization. Without pruning, e2e can be reduced to 0, indicating that bypass suppression must be written into the threat model as an explicit engineering component rather than implicit parameter adjustment. The baseline in the warehouse is a simplified para...
627|7 Conclusion
628|For ISPEC Practice and Experience, this article provides a reproducible application layer single-path attribution evidence chain: main table F1=0.96 (+4pp) and conditional gain boundary; semantic counterfactual separation constraints and scoring; chain-start pedigree and failure mode under ultra-deep disturbance; DARPA inapplicable domain and the same layer real-capture with/without pruning lower bound; local 7B accuracy-compliance trade-off. Wha...
629|Appendix A Evaluation Protocol and Reproducibility Map
631|Table A1 Protocol map (Table → CSV → Script)
637|Table 3
642|Table 4
646|Auxiliary; complete set LLM F1=0.98 non-primary number
647|Table 9
652|Table 10
657|Table 11
661|Simplified scoring path; F1=0.94 non-primary number
662|Table 12
667|Table 15
672|Table A2
676|Appendix; details of campaigns
677|Table A3
682|Table A4
688|Table A2 T1b chain-start recovery rate divided into campaigns (ρ=3000; corresponding to Table 9 MACRO 20/20 in the main text)
717|C_03
748|Table A3 Per-campaign attack-edge F1 (GT chain-start, ρ=3000; aggregate F1=0.96, FN=4)
765|C_03
793|Table A4 Blinded L2-SP F1 (T1b chain-start; protocol differs from Table 10)
801|0.90
802|0.90
803|0.90
807|0.90
808|0.90
809|0.90
818|Appendix B Text-to-SPL Auxiliary Evaluation (Details Deferred from Main Text)
820|References
830|[10] DARPA I2O. Transparent Computing Program Proposer's Day[EB/OL]. DARPA, 2015. https://www.darpa.mil/program/transparent-computing