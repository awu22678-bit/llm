# -*- coding: utf-8 -*-
"""v29: academic English rewrite (§1–§2, §3.1, §5.2–5.8) + move interpretation to §6.
Numbers/tables/figures frozen. Source: v28_EN_fixed."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
SRC_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v28_EN_fixed.docx"
SRC_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v28_ZH_backup.docx"
OUT_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v29_EN.docx"
OUT_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v29_ZH_backup.docx"


def set_text(p: Paragraph, text: str, size: float = 11, bold: bool = False) -> None:
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:eastAsia"), "Times New Roman" if size else "宋体")


def save_safe(doc: Document, path: Path) -> Path:
    try:
        doc.save(str(path))
        return path
    except PermissionError:
        alt = path.with_name(path.stem + "_wip" + path.suffix)
        doc.save(str(alt))
        print("LOCKED ->", alt)
        return alt


# Exact old_prefix -> new text (match if paragraph startswith old_prefix)
EN_REPLACEMENTS: list[tuple[str, str, float | None]] = [
    # Abstract
    (
        "After Zero Trust deployment, Tier-2/3 audits often yield",
        "Zero Trust Tier-2/3 audits often produce oversized provenance subgraphs whose "
        "false-positive edges are costly to review. We study explainable attack-edge path "
        "attribution under hub noise at account/session granularity (no natural-person mapping) "
        "and propose LLM-Trace: RAG-assisted retrieval, LLM semantic scoring on reverse-closure "
        "candidates, and MLE single-path extraction. Under a fair same-graph single-path protocol "
        "on a synthetic application-layer benchmark, LLM-Trace reaches primary F1=0.96 (+4pp over "
        "an in-repo single-path control; not an official WATSON/Captain reproduction). Offline "
        "semantic-score counterfactuals drop F1 to 0.90/0.88; topology-only single-path already "
        "reaches ~0.90–0.92, so LLM scores supply a measured increment. Automatic chain-start "
        "inference can fail under ultra-deep benign noise; a same-layer real-capture pilot (n=3) "
        "reports unpruned e2e F1≈0–0.5 as the main-text lower bound. We position this as Practice "
        "and Experience: a reproducible protocol and deployment-sensitivity evidence package, "
        "not an SOTA claim.",
        11,
    ),
    # §1
    (
        "We study the application layer logs relied upon for Tier-2/3",
        "We target application-layer logs used in Zero Trust Tier-2/3 compliance audits—"
        "bastion sessions, 4A privileged operations, and database audits—where nodes carry "
        "business semantics (accounts, approval policies, data labels) unlike syscall-level "
        "provenance such as DARPA Transparent Computing [10]. Section 5.9 uses DARPA slices as "
        "a negative semantic-level contrast.",
        11,
    ),
    (
        "Zero Trust Architecture (ZTA) requires continuous verification",
        "Zero Trust Architecture (ZTA) requires continuous verification of endpoints and "
        "identities [1]. Analysts still write SPL/SQL/DSL across heterogeneous sources, so a "
        "single cross-source correlation can take 30–45 minutes in SOC tickets. Living-off-the-Land "
        "(LotL) attacks [9] further weaken rule-only Alert baselines [8] in both recall and "
        "interpretability as log volume grows.",
        11,
    ),
    (
        "The existing provenance graph route is still difficult to satisfy",
        "Existing provenance routes struggle to satisfy three needs at once: session-window "
        "abstractions [2] inject many benign hub edges; reverse closures in the spirit of "
        "Captain [3] keep thousands of false positives under dense backgrounds; and pure LLM "
        "query generation lacks executable verification [4][5]. Compilable retrieval, FP "
        "compression, and attack-edge path attribution remain incompletely solved. Our evaluation "
        "granularity is attack edges on account/session/command events; we do not map natural "
        "persons (employee IDs/names), which is downstream of enterprise 4A/IdP.",
        11,
    ),
    (
        "Therefore, this article proposes LLM-Trace:",
        "We propose LLM-Trace: RAG injects compliance constraints [7], Text-to-SPL compiles "
        "queries, and reverse-subgraph candidates receive batch semantic scores before MLE "
        "single-path extraction (chain-start → alert; parallel forks are out of scope). The LLM "
        "scores only ~100 post-closure edge candidates, bounding overhead.",
        11,
    ),
    (
        "(1) Mechanism contribution:",
        "(1) Mechanism. Under identical candidate closure and single-path output, semantic "
        "weighting compresses hub mislinks: fair comparison F1=0.96 (+4pp). Offline "
        "counterfactuals show that constant/shuffled semantic scores lower the replay track from "
        "0.98 to 0.90/0.88 (replay track ≠ primary pipeline; must not be mixed).",
        11,
    ),
    (
        "(2) Deployment contribution:",
        "(2) Deployment. We provide an alert-driven chain-start ladder (1-hop anchor / automatic "
        "inference / longest-path control) and show that automatic inference can fully fail under "
        "ultra-deep benign chains—so GT chain-start evaluation upper bounds must not be read as "
        "production defaults.",
        11,
    ),
    (
        "(3) Boundary contribution:",
        "(3) Boundary. Syscall comparison marks an out-of-scope domain; semantic counterfactuals "
        "separate LLM credit from single-path constraints; ultra-deep benign chains quantify "
        "chain-start fragility; same-layer real capture reports unpruned lower bounds versus "
        "rule-on pruning sensitivity.",
        11,
    ),
    # §2
    (
        "Provenance graphs and attack detection. CamFlow",
        "Provenance graphs and attack detection. CamFlow builds system-wide provenance from "
        "syscalls and file/network events [11]; HOLMES and POIROT detect APT via information-flow "
        "correlation and attack-pattern alignment [12][13]; Kairos, ProvDetector, and MORSE study "
        "anomaly detection and alert triage on provenance graphs [14][15][16]. Most of these works "
        "define node/edge semantics via kernel-level causal dependencies and output suspicious "
        "subgraphs or anomaly scores that rarely match an analyst’s natural-language audit intent, "
        "and they rarely compress to a single reviewable blame chain. Application-layer compliance "
        "logs (bastion, 4A, DB audit) sit at a different abstraction: nodes carry accounts, "
        "policies, and data labels, and false positives often arise from compliance-shaped benign "
        "operations rather than syscall expansion. Session-window methods reduce noise via "
        "session abstraction [2]; StreamSpot detects system-level anomalies on streaming "
        "heterogeneous graphs [17]. Both remain system/session-centric and do not target "
        "attack-edge adjudication. Section 5.9 illustrates the applicability boundary on "
        "semantic-free graphs with DARPA syscall slices.",
        11,
    ),
    (
        "Real-time detection and post-event tracing. Captain",
        "Real-time detection and post-event tracing. Captain combines gradient rules with a "
        "provenance GNN for adaptive detection [3]; ThreaTrace and ShadeWatcher pursue threat "
        "tracking via GNN and recommendation models [18][19]; NoDoze and RapSheet focus on "
        "provenance alert triage and association mining [20][21]. We do not reuse their dedicated "
        "training stacks. Instead, we adopt reverse-BFS closure to form candidate edge sets for "
        "FP comparison, replace GNN training with zero-shot LLM soft scores, and adjudicate hub "
        "attack edges on post-closure candidates at the hundred-edge scale. A rule-only Alert "
        "baseline serves as a LotL lower bound [8].",
        11,
    ),
    (
        "LLM and security analysis. The review work summarizes",
        "LLM and security analysis. Surveys summarize LLM uses in cybersecurity [4]; LogGPT and "
        "prompt-based log parsing test LLM log understanding [22][23]. Recent ISPEC practice work "
        "applies GPT-style models to anomaly and intrusion detection [28][30]; complex-attack "
        "traffic detection likewise stresses interpretability [29]. Text-to-SQL grounds "
        "natural-language query compilation [5][6], and SAQL targets streaming security analytics "
        "[24]. We use RAG to inject compliant field mappings for executable cross-source joins "
        "[7]; Text-to-SPL with ESR checks completes retrieval. Pruning scores only in-closure "
        "candidate batches, distinct from full-graph generative querying and end-to-end closed "
        "outputs.",
        11,
    ),
    # §3.1
    (
        "Defender capabilities: Has heterogeneous log collection",
        "Defender capabilities: The defender has heterogeneous log collection, centralized "
        "storage, and UEBA/DLP alerts [25], but no unified query language. Analysts can state "
        "natural-language audit intent. Production may apply declarative session/agent alignment "
        "rules to suppress known bypasses (real-capture e2e with/without this rule is reported "
        "separately in §5.10).",
        11,
    ),
    (
        "Objective: after log compilation we obtain entity set V",
        "Objective: After log compilation we obtain entity set V and an event sequence forming "
        "provenance graph G=(V,E) with |V|≈10^3 per campaign. Entities are accounts, hosts, "
        "sessions, and command events; we do not model natural-person identifiers. Alert node "
        "a∈V is raised by rules or UEBA. Given a, recover attack-edge subset E_attack ⊆ E so that "
        "path v_start→a is explainable with minimal FP.",
        11,
    ),
    (
        "Chain-start v_start deployment ladder",
        "Chain-start ladder (experimental controls in §5.7): (T1a) UEBA 1-hop—direct predecessor "
        "of a in the closure; (T1b) automatic inference—argmax over source set S of "
        "0.5·norm_depth(s)+0.3·norm_hub(s)+0.2·rule_prior(s), with depth = shortest-path hops "
        "s→a and hub_raw=1/(1+indeg(s)) (blind test in §5.8 removes _v2/_v3/_v4 suffix hard-coding); "
        "rule_prior covers ssh_login / proxy_connect / permission_change; α,β,γ fixed at "
        "0.5/0.3/0.2; (T2) longest-path source in S; (T3) analyst-specified. Evaluation upper "
        "bound uses GT chain-start v1.",
        11,
    ),
    (
        "3.4 Provenance graph construction and Reverse-closure foil",
        "3.4 Provenance graph construction and reverse closure",
        11,
    ),
    (
        "The retrieval results are aligned with host, session, and file events",
        "Retrieval results are aligned with host, session, and file events into directed "
        "provenance graph G. With alert a as sink, reverse BFS along dependency edges yields "
        "candidate closure C_E, following reverse-tracing paradigms such as Captain, UNICORN, "
        "and PrioTracker [3][26][27].",
        11,
    ),
    (
        "Apply a weak intersection constraint of",
        "We apply a weak Δt ≤ 3600s and entity-intersection filter on closure edges (u,v) to "
        "obtain C_I. For each e∈C_I the LLM returns semantic consistency p(e)∈[0,1]; semantic "
        "cost is c(e)=1−p(e) and edge weight w(e)=−log(max(c(e),ε)).",
        11,
    ),
    (
        "LLM pruning batch processing:",
        "LLM batch scoring: Closure edges are grouped by (src_entity, dst_entity, event_type). "
        "Each group receives a short prompt (“Does this edge belong to the same attack "
        "narrative?”) and a YES/NO probability p. Intra-group edges share context to reduce "
        "tokens; fingerprint count equals the number of deduplicated prompt templates.",
        11,
    ),
    (
        "Fair single-path baseline:",
        "Fair single-path baselines: (i) L2-SP—shortest path on I_causal with hub penalty "
        "w=1+0.1·indeg(v) (results_captain_singlepath.csv); (ii) L2-SP-Rule—same subgraph with "
        "event-type priors (ssh_login, file_transfer, concurrent_session, …) as a stronger "
        "LLM-free heuristic (results_captain_singlepath_rule.csv).",
        11,
    ),
    # §4 settings (light)
    (
        "Campaign design: Main set C_00",
        "Campaign design: Main set C_00–C_19 is a synthetic Zero Trust suite (office network, "
        "privileged ops, DB exfiltration); each campaign has 5 GT attack edges, and chain_start "
        "is the first malicious execution on the initially compromised host. Stress subset "
        "C_21–C_25 clones compliance-shaped behaviors outside the time window. SEED=42.",
        11,
    ),
    (
        "- Alert-only foil-2Rule:",
        "- Alert-only baseline (2 LotL rules, 300s window) [8][9].",
        11,
    ),
    (
        "- Session-window foil-simplified:",
        "- Session-window baseline (600s entity-window clustering) [2].",
        11,
    ),
    (
        "- Captain-simplified:",
        "- Reverse-closure baseline: full reverse-closure edge set for FP comparison [3].",
        11,
    ),
    (
        "Comparing the two levels:",
        "Two comparison levels: Table 2 shows full-closure FP expansion (not fair single-path "
        "F1); Table 3 compares F1 under the single-path setting.",
        11,
    ),
    (
        "Evaluation indicators:",
        "Metrics: attack-edge P/R/F1 (aggregated TP/FP/FN over 20 campaigns), plus FP/FN, "
        "per-campaign wall clock, tokens, and graph compression.",
        11,
    ),
    # §5.2–5.8 fact-only
    (
        "As shown in Table 2, Alert-only foil targets LotL",
        "Table 2: Alert-only LotL F1=0 [8][9]; Session-window FP peaks at 50,000 [2]; "
        "reverse-closure FP reaches 3,168 [3].",
        11,
    ),
    (
        "LLM-Trace outputs a single MLE path, FN=4",
        "LLM-Trace outputs one MLE path: FN=4 (parallel branches uncovered), FP reduced from "
        "3,168 to 4, F1=0.96.",
        11,
    ),
    (
        "Table 2 Multi-edge closure FP explosion foil comparison",
        "Table 2 Multi-edge reverse-closure FP expansion (ρ=3000, 20-campaign aggregate; not a "
        "fair single-path F1 comparison)",
        10,
    ),
    (
        "Figure 3 Comparison of Precision/Recall/F1 of the attack edges of the four systems",
        "Figure 3 Attack-edge Precision/Recall/F1 under the Table 2 full-closure setting "
        "(fair single-path: Table 3).",
        10,
    ),
    (
        "ρ scan (ρ∈{100,…,10000}) shows that Captain’s total closure FP",
        "Under ρ∈{100,…,10000}, reverse-closure FP grows roughly linearly with noise; LLM-Trace "
        "single-path FP stays single-digit for ρ=3000–10000 (FP=4 at ρ=3000; FP≤8 at ρ=10000).",
        11,
    ),
    (
        "Table 3 compares the three systems under single path setting",
        "Table 3 (GT chain-start evaluation upper bound): in-repo L2-SP F1=0.92 (FP=8); "
        "L2-SP-Rule F1=0.90 (FP=10); LLM-Trace F1=0.96 (FP=4)—+4pp / +6pp under identical graph "
        "and output granularity. Gains must not be extrapolated to official Captain binaries or "
        "to the UEBA 1-hop deployment track (§5.7).",
        11,
    ),
    (
        "Table 4 divides subsets according to Captain performance:",
        "Table 4 partitions by reverse-closure control performance: S_gain = four campaigns with "
        "control F1<1.0. Macro +4pp comes mainly from S_gain (ΔF1=+0.40); the other 16 campaigns "
        "already have control F1=1.0 and show no LLM uplift. See §6 for interpretation.",
        11,
    ),
    (
        "Case C_08: There are still 161 candidate edges",
        "Case C_08 (fact): after I_causal, 161 candidates remain; L2-SP selects a "
        "concurrent_session clone at the hub; LLM-Trace outputs 5 edges preserving the v1→v6 "
        "attack chain. Interpretation deferred to §6.",
        11,
    ),
    (
        "Table 5 first shows the closure expansion according to the edge set size:",
        "Table 5 reports edge-set expansion: L1/L2 are multi-edge sets (FP not reviewable). After "
        "I_causal, mean |E| matches L1 (163; C_08=161). Isomorphic single-path controls: "
        "L2-SP=I_causal+hub-penalized shortest path (Table 3, F1=0.92); L2-SP-const=same Dijkstra "
        "with constant semantic scores (Table 18, F1=0.90); L3=non-uniform semantic MLE (Table 3, "
        "F1=0.96). Relative to L2-SP / L2-SP-const the semantic increments are +4pp / ~+6–8pp; "
        "L1→L3 (0.059→0.96) also changes output granularity and must not be read as LLM-only "
        "magic. Discussion in §6.",
        11,
    ),
    (
        "On the main set, RAG on/off F1 is about 0.94/0.92",
        "Main set: RAG on/off F1≈0.94/0.92 (small margin; event types already encode rule threads).",
        11,
    ),
    (
        "But on the pressure subset C_21–C_25, F1=0.6 without RAG",
        "Stress subset C_21–C_25: F1=0.6 without RAG and F1=1.0 with RAG [7].",
        11,
    ),
    (
        "In order to test whether the gain only comes from the",
        "To test whether gains come only from forced single-path structure, we keep I_causal and "
        "Dijkstra fixed at GT chain-start and replace cached scores only: original; constant=0.5; "
        "shuffle across fingerprint keys (SEED=42). Fully offline; no API calls.",
        11,
    ),
    (
        "L2-SP only takes about 94 ms/20 campaigns.",
        "L2-SP wall clock ≈94 ms / 20 campaigns. LLM-Trace deployment latency follows the API cold "
        "run in Table 15 (~736 s total for 20 campaigns). Single-campaign C_08 cold-start P95 "
        "wall clock is 10.51 s.",
        11,
    ),
    (
        "Table 3 takes the GT chain-start v1",
        "Table 3 uses GT chain-start v1 (oracle) as the evaluation upper bound; production must "
        "infer v_start from the alert and closure topology (§3.1). Table 9 reruns the same "
        "single-path pipeline on ρ=3000, 20 campaigns for: GT upper bound (=Table 3); T1b "
        "(recommended); T2 longest-path control; T1a UEBA 1-hop lower bound (Recall capped ≈0.2).",
        11,
    ),
    (
        "T1b chain-start 20/20 (Appendix A2), so the LLM is still 0.96",
        "T1b recovers chain-start 20/20 (Appendix A2), so LLM F1 remains 0.96; the control’s 0.88 "
        "reflects the inferred pipeline versus the Table 3 I_causal implementation. T2 recovers "
        "0/20; under T1a both LLM and control are 0.33.",
        11,
    ),
    (
        "Table 10 reproduces the fair comparison of Table 3 under the T1b chain-start.",
        "Table 10 reproduces Table 3’s fair comparison under T1b. “Inferred” means chain-start "
        "from the §3.1 formula (not GT v1); “FullAPI” means the full engine_llm_trace path "
        "(including path refine; DRY_RUN=false), primarily from the main-experiment cache. "
        "Table 11 uses a simplified scoring path without path refine and must not be mixed with "
        "Table 10. L2-SP-Inferred and LLM-Trace-Inferred-FullAPI match Table 3 systems with only "
        "the chain-start source changed.",
        11,
    ),
    (
        "On the T1b deployment rail, compared to the simplified single-path baseline",
        "On the T1b track, LLM rises from 0.88 to 0.96 (+8pp) versus the same-repo single-path "
        "control, same direction as Table 3. Chain-start 20/20 holds on this synthetic benchmark "
        "only; real topologies need §5.8 checks, and ultra-deep benign chains can drive recovery "
        "to 0.",
        11,
    ),
    (
        "5.8 Co-adaptation test",
        "5.8 Robustness and co-adaptation checks",
        11,
    ),
    (
        "Lexical layer: Rename the 3 types of actions",
        "Lexical layer: three action types are renamed (e.g., file_archive→data_bundle) without "
        "changing LLM prompt hard-coding. The rule prior still uses old tokens (F1=0.90); LLM "
        "with RAG alias bridging stays 0.94 and drops to 0.88 without bridging (Table 11). "
        "Topology/ID layer: T1b inference with blinded node IDs and suffix hub penalty removed "
        "(Table 12) still recovers 20/20, so results do not depend on naming suffixes; depth "
        "remains coupled to the synthetic topology.",
        11,
    ),
    (
        "Topology depth perturbation: Before each battle alarm",
        "Topology depth perturbation: before each campaign alert, a benign ultra-deep chain of "
        "length 8/12 (action=concurrent_session, unlabeled) is attached; then T1b runs with "
        "α=0.5, β=0.3, γ=0.2 and suffix hub off. Recovery falls from 20/20 to 0/20 under default "
        "weights; raising γ to 1.0 (action prior only) restores 20/20. Numbers only; interpretation "
        "in §6. CSV: 4.3/results_t1b_topology_perturb.csv.",
        11,
    ),
    (
        "CSV：4.3/results_t1b_topology_perturb.csv。",
        "",  # cleared if separate leftover; handled by previous merge
        11,
    ),
    (
        "LLM-Trace F1_LLM≈0.057[10] on DARPA TC system call level slice",
        "On a DARPA TC syscall-level slice (ρ=1000), LLM-Trace F1_LLM≈0.057 [10]: the method is "
        "out of scope for semantic-free syscall graphs, not a failure in the target domain. "
        "Primary claims apply only to application-layer compliance logs with account/policy/"
        "command-object semantics.",
        11,
    ),
    # §6 expanded discussion
    (
        "Taken together, the evidence package means three things for practice.",
        "Taken together, the evidence package means three things for practice. First, single-path "
        "constraints make reverse closures reviewable, while non-uniform LLM edge scores add a "
        "measured increment (about +4pp over L2-SP; constant/shuffle counterfactuals still leave "
        "topology-only performance near 0.90). Second, gains concentrate on hard hub campaigns "
        "(S_gain)—e.g., C_08, where semantic scoring rejects concurrent_session clones that "
        "shortest-path selects—and are not free: C_03 shows local regression absorbed by the "
        "primary aggregate F1=0.96. Third, deployment is brittle without explicit assumptions—"
        "deep-benign chains can nullify T1b recovery (Table 19), syscall graphs are out of scope, "
        "and same-layer capture without bypass suppression can fall to unpruned e2e F1 in "
        "{0.0,0.5}. In-repo baselines remain paradigm contrasts only, not NDSS-system beat "
        "claims. Unique contribution: a reproducible single-path attribution protocol that "
        "separates semantic credit from topology constraints and reports failure modes alongside "
        "headline accuracy—suited to Practice tracks that value evaluation discipline over SOTA "
        "leaderboard claims.",
        11,
    ),
    (
        "Limitations. Headlines remain synthetic;",
        "Limitations. Headlines remain synthetic; real capture is n=3; pruned perfect scores are "
        "rule-on sensitivity only and must not replace unpruned lower bounds. No multi-path APT "
        "coverage; residual generator–prompt co-adaptation risk remains. Table-numbering in the "
        "body follows evidence insertion order (Tables 18/19/20 appear beside related subsections) "
        "and does not change primary claims.",
        11,
    ),
    (
        "LLM-Trace shows that account/session-level single-path semantic attribution",
        "LLM-Trace shows that account/session-level single-path semantic attribution is feasible "
        "for offline Zero Trust Tier-2/3 triage: primary fair single-path F1=0.96 with "
        "protocol-aligned semantic credit, explicit chain-start fragility, and same-layer "
        "unpruned lower bounds. What changes is the audit artifact—from browsing oversized "
        "subgraphs to a reviewable attack-edge path—not natural-person naming. Next: scale to "
        "larger de-identified enterprise logs with multi-path recall targets, and productize "
        "bypass suppression together with tuned chain-start priors.",
        11,
    ),
]


ZH_REPLACEMENTS: list[tuple[str, str, float | None]] = [
    (
        "零信任落地后，Tier-2/3 审计常得到过大的出处子图",
        "零信任 Tier-2/3 审计常得到过大的出处子图：误报边多、难以审阅。本文在账号/会话粒度（不含自然人映射）"
        "研究可解释攻击边路径归因，提出 LLM-Trace：RAG 辅助检索、反向闭包候选上的 LLM 语义打分与 MLE 单路径提取。"
        "在合成应用层基准的同图公平单路径协议下，主结论 F1=0.96（相对仓内单路径对照 +4pp；非官方 WATSON/Captain 复现）。"
        "离线语义分反事实使 F1 降至 0.90/0.88；纯拓扑单路径已约 0.90–0.92，故 LLM 分提供可测增量。"
        "超深良性噪声下自动链首推断可失效；同层真采试点（n=3）正文主报 unpruned e2e F1≈0–0.5 下界。"
        "定位为 Practice and Experience：可复现协议与部署敏感性证据包，而非 SOTA 宣称。",
        11,
    ),
    (
        "本文讨论零信任环境下 Tier-2/3 合规审计所依赖的应用层日志",
        "本文面向零信任 Tier-2/3 合规审计所用的应用层日志——堡垒机会话、4A 特权操作与数据库审计；节点含账户、审批策略、"
        "数据分级等业务语义，与 DARPA Transparent Computing 等系统调用级溯源[10]不在同一抽象层。§5.9 以 DARPA 切片作语义层级负对照。",
        11,
    ),
    (
        "因此，本文提出 LLM-Trace：以 RAG 注入合规约束[7]",
        "因此提出 LLM-Trace：以 RAG 注入合规约束[7]，经 Text-to-SPL 编译查询，在反向子图候选上批处理语义打分并提取 MLE 单路径"
        "（链首→告警；不覆盖并行分叉）。大模型仅处理闭包后约百条边级候选以控制开销。",
        11,
    ),
    (
        "如表2所示，SIEM 针对 LotL 攻击 F1=0",
        "表2：Alert-only 对 LotL F1=0[8][9]；Session-window FP 触顶 50000[2]；反向闭包 FP 达 3168[3]。",
        11,
    ),
    (
        "表4 按 Captain 表现划分子集：",
        "表4 按反向闭包对照表现划分子集：S_gain 为对照 F1<1.0 的四场。宏观 +4pp 主要来自 S_gain（ΔF1=+0.40）；"
        "其余 16 场对照已为 F1=1.0，无 LLM 增益。含义见 §6。",
        11,
    ),
    (
        "案例 C_08：I_causal 后仍含 161 条候选边",
        "案例 C_08（事实）：I_causal 后仍含 161 条候选；L2-SP 在 hub 误选 concurrent_session 克隆边；"
        "LLM-Trace 输出 5 边并保留 v1→v6 攻击链。解释见 §6。",
        11,
    ),
    (
        "但在压力子集 C_21–C_25 上，无 RAG 时 F1=0.6，开 RAG 后 F1=1.0[7]。这表明 RAG 的核心价值在于应对与合规操作在字面上高度相似的克隆攻击。",
        "压力子集 C_21–C_25：无 RAG 时 F1=0.6，开 RAG 后 F1=1.0[7]。解释见 §6。",
        11,
    ),
    (
        "5.8  共适应检验",
        "5.8  鲁棒性与共适应检验",
        11,
    ),
    (
        "拓扑深度扰动：在每个战役告警前人工接入长度为 8/12 的良性超深链",
        "拓扑深度扰动：每战役告警前接入长度 8/12 的良性超深链（action=concurrent_session，无攻击标签），再跑 T1b"
        "（α=0.5,β=0.3,γ=0.2，关后缀 hub）。默认权重下恢复率由 20/20 降至 0/20；将 γ 提至 1.0（仅动作先验）可恢复 20/20。"
        "只报数字；解释见 §6。CSV：4.3/results_t1b_topology_perturb.csv。",
        11,
    ),
    (
        "综合证据对实践意味着三点。",
        "综合证据对实践意味着三点。其一，单路径约束使反向闭包可审阅，非均匀 LLM 边分再提供可测增量（相对 L2-SP 约 +4pp；"
        "常数/打乱反事实后拓扑单路径仍约 0.90）。其二，增益集中在硬咽喉战役（S_gain）——如 C_08 上语义打分拒绝最短路所选的 "
        "concurrent_session 克隆——且并非免费：C_03 局部倒退被主结论聚合 F1=0.96 吸收。其三，部署在缺省假设下脆弱："
        "超深良性链可使 T1b 恢复率归零（表19），系统调用图越界，同层真采无旁路抑制时 unpruned e2e F1 可落在 {0.0,0.5}。"
        "仓内基线仅为范式对照，不得读成击败 NDSS 官方系统。独特贡献：可复现的单路径归因协议，把语义贡献与拓扑约束解耦，"
        "并在头条准确率旁报告失效模式——契合重视评测纪律而非 SOTA 榜的 Practice 轨道。",
        11,
    ),
    (
        "LLM-Trace 表明账号/会话级单路径语义归因可用于离线零信任 Tier-2/3 分诊",
        "LLM-Trace 表明账号/会话级单路径语义归因可用于离线零信任 Tier-2/3 分诊：主表公平单路径 F1=0.96，语义增量协议对齐，"
        "链首脆弱性与同层 unpruned 下界一并披露。改变的是审计产物——从浏览过大子图到可审阅攻击边路径——而非自然人点名。"
        "下一步：扩大脱敏企业日志规模并设定多路径召回目标，将旁路抑制与链首先验一并产品化。",
        11,
    ),
]


def apply_replacements(doc: Document, pairs: list[tuple[str, str, float | None]]) -> int:
    n = 0
    paras = list(doc.paragraphs)
    for p in paras:
        t = p.text.strip()
        if not t:
            continue
        for prefix, new, size in pairs:
            if t.startswith(prefix):
                if new == "":
                    # clear leftover
                    set_text(p, "", size=size or 11)
                else:
                    set_text(p, new, size=size or 11, bold=False)
                n += 1
                break
    return n


def scrub_banned(doc: Document) -> int:
    """Light token fixes that remain after rewrite."""
    fixes = [
        ("this article", "this work"),
        ("This article", "This work"),
        ("foil comparison", "baseline comparison"),
        ("Alert-only foil", "Alert-only baseline"),
        ("Session-window foil", "Session-window baseline"),
        ("Captain-simplified", "Reverse-closure baseline"),
        ("in the warehouse", "in-repo"),
        ("side-steps", "scores"),
        ("per battle", "per campaign"),
        ("each battle", "each campaign"),
        ("true mining", "real capture"),
    ]
    n = 0
    for p in doc.paragraphs:
        t = p.text
        if not t.strip():
            continue
        newt = t
        for a, b in fixes:
            if a in newt:
                newt = newt.replace(a, b)
        if newt != t:
            # preserve approx size from first run
            size = 11
            if p.runs and p.runs[0].font.size:
                size = p.runs[0].font.size.pt
            set_text(p, newt, size=size)
            n += 1
    return n


def main() -> None:
    if not SRC_EN.exists():
        raise SystemExit(f"missing {SRC_EN}")
    doc = Document(str(SRC_EN))
    n1 = apply_replacements(doc, EN_REPLACEMENTS)
    n2 = scrub_banned(doc)
    out_en = save_safe(doc, OUT_EN)
    print("EN replacements", n1, "scrub paras", n2, "->", out_en.name)

    # ZH: copy v28 ZH then patch discussion if Chinese prefix exists; else keep + light note
    doc_zh = Document(str(SRC_ZH))
    # Try EN-style discussion if ZH already has matching Chinese discussion from v28
    nzh = apply_replacements(doc_zh, ZH_REPLACEMENTS)
    # Also rewrite key EN-left paragraphs if ZH file still has English from sync issues
    nzh2 = apply_replacements(doc_zh, EN_REPLACEMENTS)
    out_zh = save_safe(doc_zh, OUT_ZH)
    print("ZH replacements", nzh, "EN-on-ZH", nzh2, "->", out_zh.name)

    # verify banned tokens
    d = Document(str(out_en))
    bad = []
    for tok in ("this article", "foil", "warehouse", "side-steps", "battle alarm"):
        hits = sum(1 for p in d.paragraphs if tok in p.text)
        if hits:
            bad.append((tok, hits))
    print("banned_residual", bad)
    refs = sum(1 for p in d.paragraphs if p.text.strip().startswith("["))
    print("refs", refs)


if __name__ == "__main__":
    main()
