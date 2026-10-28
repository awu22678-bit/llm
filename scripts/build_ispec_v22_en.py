# -*- coding: utf-8 -*-
"""ISPEC 2026 English anonymous LNCS-style draft aligned with Chinese v21 evidence."""
from __future__ import annotations

import csv
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "LLM_Trace_ISPEC2026_Paper_v22_EN.docx"
CF = ROOT / "4.3" / "results_counterfactual_semantic.csv"
T1B = ROOT / "4.3" / "results_t1b_topology_perturb.csv"
GAIN = ROOT / "4.3" / "results_per_campaign_gain_boundary.csv"
PILOT = ROOT / "4.6 reality data" / "pilot" / "results" / "results_pilot.csv"


def _p(doc, text, bold=False, size=10.5, align=None):
    para = doc.add_paragraph()
    if align is not None:
        para.alignment = align
    run = para.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    return para


def _h(doc, text, level=1):
    return doc.add_heading(text, level=level)


def _table(doc, caption, headers, rows):
    _p(doc, caption, bold=True, size=10)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        t.rows[0].cells[j].text = str(h)
    for i, row in enumerate(rows, 1):
        for j, val in enumerate(row):
            t.rows[i].cells[j].text = str(val)
    doc.add_paragraph()


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(15.5), Cm(23.5)  # LNCS-ish single column
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run(
        "LLM-Trace: Security Semantic Compilation and Provenance-Graph Pruning "
        "for Zero-Trust Tier-2/3 Compliance Auditing"
    )
    r.bold = True
    r.font.size = Pt(14)
    r.font.name = "Times New Roman"
    _p(
        doc,
        "Anonymous submission — ISPEC 2026 (Information Security Practice and Experience)",
        size=10,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )
    _p(
        doc,
        "Subtitle evidence track: semantic counterfactuals, chain-start perturbations, "
        "and same-layer real-capture lower bounds",
        size=10,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )

    _h(doc, "Abstract")
    _p(
        doc,
        "After Zero Trust deployment, Tier-2/3 audits often produce oversized provenance "
        "subgraphs that are hard to review. We study extractable, explainable attack-edge "
        "paths at account/session granularity (no natural-person identity mapping) and "
        "propose LLM-Trace: RAG-assisted cross-source retrieval, semantic scoring on a "
        "backward closure, and MLE single-path extraction. On a synthetic application-layer "
        "benchmark under a fair single-path protocol, the primary result is F1=0.96 "
        "(+4pp over an in-repo simplified single-path baseline; not an official WATSON/Captain "
        "reproduction). Offline semantic-score counterfactuals drop F1 to 0.90/0.88 under "
        "constant/shuffled scores, while topology-only single-path already reaches ~0.90–0.92, "
        "showing that non-uniform scores add incremental value rather than replacing the "
        "single-path constraint. Automatic chain-start inference can fall to 0/20 recovery "
        "under deep benign noise chains; a syscall slice near-failure marks an out-of-scope "
        "domain; a same-layer real-capture pilot (n=3) reports unpruned e2e F1 in {0.0,0.5} "
        "and pruned e2e F1=1.0. We position the work as Practice and Experience: a "
        "reproducible evaluation protocol and deployment-sensitivity evidence, not a SOTA claim.",
    )
    _p(
        doc,
        "Keywords: Zero Trust · compliance auditing · Text-to-SPL · provenance graph · large language model",
        size=10,
    )

    _h(doc, "1 Introduction")
    _p(
        doc,
        "We target application-layer logs used in Zero Trust Tier-2/3 compliance auditing—"
        "bastion sessions, 4A privileged operations, and database audit trails—whose nodes "
        "carry account, approval, and data-classification semantics. This abstraction differs "
        "from syscall-level provenance such as DARPA Transparent Computing; we use a DARPA "
        "slice only as a negative control (§5.7).",
    )
    _p(
        doc,
        "Analysts must write cross-source SPL/SQL/DSL joins by hand. Living-off-the-Land "
        "(LotL) attacks weaken rule-based SIEM recall and explainability, while growing log "
        "volume makes a single cross-source triage take tens of minutes in SOC tickets. "
        "Wide-window abstractions inflate hub false positives; reverse closures can reach "
        "thousands of edges with high recall but poor reviewability; pure LLM query generation "
        "often lacks executable validation. Compilable retrieval, false-positive compression, "
        "and attack-edge path attribution are rarely closed in one practice loop.",
    )
    _p(
        doc,
        "LLM-Trace injects compliance constraints via RAG, compiles natural-language intent "
        "to executable SPL, scores candidate edges on a Captain-style reverse subgraph, and "
        "extracts an MLE path from chain-start to alert (no parallel-fork coverage). The LLM "
        "only scores post-closure candidates at roughly hundred-edge scale.",
    )
    _p(
        doc,
        "Contributions. (1) Mechanism: under the same closure and single-path output, "
        "semantic weighting compresses hub mislinks; primary fair comparison reports F1=0.96 "
        "(+4pp); offline counterfactuals separate single-path constraints from non-uniform "
        "scores (replay track 0.98→0.88/0.90; not interchangeable with the primary 0.96). "
        "(2) Deployment: an alert-driven chain-start ladder (1-hop / auto-infer / longest-path) "
        "and a deep-benign perturbation that can nullify auto-infer recovery. "
        "(3) Boundaries: syscall negative control; same-layer real capture with mandatory "
        "unpruned lower bounds; local 7B deployment trade-off.",
    )

    _h(doc, "2 Related Work")
    _p(
        doc,
        "Syscall provenance detectors (HOLMES, Kairos, Captain, etc.) typically emit suspicious "
        "subgraphs or anomaly scores rather than a single reviewable attack-edge chain tied to "
        "analyst NL intent. WATSON-style session abstraction reduces noise but is not attack-edge "
        "attribution. We reuse reverse BFS closure as a false-positive foil and replace trained "
        "GNN scoring with zero-shot LLM soft scores on a small candidate set. Recent ISPEC "
        "practice papers apply GPT to anomaly/intrusion detection; Text-to-SQL/SAQL motivate "
        "compilable queries. Our focus is offline Tier-2/3 triage practice, not online IDS.",
    )

    _h(doc, "3 Method")
    _p(
        doc,
        "Threat model. Attackers can perform LotL on authorized terminals, move laterally via "
        "bastion, access sensitive databases, and create concurrent-session/proxy bypasses that "
        "raise hub degree. Defenders hold heterogeneous logs and UEBA/DLP alerts but lack a "
        "unified query language; analysts provide NL intents. Production may apply declarative "
        "session/proxy alignment to suppress known bypasses; the real-capture pilot reports "
        "e2e with and without that rule (§5.8).",
    )
    _p(
        doc,
        "Pipeline. (i) Intent+RAG (BM25+vector Top-5) injects policy snippets. "
        "(ii) Text-to-SPL compiles templates with time windows, entity filters, and join keys, "
        "then validates executability (auxiliary; details demoted). "
        "(iii) Align retrieved events into directed provenance G; reverse BFS from alert a "
        "yields closure C_E. (iv) I_causal applies Δt≤3600s and weak entity intersection; "
        "batched LLM scores yield p(e); edge weights w(e)=-log(max(1-p(e),ε)); Dijkstra "
        "returns one path from v_start to a.",
    )
    _p(
        doc,
        "Chain-start ladder. T1a: UEBA 1-hop predecessor (lower bound). T1b: argmax over "
        "sources with fixed weights on normalized depth, hub penalty, and weak action prior "
        "(recommended deployment track). T2: longest-path control. T3: analyst-specified. "
        "Evaluation upper bound uses GT chain-start v1.",
    )
    _p(
        doc,
        "Fair non-LLM single-path baselines on the same I_causal graph: Captain-SinglePath "
        "(hub-penalty shortest path) and Captain-SinglePath-Rule (hand-crafted event-type "
        "priors). Complexity is dominated by LLM wall-clock.",
    )

    _h(doc, "4 Experimental Setup")
    _p(
        doc,
        "Synthetic main set C_00–C_19 (SEED=42): office / privileged ops / DB exfiltration; "
        "5 GT attack edges per campaign; ρ=3000 (~3268 logs/campaign). Stress subset C_21–C_25 "
        "clones compliance-like actions outside the time window. Primary LLM backend: "
        "DeepSeek V4-Flash API, temperature=0.0, τ=0.85, batch≤20. Local supplement: "
        "Qwen2.5-7B-Instruct via vLLM on RTX 4090 24GB (deployment boundary only).",
    )
    _p(
        doc,
        "Baselines SIEM/WATSON/Captain are simplified in-repo reimplementations capturing "
        "core graph paradigms for same-graph contrast; they are not official NDSS binaries. "
        "Relative gains are valid only under identical provenance graphs and output "
        "granularity; numbers must not be read as beating official systems. "
        "Canonical headline numbers: Table 2 (GT single-path F1=0.96) and Table 5 "
        "(T1b deployment F1=0.96). Replay-track 0.98 in subset/counterfactual analyses "
        "must not replace the headline.",
    )

    _h(doc, "5 Results")

    _h(doc, "5.1 Retrieval Front-End (Auxiliary)", level=2)
    _p(
        doc,
        "RAG+Text-to-SPL enables cross-source retrieval but is not the primary claim. "
        "Self-built 500-query ESR details are deferred; they do not participate in attack-edge F1.",
    )

    _h(doc, "5.2 Full-Closure Reviewability Foil", level=2)
    _table(
        doc,
        "Table 1. Full-closure FP foil (ρ=3000, 20 campaigns; not a fair F1 comparison)",
        ["System", "P", "R", "F1", "FP", "FN"],
        [
            ["SIEM (simplified)", "0.000", "0.000", "0.000", "2", "100"],
            ["WATSON (simplified)", "0.002", "1.000", "0.004", "50000", "0"],
            ["Captain closure (simplified)", "0.031", "1.000", "0.059", "3168", "0"],
            ["LLM-Trace (single path)", "0.960", "0.960", "0.960", "4", "4"],
        ],
    )
    _p(
        doc,
        "Fact: closures can emit thousands of false-positive edges; forcing a single path "
        "reduces FP to single digits. Table 1 is a reviewability foil, not a fair contest "
        "against official Captain.",
    )

    _h(doc, "5.3 Fair Single-Path Comparison and Conditional Gains", level=2)
    _table(
        doc,
        "Table 2. Fair single-path comparison (GT chain-start, ρ=3000) — primary result",
        ["System", "LLM", "P", "R", "F1", "FP", "FN"],
        [
            ["Captain-SinglePath-Rule", "No", "0.90", "0.90", "0.90", "10", "10"],
            ["Captain-SinglePath (L2-SP)", "No", "0.92", "0.92", "0.92", "8", "8"],
            ["LLM-Trace (L3)", "Yes", "0.96", "0.96", "0.96", "4", "4"],
        ],
    )
    _p(
        doc,
        "Relative to the same-graph simplified single-path baselines, gains are +4pp / +6pp. "
        "These must not be extrapolated to official Captain systems or to UEBA 1-hop deployment.",
    )
    focus = [
        r
        for r in csv.DictReader(GAIN.open(encoding="utf-8-sig"))
        if r["Campaign"] in {"C_00", "C_01", "C_02", "C_03", "C_04", "C_08"}
    ]
    _table(
        doc,
        "Table 3. Per-campaign gain/regression samples (replay track; not a second headline)",
        ["Campaign", "Captain_F1", "LLM_F1", "Delta_F1", "S_gain"],
        [[r["Campaign"], r["Captain_F1"], r["LLM_F1"], r["Delta_F1"], r["S_gain"]] for r in focus],
    )
    _p(
        doc,
        "On S_gain={C_00,C_01,C_02,C_04}, Captain F1=0.6 rises to LLM F1=1.0. "
        "C_08 is a qualitative hub success (both perfect). We also report regression: "
        "C_03 drops from Captain 1.0 to LLM 0.6. Aggregate primary F1=0.96 already absorbs "
        "such errors; replay-track macro 0.98 must not replace Table 2.",
    )

    _h(doc, "5.4 Protocol-Aligned Ablation", level=2)
    _table(
        doc,
        "Table 4. Ablation with explicit protocol alignment",
        ["Level", "Output protocol", "Avg |E| / note", "F1", "FP"],
        [
            ["L1", "Multi-edge closure", "163", "0.059", "3168"],
            ["L2", "Multi-edge + I_causal", "163 (no hub cut)", "0.059", "3168"],
            ["L2-SP", "Single-path, hub penalty (=Table 2)", "path len ~5", "0.92", "8"],
            ["L2-SP-const", "Single-path, constant scores (=Table 6)", "path", "0.90", "10"],
            ["L3", "Single-path, non-uniform LLM scores", "path", "0.96", "4"],
        ],
    )
    _p(
        doc,
        "L1/L2 demonstrate that hard temporal/entity filters do not remove same-window hub "
        "noise under multi-edge scoring. Causal credit for semantics is L2-SP / L2-SP-const → L3 "
        "(+4pp / ~+6pp), not the L1→L3 jump that mixes output granularity changes.",
    )

    _h(doc, "5.5 Semantic Counterfactuals and RAG Stress", level=2)
    cf = list(csv.DictReader(CF.open(encoding="utf-8-sig")))
    _table(
        doc,
        "Table 6. Offline semantic-score counterfactuals (GT chain-start; cache mutate)",
        ["Mode", "P", "R", "F1", "TP", "FP", "FN"],
        [[r["Mode"], r["Precision"], r["Recall"], r["F1"], r["TP"], r["FP"], r["FN"]] for r in cf],
    )
    _p(
        doc,
        "Non-uniform cached scores still add ~8–10pp over constant/shuffle on the replay track; "
        "constant scores remain near topology single-path magnitude. This section tests necessity, "
        "not a rewrite of Table 2. On stress clones C_21–C_25, RAG lifts F1 from 0.6 to 1.0; "
        "on the main set the RAG margin is small because cues are already typed into events.",
    )

    _h(doc, "5.6 Cost and Latency", level=2)
    _table(
        doc,
        "Table 7. Accuracy–cost sketch (ρ=3000, 20 campaigns)",
        ["System", "F1", "FP", "Time", "Tokens"],
        [
            ["Captain-SinglePath", "0.92", "8", "~94 ms / 20 camps", "0"],
            ["LLM-Trace API cold", "0.96", "4", "~736 s / 20 camps", "~21k/camp"],
            ["Local Qwen2.5-7B cold", "0.90", "10", "~302 s / 20 camps", "local"],
        ],
    )
    _p(
        doc,
        "Per-campaign cold start is tens of seconds—slower than non-LLM baselines, but below "
        "common manual cross-source triage (30–45 min). API accuracy and local cold latency "
        "use separate runs; do not splice warm-cache accuracy with cold latency into one story.",
    )

    _h(doc, "5.7 Chain-Start Ladder and Topology Perturbation", level=2)
    _table(
        doc,
        "Table 5. Chain-start deployment ladder (ρ=3000, 20 campaigns)",
        ["Setting", "Captain F1", "LLM F1", "Chain-start hit"],
        [
            ["GT upper bound", "0.92", "0.96", "oracle"],
            ["T1b auto-infer (deploy)", "0.88", "0.96", "20/20"],
            ["T2 longest-path", "0.74", "0.78", "0/20"],
            ["T1a UEBA 1-hop", "0.33", "0.33", "—"],
        ],
    )
    t1b = list(csv.DictReader(T1B.open(encoding="utf-8-sig")))
    _table(
        doc,
        "Table 8. T1b recovery under deep benign chains (ρ=3000)",
        ["Setting", "Inject_Hops", "Gamma", "Recovery"],
        [[r["Setting"], r["Inject_Hops"], r["Gamma"], r["Recovery_Rate"]] for r in t1b],
    )
    _p(
        doc,
        "T1b keeps LLM F1=0.96 when chain-start hits 20/20 on the synthetic topology, but "
        "injecting depth-8/12 benign concurrent_session chains drops recovery to 0/20 under "
        "default weights; raising the action-prior weight restores 20/20. Synthetic 20/20 "
        "must not be sold as production robustness. Vocabulary rename and node-ID blinding "
        "checks (omitted for space) show dependence on action aliases/RAG bridging rather "
        "than hardcoded suffixes.",
    )

    _h(doc, "5.8 External Validity: DARPA Slice and Same-Layer Capture", level=2)
    _p(
        doc,
        "On a DARPA TC syscall slice (ρ=1000), F1_LLM≈0.057: an applicability boundary for "
        "graphs without business semantics, not an in-domain failure.",
    )
    pilot = list(csv.DictReader(PILOT.open(encoding="utf-8-sig")))
    _table(
        doc,
        "Table 9. Same-layer real-capture pilot (n=3; pruned e2e primary; unpruned mandatory)",
        ["Pilot", "F1_Captain", "F1_LLM_e2e", "F1_unpruned", "F1_waypoint"],
        [
            [
                r["Pilot"],
                r["F1_Captain"],
                r["F1_LLM_e2e"],
                r["F1_LLM_e2e_unpruned"],
                r["F1_LLM_waypoint"],
            ]
            for r in pilot
        ],
    )
    _p(
        doc,
        "Unpruned e2e F1∈{0.0,0.5}; pruned e2e=1.0; simplified Captain≈0.006–0.025. "
        "Declarative hub-bypass suppression is an explicit practice component disclosed in "
        "the threat model, not a hidden data hack. n=3 is an engineering pilot for protocol "
        "transfer; it does not replace the synthetic headline.",
    )

    _h(doc, "5.9 Local Deployment Sensitivity", level=2)
    _p(
        doc,
        "Replacing the API backend with local Qwen2.5-7B-Instruct (vLLM, cold semantic cache) "
        "yields F1=0.90 (−6pp) with shorter cold wall-clock (~302s vs ~736s for 20 campaigns). "
        "We interpret this as a compliance/localization trade-off (on-prem triage) rather than "
        "an equivalent substitute for V4-Flash.",
    )

    _h(doc, "6 Discussion and Limitations")
    _p(
        doc,
        "Value decomposes into three layers: (i) single-path constraints make closures "
        "reviewable; (ii) non-uniform semantics add ~4–8pp under protocol-aligned single-path "
        "controls; (iii) gains concentrate on campaigns where topology baselines already fail, "
        "with possible local regressions (C_03). In-repo baselines are paradigm foils only.",
    )
    _p(
        doc,
        "Limitations. Headlines remain synthetic; real capture is n=3 and pruned perfect scores "
        "must not be generalized to enterprise SOC. Unpruned e2e can hit 0, so bypass suppression "
        "belongs in the threat model. We do not claim multi-path APT coverage or natural-person "
        "attribution. Co-adaptation between synthetic generators and prompts is a residual risk "
        "despite rename/blinding/perturbation checks.",
    )

    _h(doc, "7 Conclusion")
    _p(
        doc,
        "For ISPEC Practice and Experience, we deliver a reproducible application-layer "
        "single-path attribution evidence chain: primary F1=0.96 with conditional gains and "
        "regressions; semantic counterfactuals; chain-start ladder and deep-benign failure modes; "
        "DARPA out-of-scope control; same-layer capture with unpruned lower bounds; and a local "
        "7B accuracy–compliance trade-off. The audit artifact changes from subgraph browsing to "
        "account/session path attribution—not employee naming. Future work: larger de-identified "
        "enterprise logs, multi-path recall, and productizing bypass suppression with chain-start priors.",
    )

    _h(doc, "Acknowledgments / Ethics")
    _p(
        doc,
        "Double-blind: author identities omitted. Experiments use synthetic logs and an "
        "isolated capture range; no production personal data. Generated queries should execute "
        "in read-only sandboxes with row limits.",
    )

    _h(doc, "References")
    refs = [
        "[1] Rose et al. NIST SP 800-207 Zero Trust Architecture, 2020.",
        "[2] Zeng et al. WATSON: Abstracting Behaviors from Audit Logs via Aggregation of Contextual Semantics. NDSS, 2021.",
        "[3] Related Captain-style provenance detection / reverse closure literature (simplified in-repo foil).",
        "[4] Surveys on LLMs for cybersecurity analysis.",
        "[5][6] Text-to-SQL foundations for NL→query compilation.",
        "[7] RAG for grounding LLMs with external knowledge.",
        "[8][9] SIEM limits under LotL / living-off-the-land techniques.",
        "[10] DARPA Transparent Computing program data (syscall-level negative control).",
        "[11]–[30] CamFlow, HOLMES, POIROT, Kairos, ProvDetector, StreamSpot, ThreaTrace, ShadeWatcher, NoDoze, RapSheet, LogGPT, SAQL, and recent ISPEC GPT/IDS practice papers—full bibliographic entries in the anonymous camera-ready package.",
    ]
    for ref in refs:
        _p(doc, ref, size=9)

    _h(doc, "Appendix A: Reproducibility Map (Selected)")
    _table(
        doc,
        "Table A1. Table→artifact map (selected)",
        ["Paper table", "CSV / script", "Role"],
        [
            ["Table 2", "4.3/results_431.csv; run_43_exp.py", "Primary GT F1=0.96"],
            ["Table 3", "results_per_campaign_gain_boundary.csv", "Gain/regression samples"],
            ["Table 4", "results_three_level_ablation.csv + Table 2/6", "Protocol-aligned ablation"],
            ["Table 6", "results_counterfactual_semantic.csv", "Score necessity"],
            ["Table 8", "results_t1b_topology_perturb.csv", "Chain-start fragility"],
            ["Table 9", "pilot/results/results_pilot.csv", "Real-capture bounds"],
        ],
    )

    doc.save(str(OUT))
    print("WROTE", OUT)


if __name__ == "__main__":
    build()
