# -*- coding: utf-8 -*-
"""Generate ISPEC 2026 English double-blind docx from v11 structure."""
import importlib.util
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
spec = importlib.util.spec_from_file_location("b11", os.path.join(ROOT, "scripts", "build_ei_v11.py"))
b11 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b11)

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = os.path.join(ROOT, "LLM_Trace_ISPEC2026_Paper_v11_EN.docx")
_p = b11._p
_px = b11._px
_fig = b11._fig
_table = b11._table_from_data
_load_refs = b11._load_refs
_format_ei = b11._format_ei


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.5)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run("LLM-Trace: A Security Semantic Compilation Prototype for ZTA Tier-2/3 Compliance Auditing")
    tr.bold, tr.font.size = True, Pt(14)
    _p(doc, "(Anonymous submission — ISPEC 2026, Xi'an)", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()

    _p(doc, "Abstract", bold=True)
    _px(doc, [
        ("Zero Trust Architecture mandates continuous verification and post-incident auditing of privileged access", [1]),
        (". Tier-2/3 compliance analysts work over application-layer logs (bastion, 4A, DB audit) rather than syscall provenance. Prior graph approaches suffer from hub false-positive explosion or non-executable NL queries. We present LLM-Trace, a reproducible audit prototype: RAG-injected compliance constraints, Text-to-SPL compilation, Captain-style backward closure, and LLM semantic MLE single-path pruning for offline analyst triage—not an online IDS replacement."),
    ])
    _px(doc, [
        ("On a synthetic application-layer benchmark (20 campaigns, ρ=3000), a self-built 500-query compliance set reaches 100% executable success rate. Under GT chain-start, fair single-path comparison yields Captain-SinglePath F1=0.92 vs. LLM-Trace F1=0.96. Under the same heuristic chain-start, full-API LLM-Trace F1=0.78 still exceeds Captain-SinglePath F1=0.74. A DARPA syscall slice (F1≈0.057) delineates applicability to semantically rich application logs."),
    ])
    _p(doc, "Keywords: Zero Trust; compliance auditing; Text-to-SPL; provenance graph; large language model")

    doc.add_heading("1 Introduction", level=1)
    _px(doc, [
        ("We target application-layer logs for ZTA Tier-2/3 auditing—distinct from DARPA Transparent Computing syscall graphs", [10]),
        (". Analysts manually craft cross-source SPL/SQL joins; LotL attacks defeat static SIEM rules", [8, 9]),
        (". We unify RAG compliance injection", [7]),
        (", Text-to-SPL, and provenance pruning into a four-stage practice-oriented pipeline."),
    ])
    _p(doc, "Contributions: (1) Text-to-SPL compilation on a self-built 500-query compliance set (ESR=100%). (2) Fair single-path comparison at GT chain-start: F1 0.92→0.96; heuristic chain-start: 0.74→0.78. (3) Oracle sensitivity and DARPA negative control bound applicability.")

    doc.add_heading("2 Related Work", level=1)
    _px(doc, [
        ("Provenance-based detection (HOLMES, Kairos, Captain) operates on system-level graphs", [12, 14, 3]),
        (". WATSON abstracts session behaviors but not attack-edge attribution", [2]),
        (". Recent ISPEC work applies GPT to anomaly/intrusion detection practice", [28, 30]),
        ("; SNIPER addresses complex attack detection from traffic", [29]),
        (". We position LLM-Trace as an integration prototype for compliance auditing practice."),
    ])

    doc.add_heading("3 Method", level=1)
    _fig(doc, "fig_architecture.png", "Fig. 1. LLM-Trace architecture.")
    _p(doc, "Pipeline: intent+RAG → Text-to-SPL → Captain backward closure → I_causal filter → batched LLM edge scoring → Dijkstra MLE single path. Fair baselines: Captain-SinglePath (hub penalty) and Captain-SinglePath-Rule (hand-crafted event-type priors).")

    doc.add_heading("4 Experimental Setup", level=1)
    _p(doc, "Benchmark: 20 synthetic ZTA campaigns (SEED=42), ρ=3000. LLM: deepseek-chat, temperature=0.0, τ=0.85, batch≤20. Text-to-SPL set: llm_trace_benchmark_v1.csv (self-built, rule-validated GT). Baselines are simplified in-repo reimplementations, not official WATSON/Captain binaries.")

    doc.add_heading("5 Results", level=1)
    doc.add_heading("5.1 Text-to-SPL", level=2)
    _p(doc, "ESR=100% on 500 self-built compliance queries; RAG improves cross-source joins from ~94% to 100%.", cites=[7, 5])
    _fig(doc, "Fig_4_1_ESR_Comparison.png", "Fig. 2. Text-to-SPL ESR comparison.")

    doc.add_heading("5.2 Full-closure FP explosion (Table 1)", level=2)
    _table(doc, "Table 1. Full-closure comparison (not fair F1; ρ=3000)",
             ["System", "P", "R", "F1", "FP", "FN"],
             [["SIEM", "0", "0", "0", "2", "100"], ["WATSON", "0.002", "1", "0.004", "50000", "0"],
              ["Captain", "0.031", "1", "0.059", "3168", "0"], ["LLM-Trace", "0.96", "0.96", "0.96", "4", "4"]])
    _p(doc, "Note: simplified baselines; Table 2 provides fair single-path F1.", size=9)

    doc.add_heading("5.3 Fair single-path comparison (Table 2)", level=2)
    _p(doc, "Captain-SinglePath-Rule (hand-tuned type priors) F1=0.90 < hub-penalty F1=0.92, showing static priors are insufficient vs. LLM zero-shot semantics.")
    _p(doc, "Case C_08: Captain-SinglePath selects semantic-clone concurrent_session edges at a choke hub; LLM-Trace retains the true v1→v6 chain using RAG policy and command-object semantics.", cites=[7, 2])
    _table(doc, "Table 2. Fair single-path comparison (GT chain-start, ρ=3000)",
             ["System", "LLM", "F1", "FP", "FN"],
             [["Captain-SinglePath-Rule", "No", "0.90", "10", "10"], ["Captain-SinglePath", "No", "0.92", "8", "8"],
              ["LLM-Trace", "Yes", "0.96", "4", "4"]])
    _fig(doc, "fig_4442_c08_topology_pruning.png", "Fig. 3. C_08 topology before/after pruning.")

    doc.add_heading("5.4 Ablation and RAG stress", level=2)
    _table(doc, "Table 3. Three-level ablation",
             ["Level", "F1", "FP"],
             [["L1 Captain closure", "0.059", "3168"], ["L2 +I_causal", "0.059", "3168"], ["L3 +LLM MLE", "0.96", "4"]])
    _p(doc, "RAG on stress subset C_21–C_25: F1 0.6→1.0.", cites=[7])

    doc.add_heading("5.5 Oracle sensitivity (Tables 5–5b)", level=2)
    _table(doc, "Table 5. Chain-start oracle (ρ=3000)",
             ["Setting", "F1", "Source"],
             [["GT + full API LLM-Trace", "0.96", "results_431.csv"],
              ["Heuristic + full API LLM-Trace", "0.78", "results_oracle_heuristic_api.csv"],
              ["Heuristic + mock replay", "0.73", "results_oracle_sensitivity.csv"]])
    _table(doc, "Table 5b. Fair comparison under heuristic chain-start",
             ["System", "LLM", "F1", "FP", "FN"],
             [["Captain-SinglePath-Heuristic", "No", "0.74", "26", "26"],
              ["LLM-Trace-Heuristic-FullAPI", "Yes", "0.78", "22", "22"]])
    _p(doc, "Without GT chain-start, LLM retains a +4pp edge over the strongest non-LLM baseline, but absolute F1 must not be extrapolated to GT levels.")

    doc.add_heading("5.6 Per-campaign F1 (Table 7)", level=2)
    _table(doc, "Table 7. Per-campaign attack-edge F1 (GT chain-start; macro F1=0.96, FN=4 total)",
             ["Campaign", "F1", "Campaign", "F1"],
             [["C_00", "0.8", "C_10", "1.0"], ["C_01", "0.8", "C_11", "1.0"], ["C_02", "1.0", "C_12", "1.0"],
              ["C_03", "0.8", "C_13", "1.0"], ["C_04", "1.0", "C_14", "1.0"], ["C_05", "1.0", "C_15", "1.0"],
              ["C_06", "1.0", "C_16", "1.0"], ["C_07", "1.0", "C_17", "1.0"], ["C_08", "1.0", "C_18", "1.0"],
              ["C_09", "0.8", "C_19", "1.0"]])

    doc.add_heading("5.7 External validity: DARPA", level=2)
    _px(doc, [
        ("DARPA TC syscall slice: F1_LLM≈0.057", [10]),
        ("—method failure on out-of-domain graphs, not on target application-layer logs. This negative result is a scope boundary, not a footnote."),
    ])
    _fig(doc, "fig08_latency_stack.png", "Fig. 4. Pipeline latency P95 (C_08).")

    doc.add_heading("6 Discussion", level=1)
    _p(doc, "Co-adaptation risk: the generator fixes v1→v6 topology and hub nodes; semantic-clone templates, LLM prompts, and Captain-SinglePath-Rule priors share the same action vocabulary—Table 2's 4pp gain may partly reflect in-benchmark tuning.")
    _p(doc, "Practice evidence: results are on synthetic campaigns only; real de-identified enterprise logs remain future work. LLM gain at GT chain-start is modest (0.92→0.96) but reproducible; value lies in the Text-to-SPL + triage closed loop.")
    _p(doc, "Deployment: offline Tier-2/3 triage; ~10.5s P95 per campaign; SPL sandbox with row limits mandatory.")

    doc.add_heading("7 Conclusion", level=1)
    _p(doc, "LLM-Trace is a reproducible ZTA compliance-audit prototype. Fair comparisons, oracle studies, and DARPA negative control jointly bound claims to application-layer logs with analyst-provided chain-start hints.")

    doc.add_heading("References", level=1)
    for ref in _load_refs():
        _p(doc, _format_ei(ref), size=10)

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
