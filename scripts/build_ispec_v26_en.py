# -*- coding: utf-8 -*-
"""ISPEC 2026 EN v26: LLM-centric intent (v24) + honesty presentation (no direction change)."""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "LLM_Trace_ISPEC2026_Paper_v26_EN.docx"
OUT_ALT = ROOT / "LLM_Trace_ISPEC2026_Paper_v26b_EN.docx"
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


def p(doc, text, bold=False, size=11, align=None):
    """Body >=11pt per ISPEC LNCS author instructions."""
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
        "subgraphs that analysts cannot review. LLM-Trace performs single-path semantic "
        "attribution at account/session granularity: RAG-grounded retrieval, reverse-closure "
        "candidates, batched LLM edge scoring, and MLE path extraction. Under a fair "
        "same-graph single-path protocol on a synthetic application-layer benchmark "
        "(20 campaigns, ρ=3000), LLM-Trace reaches primary F1=0.96 (FP/FN=4/4), cutting "
        "errors versus same-graph hub-penalty control L2-SP (F1=0.92, FP/FN=8/8) and "
        "rule-prior L2-SP-Rule (F1=0.90, FP/FN=10/10)—i.e. ΔF1=+0.04/+0.06 with FP+FN "
        "halved relative to L2-SP. Matched ablations and offline score counterfactuals "
        "attribute this residual to non-uniform LLM edge scores; per-campaign gains "
        f"concentrate on hard cases (W/T/L={w}/{t_}/{l}) and one regression (C_03) is "
        "reported. We further bound deployment with a chain-start ladder, deep-benign T1b "
        "collapse (20/20→0/20), a DARPA syscall negative control (F1≈0.057), a same-layer "
        "capture case study (n=3; main-text unpruned e2e F1∈{{0.0,0.5}}), and a local 7B "
        "trade-off (F1=0.90). We contribute a reproducible LLM-based Practice-and-Experience "
        "semantic attribution pipeline with measured scoring-layer credit—not a bake-off "
        "against official commercial/academic binaries.",
    )
    p(
        doc,
        "Keywords: Zero Trust · compliance auditing · provenance graph · semantic attribution · "
        "single-path attribution · large language model",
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
        "LLM-Trace closes this loop with LLM semantic scoring at its core: RAG injection [7], "
        "reverse-BFS candidates, batched LLM soft scores, and Dijkstra MLE single path from "
        "chain-start to alert (Text-to-SPL is auxiliary only; Appendix B). Contributions: "
        "(1) an LLM-driven single-path semantic attribution method with primary Table 2 "
        "F1=0.96 and fair same-graph credit ΔF1=+0.04 over L2-SP (+0.06 over L2-SP-Rule), "
        "plus protocol-aligned ablations and a disclosed regression; (2) a chain-start "
        "deployment ladder with explicit deep-benign failure; (3) external bounds via DARPA "
        "negative control, an n=3 same-layer case study reporting unpruned lower bounds in "
        "the main text, and local 7B sensitivity.",
    )

    h(doc, "2 Related Work")
    p(
        doc,
        "Syscall provenance detectors (HOLMES, POIROT, Kairos, reverse-closure style systems, "
        "UNICORN, etc.) [3,12–16,18,26] emphasize subgraphs or trained models. Session-window "
        "abstraction [2] and alert triage [20,21] reduce fatigue but not NL-driven compliance "
        "joins. LLM-for-security surveys and ISPEC practice papers [4,28–30] motivate LLM "
        "assistance; Text-to-SQL/SAQL [5,6,24] motivate compilable queries. We treat multi-edge "
        "closure as a reviewability foil and use zero-shot LLM scoring on a small candidate "
        "set—rather than GNN training—for offline ZT path attribution practice.",
    )

    h(doc, "3 Method")
    p(
        doc,
        "Threat model. LotL lateral movement via bastion/DB [9] plus concurrent-session/proxy "
        "bypasses that raise hub degree. Defenders have heterogeneous logs and UEBA/DLP alerts "
        "[25] but no unified query language. A disclosed declarative session/proxy alignment "
        "rule can suppress known bypass hubs; the capture case study reports unpruned e2e in "
        "the main text and defers rule-on scores to Appendix C.",
    )
    p(
        doc,
        "Pipeline (LLM scoring is the semantic core). Intent+RAG (BM25+vector Top-5) → "
        "provenance graph G → reverse BFS closure from alert a → I_causal (Δt≤3600s, weak "
        "entity overlap) → batched LLM scores p(e) → weights w(e)=-log(max(1-p(e),ε)) → "
        "Dijkstra path v_start→a. Chain-start ladder: T1a 1-hop; T1b depth/hub/prior argmax "
        "(fixed weights); T2 longest-path; GT v1 as evaluation upper bound. Fair non-LLM "
        "controls on the same I_causal graph measure semantic credit: hub-penalty shortest "
        "path (L2-SP) and event-type prior path (L2-SP-Rule).",
    )

    h(doc, "4 Experimental Setup")
    p(
        doc,
        "Synthetic main set C_00–C_19 (SEED=42), ρ=3000, five GT attack edges per campaign; "
        "stress clones C_21–C_25. Primary backend: DeepSeek V4-Flash API, temperature=0.0, "
        "τ=0.85, batch≤20. Local supplement: Qwen2.5-7B-Instruct (vLLM, RTX 4090). Table 1 "
        "multi-edge foils are simplified in-repo paradigms for reviewability contrast—not "
        "official binaries and not fair single-path F1 peers. Single primary headline: "
        "Table 2 LLM-Trace F1=0.96 with ΔF1 vs L2-SP/L2-SP-Rule. Table 5 is an offline "
        "counterfactual track only (not a second primary).",
    )

    h(doc, "5 Results")
    h(doc, "5.1 Reviewability Foil vs LLM Single-Path Attribution", level=2)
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
        "Table 2. Fair same-graph single-path comparison (GT chain-start) — PRIMARY LLM-Trace result",
        ["System", "LLM", "F1", "FP", "FN", "ΔF1 vs L2-SP"],
        [
            ["L2-SP-Rule (event-type prior)", "No", "0.90", "10", "10", "−0.02"],
            ["L2-SP (hub-penalty SP)", "No", "0.92", "8", "8", "0.00"],
            ["LLM-Trace (scored SP)", "Yes", "0.96", "4", "4", "+0.04"],
        ],
    )
    p(
        doc,
        "Primary result: LLM-Trace F1=0.96 (FP/FN=4/4) on the fair same-graph protocol, "
        "halving residual errors versus L2-SP (FP/FN=8/8; ΔF1=+0.04) and improving on "
        "L2-SP-Rule (ΔF1=+0.06). L2-SP/L2-SP-Rule are controls that quantify LLM semantic "
        "credit; they are not the proposed system. Table 1 only shows why multi-edge "
        "closures are unreviewable.",
    )

    h(doc, "5.2 Why LLM Scores Matter: Ablation and Conditional Gains", level=2)
    table(
        doc,
        "Table 3. Ablation with matched output protocols (semantic credit = L2-SP → LLM-Trace)",
        ["Level", "Protocol", "F1", "FP"],
        [
            ["L1", "Multi-edge reverse-closure foil", "0.059", "3168"],
            ["L2", "Multi-edge + I_causal", "0.059", "3168"],
            ["L2-SP", "Single-path hub penalty (control)", "0.92", "8"],
            ["L2-SP-const", "Single-path constant scores", "0.90", "10"],
            ["L3", "Single-path non-uniform LLM scores (=Table 2)", "0.96", "4"],
        ],
    )
    table(
        doc,
        "Table 4. Per-campaign LLM gain/regression vs L2-SP (selected; full n=20 in artifact)",
        ["Campaign", "L2-SP_F1", "LLM_F1", "ΔF1"],
        [[r["Campaign"], r["Captain_F1"], r["LLM_F1"], r["Delta_F1"]] for r in gain],
    )
    p(
        doc,
        f"Matched ablations attribute LLM-Trace's residual over controls to non-uniform "
        f"LLM scores (L2-SP/L2-SP-const → L3): hard campaigns C_00/01/02/04 gain +0.4 F1 "
        f"each, while C_03 regresses (1.0→0.6). Over 20 campaigns vs L2-SP: "
        f"W/T/L={w}/{t_}/{l}; mean campaign ΔF1={mean_d:.2f}, bootstrap 95% CI "
        f"[{lo:.2f}, {hi:.2f}] (SEED=42, 10k). Aggregate primary remains Table 2 "
        f"micro F1=0.96 with FP/FN halved vs L2-SP. The CI including zero marks "
        f"concentrated hard-case credit—the PE characterization of when LLM scoring helps.",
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
        "Holding the single-path protocol fixed, mutating cached LLM scores (original / "
        "constant / shuffle) changes F1, supporting that non-uniform semantic scores—not "
        "path extraction alone—drive the replay-track lift. Table 5 does not replace "
        "Table 2 primary F1=0.96. On stress clones C_21–C_25, RAG lifts F1 from 0.6 to 1.0.",
    )

    h(doc, "5.4 Chain-Start Ladder and Deep-Benign Perturbation", level=2)
    table(
        doc,
        "Table 6. Chain-start deployment ladder (LLM-Trace vs L2-SP control)",
        ["Setting", "L2-SP F1", "LLM-Trace F1", "Hit"],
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
        "With LLM-Trace scoring, T1b hits 20/20 on the synthetic topology but collapses to "
        "0/20 under depth-8/12 benign chains; increasing the action-prior weight restores "
        "recovery. Synthetic hit rate is not a production guarantee.",
    )

    h(doc, "5.5 External Bounds, Capture Case Study, and Local 7B", level=2)
    p(
        doc,
        "DARPA TC syscall slice: F1≈0.057 [10], an out-of-scope negative control without "
        "application-layer business semantics.",
    )
    table(
        doc,
        "Table 8. Same-layer capture CASE STUDY (n=3; unpruned lower bound only; not generalization)",
        ["Case", "Closure-foil F1", "LLM-Trace e2e unpruned F1"],
        [[r["Pilot"], r["F1_Captain"], r["F1_LLM_e2e_unpruned"]] for r in pilot],
    )
    p(
        doc,
        "We do not claim production or generalizable F1 from n=3. Main-text capture numbers "
        "are unpruned e2e F1∈{0.0,0.5} only. Rule-on pruned e2e=1.0 under a disclosed "
        "hub-bypass suppression rule is deferred to Appendix C. Local Qwen2.5-7B cold run: "
        "LLM-Trace F1=0.90 (−6pp vs API) with ~302s vs ~736s API cold wall-clock for 20 "
        "campaigns—an on-prem triage trade-off, not an equivalent backend.",
    )

    h(doc, "6 Discussion and Limitations")
    p(
        doc,
        "LLM-Trace's practice value is LLM-based single-path semantic attribution with a "
        "fair measurement of scoring-layer credit (Table 2 ΔF1=+0.04 over L2-SP), conditional "
        "per-campaign behavior including regression, and explicit deployment failure modes "
        "(Tables 6–8). Limitations: synthetic primary headlines; n=3 capture case study; "
        "simplified foils; no multi-path APT coverage; residual generator–prompt co-adaptation "
        "risk despite rename/blinding/perturbation checks. Disclosing a campaign-Δ CI that "
        "includes zero clarifies that semantic credit is concentrated on hard cases rather "
        "than uniformly large—consistent with a Practice-and-Experience contribution.",
    )

    h(doc, "7 Conclusion")
    p(
        doc,
        "LLM-Trace provides a reproducible LLM-centric ISPEC Practice-and-Experience pipeline "
        "for offline Zero Trust Tier-2/3 path attribution: primary same-graph F1=0.96 with "
        "measured semantic credit over strong single-path controls, chain-start sensitivity, "
        "external negative/unpruned lower bounds, and local 7B trade-offs. Future work: larger "
        "de-identified enterprise captures and multi-path recall.",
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
            ["2", "4.3/results_431.csv; 4.3/results_captain_singlepath*.csv (L2-SP control files)", "PRIMARY LLM-Trace F1"],
            ["3", "4.3/results_three_level_ablation.csv", "LLM score ablation"],
            ["4", "4.3/results_per_campaign_gain_boundary.csv", "Per-campaign LLM Δ"],
            ["5", "4.3/results_counterfactual_semantic.csv", "Score counterfactual only"],
            ["6", "4.3/results_chain_start_*.csv", "Chain-start ladder"],
            ["7", "4.3/results_t1b_topology_perturb.csv", "Deep-benign fragility"],
            ["8", "pilot/results/results_pilot.csv (unpruned)", "Case-study unpruned"],
            ["C", "same CSV F1_LLM_e2e pruned cols", "Rule-on sensitivity only"],
        ],
    )
    p(
        doc,
        "Knobs: SEED=42; ρ=3000; τ=0.85; temperature=0.0; batch≤20; DeepSeek V4-Flash API; "
        "Qwen2.5-7B-Instruct via vLLM. Filename tokens such as captain_singlepath denote the "
        "L2-SP control artifact path, not an official binary comparison.",
    )

    h(doc, "Appendix B: Auxiliary Text-to-SPL")
    p(
        doc,
        "On a self-built 500-query compliance set, a RAG-backed Text-to-SPL template layer "
        "improves hard-join executability relative to schema-only prompts. It is auxiliary "
        "and never enters attack-edge F1 headlines.",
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
        "Pruned=1.0 requires the disclosed declarative session/proxy alignment rule and is "
        "excluded from Table 8 so external bounds remain the unpruned lower bound.",
    )

    try:
        doc.save(str(OUT))
        print("WROTE", OUT)
    except PermissionError:
        doc.save(str(OUT_ALT))
        print("WROTE_ALT (v26 locked)", OUT_ALT)
    print(f"WTL {w}/{t_}/{l} meanΔ={mean_d:.2f} CI[{lo:.2f},{hi:.2f}]")
    import subprocess
    import sys

    zh = ROOT / "scripts" / "build_ispec_v26_zh_backup.py"
    subprocess.check_call([sys.executable, str(zh)], cwd=str(ROOT))


if __name__ == "__main__":
    build()
