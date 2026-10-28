# -*- coding: utf-8 -*-
"""ISPEC 2026 EN v25: floor>=8 edits (rename, Delta F1, pilot demotion, single primary)."""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "LLM_Trace_ISPEC2026_Paper_v25_EN.docx"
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


def boot_ci(deltas, n_boot=10000, seed=42):
    rng = random.Random(seed)
    n = len(deltas)
    boots = []
    for _ in range(n_boot):
        s = [deltas[rng.randrange(n)] for __ in range(n)]
        boots.append(sum(s) / n)
    boots.sort()
    return sum(deltas) / n, boots[249], boots[9749]


def build():
    cf = list(csv.DictReader((ROOT / "4.3" / "results_counterfactual_semantic.csv").open(encoding="utf-8-sig")))
    t1b = list(csv.DictReader((ROOT / "4.3" / "results_t1b_topology_perturb.csv").open(encoding="utf-8-sig")))
    gain_all = list(
        csv.DictReader((ROOT / "4.3" / "results_per_campaign_gain_boundary.csv").open(encoding="utf-8-sig"))
    )
    gain = [r for r in gain_all if r["Campaign"] in {"C_00", "C_01", "C_02", "C_03", "C_04", "C_08"}]
    deltas = [float(r["Delta_F1"]) for r in gain_all]
    mean_d, lo, hi = boot_ci(deltas)
    w = sum(1 for d in deltas if d > 0)
    t_ = sum(1 for d in deltas if d == 0)
    l = sum(1 for d in deltas if d < 0)
    pilot = list(
        csv.DictReader(
            (ROOT / "4.6 reality data" / "pilot" / "results" / "results_pilot.csv").open(encoding="utf-8-sig")
        )
    )

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(15.5), Cm(23.5)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run(
        "LLM-Trace: Fair Single-Path Provenance Triage for Offline Zero-Trust "
        "Tier-2/3 Compliance — A Practice-and-Experience Evaluation Package"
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
        "subgraphs that analysts cannot review. We release LLM-Trace as a reproducible "
        "Practice-and-Experience offline triage package on application-layer provenance: "
        "RAG-grounded retrieval, reverse-closure candidates, MLE single-path extraction, and "
        "an optional LLM soft-scoring layer. Primary result under a fair same-graph "
        "single-path protocol (20 synthetic campaigns, ρ=3000): non-LLM L2-SP already reaches "
        "F1=0.92 (L2-SP-Rule 0.90), producing a reviewable account/session path without "
        "multi-edge FP explosion. An optional LLM scoring layer can raise the same-protocol "
        "primary to F1=0.96 (ΔF1=+0.04), but campaign credit is concentrated (W/T/L=4/15/1; "
        "C_03 regresses; bootstrap 95% CI on mean campaign Δ includes 0)—we therefore treat "
        "LLM scores as a measured optional increment, not the system headline. Deployment "
        "bounds: chain-start ladder, deep-benign T1b collapse (20/20→0/20), DARPA syscall "
        "negative control (F1≈0.057), same-layer capture case study n=3 with unpruned e2e "
        "F1∈{0.0,0.5} as the only main-text capture numbers, and local 7B F1=0.90. "
        "Contribution: an evaluable PE protocol and failure-mode package—not a bake-off "
        "against official commercial/academic binaries.",
    )
    p(
        doc,
        "Keywords: Zero Trust · compliance auditing · provenance graph · single-path attribution · practice and experience",
        size=10,
    )

    h(doc, "1 Introduction")
    p(
        doc,
        "We study offline Tier-2/3 compliance triage on application-layer logs with business "
        "semantics (accounts, approvals, command objects), distinct from syscall provenance "
        "such as DARPA Transparent Computing [10]. Wide-window abstractions [2] and reverse "
        "closures [3] can explode hub false positives; unconstrained LLM queries may be "
        "non-executable [4–6]. Analysts need a reviewable account/session attack path, not "
        "another opaque subgraph.",
    )
    p(
        doc,
        "LLM-Trace closes a practical loop: RAG injection [7], reverse-BFS candidates, "
        "Dijkstra MLE single path from chain-start to alert, and optional batched LLM soft "
        "scores. Text-to-SPL is auxiliary only (Appendix B). Contributions: (1) a fair "
        "same-graph single-path PE protocol whose primary non-LLM control is L2-SP F1=0.92, "
        "with optional LLM scoring reported as a conditional increment (Table 2 absolute "
        "0.96; Δ=+0.04; regression disclosed); (2) a chain-start deployment ladder with "
        "explicit deep-benign failure; (3) external bounds via DARPA negative control, an "
        "n=3 same-layer case study reporting only unpruned lower bounds in the main text, "
        "and local 7B sensitivity.",
    )

    h(doc, "2 Related Work")
    p(
        doc,
        "Syscall provenance detectors (HOLMES, POIROT, Kairos, reverse-closure style systems, "
        "UNICORN, etc.) [3,12–16,18,26] emphasize subgraphs or trained models. Session-window "
        "abstraction [2] and alert triage [20,21] reduce fatigue but not NL-driven compliance "
        "joins. LLM-for-security surveys and ISPEC practice papers [4,28–30] motivate LLM "
        "assistance; Text-to-SQL/SAQL [5,6,24] motivate compilable queries. We treat multi-edge "
        "closure as a reviewability foil and replace GNN training with zero-shot scoring on a "
        "small candidate set for offline ZT triage practice.",
    )

    h(doc, "3 Method")
    p(
        doc,
        "Threat model. LotL lateral movement via bastion/DB [9] plus concurrent-session/proxy "
        "bypasses that raise hub degree. Defenders have heterogeneous logs and UEBA/DLP alerts "
        "[25] but no unified query language. A disclosed declarative session/proxy alignment "
        "rule can suppress known bypass hubs; the capture case study reports e2e with and "
        "without that rule and does not treat rule-on scores as the primary external claim.",
    )
    p(
        doc,
        "Pipeline. Intent+RAG (BM25+vector Top-5) → provenance graph G → reverse BFS closure "
        "from alert a → I_causal (Δt≤3600s, weak entity overlap) → batched LLM scores p(e) → "
        "weights w(e)=-log(max(1-p(e),ε)) → Dijkstra path v_start→a. Chain-start ladder: T1a "
        "1-hop; T1b depth/hub/prior argmax (fixed weights); T2 longest-path; GT v1 as evaluation "
        "upper bound. Fair non-LLM controls on the same I_causal graph: hub-penalty shortest "
        "path (L2-SP) and event-type prior path (L2-SP-Rule). LLM scoring is an optional layer "
        "on top of that protocol.",
    )

    h(doc, "4 Experimental Setup")
    p(
        doc,
        "Synthetic main set C_00–C_19 (SEED=42), ρ=3000, five GT attack edges per campaign; "
        "stress clones C_21–C_25. Primary backend: DeepSeek V4-Flash API, temperature=0.0, "
        "τ=0.85, batch≤20. Local supplement: Qwen2.5-7B-Instruct (vLLM, RTX 4090). Multi-edge "
        "closure/session-window foils in Table 1 are simplified in-repo paradigms for "
        "reviewability contrast—not official binaries and not fair single-path F1 peers. "
        "Primary protocol headline: Table 2 L2-SP F1=0.92 on GT-start; LLM absolute F1=0.96 "
        "is reported as an optional scored variant with ΔF1, not as a stand-alone SOTA claim. "
        "Table 5 is an offline counterfactual track only (not a second primary).",
    )

    h(doc, "5 Results")
    h(doc, "5.1 Reviewability Foil vs Fair Single-Path", level=2)
    table(
        doc,
        "Table 1. Multi-edge reviewability foil (not comparable to Table 2 F1; ρ=3000)",
        ["Paradigm (simplified in-repo)", "F1", "FP", "FN"],
        [
            ["Alert-only foil", "0.000", "2", "100"],
            ["Session-window foil", "0.004", "50000", "0"],
            ["Reverse-closure foil", "0.059", "3168", "0"],
        ],
    )
    table(
        doc,
        "Table 2. Fair same-graph single-path comparison (GT chain-start) — PRIMARY protocol table",
        ["System", "LLM", "F1", "FP", "FN", "ΔF1 vs L2-SP"],
        [
            ["L2-SP-Rule (event-type prior)", "No", "0.90", "10", "10", "−0.02"],
            ["L2-SP (hub-penalty SP) [protocol baseline]", "No", "0.92", "8", "8", "0.00"],
            ["LLM-Trace scored SP [optional layer]", "Yes", "0.96", "4", "4", "+0.04"],
        ],
    )
    p(
        doc,
        "Primary protocol claim: L2-SP already yields a reviewable single path at F1=0.92 on "
        "the same I_causal graph. The optional LLM scoring layer reaches absolute F1=0.96 "
        "(ΔF1=+0.04 vs L2-SP; +0.06 vs L2-SP-Rule) with concentrated, non-uniform campaign "
        "credit (Section 5.2). Table 1 only motivates why multi-edge closures are unreviewable.",
    )

    h(doc, "5.2 Protocol-Aligned Ablation and Conditional Gains", level=2)
    table(
        doc,
        "Table 3. Ablation with matched output protocols (semantic credit = L2-SP → L3)",
        ["Level", "Protocol", "F1", "FP"],
        [
            ["L1", "Multi-edge reverse-closure foil", "0.059", "3168"],
            ["L2", "Multi-edge + I_causal", "0.059", "3168"],
            ["L2-SP", "Single-path hub penalty (=Table 2)", "0.92", "8"],
            ["L2-SP-const", "Single-path constant scores", "0.90", "10"],
            ["L3", "Single-path non-uniform LLM scores (=Table 2)", "0.96", "4"],
        ],
    )
    table(
        doc,
        "Table 4. Per-campaign gain/regression vs L2-SP (selected; full n=20 in artifact)",
        ["Campaign", "L2-SP_F1", "LLM_F1", "ΔF1"],
        [[r["Campaign"], r["Captain_F1"], r["LLM_F1"], r["Delta_F1"]] for r in gain],
    )
    p(
        doc,
        f"Topology single-path already yields ~0.90–0.92; non-uniform scores supply the "
        f"remaining increment. Over all 20 campaigns vs L2-SP: W/T/L={w}/{t_}/{l}; "
        f"mean campaign ΔF1={mean_d:.2f} with bootstrap 95% CI [{lo:.2f}, {hi:.2f}] "
        f"(SEED=42, 10k resamples). Gains concentrate on C_00/01/02/04; C_03 regresses "
        f"(1.0→0.6). Aggregate primary remains Table 2 micro F1=0.96 (Δ=+0.04).",
    )

    h(doc, "5.3 Offline Score Counterfactuals and RAG Stress", level=2)
    table(
        doc,
        "Table 5. Offline semantic-score counterfactuals (NOT primary; replay/cache track)",
        ["Mode", "F1", "FP", "FN"],
        [[r["Mode"], r["F1"], r["FP"], r["FN"]] for r in cf],
    )
    p(
        doc,
        "Table 5 supports score necessity under a fixed single-path protocol on a replay "
        "track (original vs constant/shuffle). It does not replace Table 2 primary F1=0.96. "
        "On stress clones C_21–C_25, RAG lifts F1 from 0.6 to 1.0.",
    )

    h(doc, "5.4 Chain-Start Ladder and Deep-Benign Perturbation", level=2)
    table(
        doc,
        "Table 6. Chain-start deployment ladder",
        ["Setting", "L2-SP F1", "LLM F1", "Hit"],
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

    h(doc, "5.5 External Bounds, Capture Case Study, and Local 7B", level=2)
    p(
        doc,
        "DARPA TC syscall slice: F1≈0.057 [10], an out-of-scope negative control without "
        "business semantics—not a failed in-domain deployment.",
    )
    table(
        doc,
        "Table 8. Same-layer capture CASE STUDY (n=3; unpruned lower bound only; not generalization)",
        ["Case", "Closure-foil F1", "e2e unpruned F1"],
        [[r["Pilot"], r["F1_Captain"], r["F1_LLM_e2e_unpruned"]] for r in pilot],
    )
    p(
        doc,
        "We do not claim production or generalizable F1 from n=3. Main-text capture numbers "
        "are unpruned e2e F1∈{0.0,0.5} only. A disclosed declarative hub-bypass rule can "
        "raise the same cases to pruned e2e=1.0; that rule-on sensitivity is deferred to "
        "Appendix C so it cannot be mistaken for the external headline. Closure-foil F1 on "
        "the same captures remains ≪0.03 (reviewability pressure, not a named-system bake-off). "
        "Local Qwen2.5-7B cold run: F1=0.90 (−6pp vs API scored variant) with ~302s vs ~736s "
        "API cold wall-clock for 20 campaigns—an on-prem triage trade-off, not an equivalent backend.",
    )

    h(doc, "6 Discussion and Limitations")
    p(
        doc,
        "Practice value: a fair single-path triage protocol whose non-LLM baseline is already "
        "strong (L2-SP F1=0.92), plus optional LLM scoring with measured, concentrated credit "
        "(ΔF1=+0.04; CI on mean campaign Δ includes 0; C_03 regression) and explicit deployment "
        "failure modes (Tables 6–8). Limitations: synthetic protocol headlines; n=3 capture "
        "case study (no enterprise-scale claim); simplified foils; no multi-path APT coverage; "
        "residual generator–prompt co-adaptation risk despite rename/blinding/perturbation checks.",
    )

    h(doc, "7 Conclusion")
    p(
        doc,
        "LLM-Trace is a reproducible ISPEC Practice-and-Experience package for offline Zero "
        "Trust Tier-2/3 path attribution: fair same-graph single-path evaluation with protocol "
        "baseline L2-SP F1=0.92, optional scored variant F1=0.96 (Δ=+0.04, conditional), "
        "chain-start sensitivity, external negative/unpruned lower bounds, and local 7B "
        "trade-offs. Future work: larger de-identified enterprise captures and multi-path recall.",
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
        "Table A1. Table→artifact map and run knobs",
        ["Table", "Artifact", "Role"],
        [
            ["2", "4.3/results_431.csv; 4.3/results_captain_singlepath.csv (L2-SP artifact name)", "Protocol table"],
            ["3", "4.3/results_three_level_ablation.csv", "Protocol alignment"],
            ["4", "4.3/results_per_campaign_gain_boundary.csv", "Gain/regression vs L2-SP"],
            ["5", "4.3/results_counterfactual_semantic.csv", "Counterfactual only"],
            ["6", "4.3/results_chain_start_*.csv", "Chain-start ladder"],
            ["7", "4.3/results_t1b_topology_perturb.csv", "Deep-benign fragility"],
            ["8", "pilot/results/results_pilot.csv (unpruned cols)", "Case-study unpruned"],
            ["C", "same CSV pruned cols F1_LLM_e2e", "Rule-on sensitivity only"],
        ],
    )
    p(
        doc,
        "Knobs: SEED=42; ρ=3000; τ=0.85; temperature=0.0; batch≤20; DeepSeek V4-Flash API; "
        "Qwen2.5-7B-Instruct via vLLM. Prompt/score cache paths and eval entrypoints live under "
        "4.3/ and pilot/scripts/. Foil paradigms are in-repo simplifications; filename tokens "
        "such as captain_singlepath denote the L2-SP artifact, not an official binary comparison.",
    )

    h(doc, "Appendix B: Auxiliary Text-to-SPL")
    p(
        doc,
        "On a self-built 500-query compliance set, a RAG-backed Text-to-SPL template layer "
        "improves hard-join executability relative to schema-only prompts. This front-end is "
        "auxiliary engineering context only and is never used in attack-edge F1 headlines.",
    )

    h(doc, "Appendix C: Rule-on Capture Sensitivity (Not Main-Text Headline)")
    table(
        doc,
        "Table C1. Same n=3 cases under disclosed hub-bypass suppression (sensitivity only)",
        ["Case", "e2e unpruned", "e2e pruned (rule-on)"],
        [[r["Pilot"], r["F1_LLM_e2e_unpruned"], r["F1_LLM_e2e"]] for r in pilot],
    )
    p(
        doc,
        "Pruned=1.0 requires the disclosed declarative session/proxy alignment rule. It is "
        "excluded from Table 8 so external bounds remain the unpruned lower bound.",
    )

    doc.save(str(OUT))
    print("WROTE", OUT)
    print(f"WTL {w}/{t_}/{l} meanΔ={mean_d:.2f} CI[{lo:.2f},{hi:.2f}]")


if __name__ == "__main__":
    build()
