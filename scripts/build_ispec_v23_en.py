# -*- coding: utf-8 -*-
"""ISPEC 2026 EN v23: full refs, retitled, ordered tables, less defensive prose."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "LLM_Trace_ISPEC2026_Paper_v23_EN.docx"
REFS = json.loads((ROOT / "references" / "ei_references_curated.json").read_text(encoding="utf-8"))
KIND = {"C": "[C]", "J": "[J]", "S": "[S]", "R": "[R]", "EB": "[EB]"}


def fmt(ref: dict) -> str:
    auth = ", ".join(ref["authors"])
    tag = KIND.get(ref.get("kind", "C"), "[C]")
    body = f"[{ref['id']}] {auth}. {ref['title']}{tag}. {ref['venue']}, {ref['year']}."
    if ref.get("doi"):
        body += f" DOI:{ref['doi']}"
    elif ref.get("url"):
        body += f" {ref['url']}"
    return body


def p(doc, text, bold=False, size=10.5, align=None):
    para = doc.add_paragraph()
    if align is not None:
        para.alignment = align
    run = para.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    return para


def h(doc, text, level=1):
    return doc.add_heading(text, level=level)


def table(doc, caption, headers, rows):
    p(doc, caption, bold=True, size=10)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, x in enumerate(headers):
        t.rows[0].cells[j].text = str(x)
    for i, row in enumerate(rows, 1):
        for j, v in enumerate(row):
            t.rows[i].cells[j].text = str(v)
    doc.add_paragraph()


def build():
    cf = list(csv.DictReader((ROOT / "4.3" / "results_counterfactual_semantic.csv").open(encoding="utf-8-sig")))
    t1b = list(csv.DictReader((ROOT / "4.3" / "results_t1b_topology_perturb.csv").open(encoding="utf-8-sig")))
    gain = [
        r
        for r in csv.DictReader(
            (ROOT / "4.3" / "results_per_campaign_gain_boundary.csv").open(encoding="utf-8-sig")
        )
        if r["Campaign"] in {"C_00", "C_01", "C_02", "C_03", "C_04", "C_08"}
    ]
    pilot = list(
        csv.DictReader(
            (ROOT / "4.6 reality data" / "pilot" / "results" / "results_pilot.csv").open(
                encoding="utf-8-sig"
            )
        )
    )

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(15.5), Cm(23.5)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run(
        "LLM-Trace: Single-Path Semantic Attribution on Application-Layer Provenance Graphs "
        "for Zero-Trust Tier-2/3 Compliance Auditing"
    )
    r.bold = True
    r.font.size = Pt(14)
    r.font.name = "Times New Roman"
    p(
        doc,
        "Anonymous submission — ISPEC 2026 (Information Security Practice and Experience)",
        size=10,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )

    h(doc, "Abstract")
    p(
        doc,
        "Zero Trust Tier-2/3 audits over bastion/4A/DB logs often yield oversized provenance "
        "subgraphs that analysts cannot review. LLM-Trace attributes a single explainable "
        "attack-edge path at account/session granularity: RAG-grounded retrieval, Captain-style "
        "reverse closure, batched LLM semantic edge scoring, and MLE path extraction. Under a "
        "fair same-graph single-path protocol on a synthetic application-layer benchmark "
        "(20 campaigns, ρ=3000), LLM-Trace reaches F1=0.96 versus 0.92/0.90 for simplified "
        "hub-penalty and rule-prior single-path baselines (+4/+6pp). Protocol-aligned ablations "
        "and offline score counterfactuals show that topology single-path already yields "
        "~0.90–0.92, while non-uniform scores add a further increment; gains concentrate on a "
        "few hard campaigns and one regression is reported. A chain-start deployment ladder, "
        "deep-benign recovery collapse (20/20→0/20), a DARPA syscall negative control (F1≈0.057), "
        "a same-layer real-capture pilot (n=3; unpruned e2e F1∈{0.0,0.5}, pruned=1.0), and a "
        "local 7B trade-off (F1=0.90) bound deployment claims. We contribute a reproducible "
        "Practice-and-Experience evaluation package for offline triage, not a claim against "
        "official WATSON/Captain binaries.",
    )
    p(
        doc,
        "Keywords: Zero Trust · compliance auditing · provenance graph · single-path attribution · large language model",
        size=10,
    )

    h(doc, "1 Introduction")
    p(
        doc,
        "We study offline Tier-2/3 compliance triage on application-layer logs with business "
        "semantics (accounts, approvals, command objects), distinct from syscall provenance "
        "such as DARPA Transparent Computing [10]. Wide-window abstractions [2] and reverse "
        "closures [3] can explode hub false positives; pure LLM queries may be non-executable "
        "[4–6]. Analysts need a reviewable account/session attack path, not another opaque subgraph.",
    )
    p(
        doc,
        "LLM-Trace closes a practical loop: RAG injection [7], optional Text-to-SPL front-end "
        "(auxiliary), reverse-BFS candidates, LLM soft scores, and Dijkstra MLE single path "
        "from chain-start to alert. Contributions: (1) a fair same-graph single-path attribution "
        "protocol with primary F1=0.96 and protocol-aligned semantic credit (+4pp over L2-SP); "
        "(2) a deployment ladder for chain-start with explicit failure under deep benign noise; "
        "(3) external bounds via DARPA negative control, same-layer capture with unpruned lower "
        "bounds, and local 7B sensitivity.",
    )

    h(doc, "2 Related Work")
    p(
        doc,
        "Syscall provenance detectors (HOLMES, POIROT, Kairos, Captain, UNICORN, etc.) "
        "[3,12–16,18,26] emphasize subgraphs or trained models. WATSON [2] abstracts session "
        "behavior. Alert triage systems [20,21] reduce fatigue but not NL-driven compliance "
        "joins. LLM-for-security surveys and ISPEC practice papers [4,28–30] motivate LLM "
        "assistance; Text-to-SQL/SAQL [5,6,24] motivate compilable queries. We reuse reverse "
        "closure as a foil and replace GNN training with zero-shot scoring on a small candidate "
        "set for offline ZT triage practice.",
    )

    h(doc, "3 Method")
    p(
        doc,
        "Threat model. LotL lateral movement via bastion/DB [9] plus concurrent-session/proxy "
        "bypasses that raise hub degree. Defenders have heterogeneous logs and UEBA/DLP alerts "
        "[25] but no unified query language. Declarative session/proxy alignment may suppress "
        "known bypasses; real-capture results report e2e with/without that rule.",
    )
    p(
        doc,
        "Pipeline. Intent+RAG (BM25+vector Top-5) → Text-to-SPL templates (auxiliary) → "
        "provenance graph G → reverse BFS closure from alert a → I_causal (Δt≤3600s, weak "
        "entity overlap) → batched LLM scores p(e) → weights w(e)=-log(max(1-p(e),ε)) → "
        "Dijkstra path v_start→a. Chain-start ladder: T1a 1-hop; T1b depth/hub/prior argmax "
        "(fixed weights); T2 longest-path; GT v1 as evaluation upper bound. Fair non-LLM "
        "controls on the same I_causal graph: hub-penalty shortest path (L2-SP) and event-type "
        "prior path (L2-SP-Rule).",
    )

    h(doc, "4 Experimental Setup")
    p(
        doc,
        "Synthetic main set C_00–C_19 (SEED=42), ρ=3000, five GT attack edges per campaign; "
        "stress clones C_21–C_25. Primary backend: DeepSeek V4-Flash API, temperature=0.0, "
        "τ=0.85, batch≤20. Local supplement: Qwen2.5-7B-Instruct (vLLM, RTX 4090). "
        "SIEM/WATSON/Captain baselines are simplified in-repo reimplementations for paradigm "
        "contrast on the same graph—not official binaries. Headline numbers: Table 2 "
        "(GT F1=0.96) and Table 6 (T1b F1=0.96).",
    )

    h(doc, "5 Results")
    h(doc, "5.1 Auxiliary Retrieval Front-End", level=2)
    p(
        doc,
        "On a self-built 500-query compliance set, Text-to-SPL with RAG reaches 100% executable "
        "success (hard joins improve from 52% schema-only to 100%). This supports retrieval "
        "feasibility but is not used in attack-edge F1 headlines.",
    )

    h(doc, "5.2 Reviewability Foil vs Fair Single-Path", level=2)
    table(
        doc,
        "Table 1. Full-closure foil (not fair F1; ρ=3000)",
        ["System", "F1", "FP", "FN"],
        [
            ["SIEM (simplified)", "0.000", "2", "100"],
            ["WATSON (simplified)", "0.004", "50000", "0"],
            ["Captain closure (simplified)", "0.059", "3168", "0"],
            ["LLM-Trace single path", "0.960", "4", "4"],
        ],
    )
    table(
        doc,
        "Table 2. Fair single-path comparison (GT chain-start) — primary result",
        ["System", "LLM", "F1", "FP", "FN"],
        [
            ["Captain-SinglePath-Rule", "No", "0.90", "10", "10"],
            ["Captain-SinglePath (L2-SP)", "No", "0.92", "8", "8"],
            ["LLM-Trace (L3)", "Yes", "0.96", "4", "4"],
        ],
    )
    p(doc, "Same-graph relative gains are +4/+6pp. Table 1 only shows why closures are unreviewable.")

    h(doc, "5.3 Protocol-Aligned Ablation and Conditional Gains", level=2)
    table(
        doc,
        "Table 3. Ablation with matched output protocols",
        ["Level", "Protocol", "F1", "FP"],
        [
            ["L1", "Multi-edge closure", "0.059", "3168"],
            ["L2", "Multi-edge + I_causal", "0.059", "3168"],
            ["L2-SP", "Single-path hub penalty (=Table 2)", "0.92", "8"],
            ["L2-SP-const", "Single-path constant scores (=Table 5)", "0.90", "10"],
            ["L3", "Single-path non-uniform LLM scores", "0.96", "4"],
        ],
    )
    table(
        doc,
        "Table 4. Gain/regression samples (replay track)",
        ["Campaign", "Captain_F1", "LLM_F1", "Delta"],
        [[r["Campaign"], r["Captain_F1"], r["LLM_F1"], r["Delta_F1"]] for r in gain],
    )
    p(
        doc,
        "Semantic credit is L2-SP/L2-SP-const→L3. Gains concentrate on C_00/01/02/04; "
        "C_03 regresses (1.0→0.6). Primary aggregate remains Table 2 (0.96).",
    )

    h(doc, "5.4 Semantic Counterfactuals and RAG Stress", level=2)
    table(
        doc,
        "Table 5. Offline semantic-score counterfactuals",
        ["Mode", "F1", "FP", "FN"],
        [[r["Mode"], r["F1"], r["FP"], r["FN"]] for r in cf],
    )
    p(
        doc,
        "Non-uniform scores still matter after fixing the single-path protocol. "
        "On stress clones C_21–C_25, RAG lifts F1 from 0.6 to 1.0.",
    )

    h(doc, "5.5 Chain-Start Ladder and Deep-Benign Perturbation", level=2)
    table(
        doc,
        "Table 6. Chain-start deployment ladder",
        ["Setting", "Captain F1", "LLM F1", "Hit"],
        [
            ["GT upper bound", "0.92", "0.96", "oracle"],
            ["T1b auto-infer", "0.88", "0.96", "20/20"],
            ["T2 longest-path", "0.74", "0.78", "0/20"],
            ["T1a UEBA 1-hop", "0.33", "0.33", "—"],
        ],
    )
    table(
        doc,
        "Table 7. T1b recovery under deep benign chains",
        ["Setting", "Hops", "Gamma", "Recovery"],
        [[r["Setting"], r["Inject_Hops"], r["Gamma"], r["Recovery_Rate"]] for r in t1b],
    )
    p(
        doc,
        "Default T1b hits 20/20 on the synthetic topology but collapses to 0/20 under "
        "depth-8/12 benign chains; increasing the action-prior weight restores recovery. "
        "Synthetic hit rate is not a production guarantee.",
    )

    h(doc, "5.6 External Validity and Local Deployment", level=2)
    p(doc, "DARPA TC syscall slice: F1≈0.057 [10], marking an out-of-scope domain without business semantics.")
    table(
        doc,
        "Table 8. Same-layer real-capture pilot (n=3)",
        ["Pilot", "F1_Captain", "F1_e2e_pruned", "F1_e2e_unpruned"],
        [
            [r["Pilot"], r["F1_Captain"], r["F1_LLM_e2e"], r["F1_LLM_e2e_unpruned"]]
            for r in pilot
        ],
    )
    p(
        doc,
        "Unpruned e2e F1∈{0.0,0.5}; pruned=1.0 after disclosed declarative hub-bypass "
        "suppression. Local Qwen2.5-7B cold run: F1=0.90 (−6pp) with ~302s vs ~736s API cold "
        "wall-clock for 20 campaigns—an on-prem triage trade-off, not an equivalent backend.",
    )

    h(doc, "6 Discussion and Limitations")
    p(
        doc,
        "The practice value is reviewable single-path attribution with measured semantic "
        "increment and explicit deployment failure modes. Limitations: synthetic headlines; "
        "n=3 capture; simplified baselines; no multi-path APT coverage; residual "
        "generator–prompt co-adaptation risk despite rename/blinding/perturbation checks.",
    )

    h(doc, "7 Conclusion")
    p(
        doc,
        "LLM-Trace provides a reproducible ISPEC Practice-and-Experience package for offline "
        "Zero Trust Tier-2/3 path attribution: fair single-path F1=0.96 with protocol-aligned "
        "semantic credit, chain-start sensitivity, external bounds, and local 7B trade-offs. "
        "Future work: larger de-identified enterprise logs and multi-path recall.",
    )

    h(doc, "Ethics Statement")
    p(
        doc,
        "Double-blind anonymous submission. Experiments use synthetic logs and an isolated "
        "capture range; no production personal data. Generated queries should run in read-only sandboxes.",
    )

    h(doc, "References")
    for ref in sorted(REFS, key=lambda x: x["id"]):
        p(doc, fmt(ref), size=9)

    h(doc, "Appendix A: Reproducibility Map")
    table(
        doc,
        "Table A1. Selected table→artifact map",
        ["Table", "Artifact", "Role"],
        [
            ["2", "4.3/results_431.csv", "Primary GT F1"],
            ["3", "ablation + Tables 2/5", "Protocol alignment"],
            ["4", "results_per_campaign_gain_boundary.csv", "Gain/regression"],
            ["5", "results_counterfactual_semantic.csv", "Score necessity"],
            ["7", "results_t1b_topology_perturb.csv", "Chain-start fragility"],
            ["8", "pilot/results/results_pilot.csv", "Real-capture bounds"],
        ],
    )

    doc.save(str(OUT))
    print("WROTE", OUT)


if __name__ == "__main__":
    build()
