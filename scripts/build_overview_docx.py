# -*- coding: utf-8 -*-
"""Build a 3-4 page English overview for advisor outreach (not a full paper)."""
import os

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "Appendix_LLM_Trace_Overview.docx")


def _set_run_font(run, size=11, bold=False, italic=False, name="Times New Roman"):
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = name
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:eastAsia"), name)


def _p(doc, text, bold=False, italic=False, size=11, align=None, space_after=6, first_indent=False):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    if first_indent:
        p.paragraph_format.first_line_indent = Cm(0.74)  # ~0.29 in, IEEE/ACM-like body indent
    run = p.add_run(text)
    _set_run_font(run, size=size, bold=bold, italic=italic)
    return p


def _body(doc, text, size=10.5, space_after=8):
    """Justified body paragraph with first-line indent (English conference style)."""
    return _p(
        doc,
        text,
        size=size,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=space_after,
        first_indent=True,
    )


def _caption(doc, text, space_after=6):
    """Centered table/figure caption."""
    return _p(
        doc,
        text,
        italic=True,
        size=9,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=space_after,
    )


def _heading(doc, text, size=13):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run(text)
    _set_run_font(run, size=size, bold=True)
    return p


def _find_fig(name):
    for d in [
        os.path.join(ROOT, "figures", "paper"),
        os.path.join(ROOT, "figures"),
        os.path.join(ROOT, "4.2"),
        os.path.join(ROOT, "4.3"),
        os.path.join(ROOT, "4.4"),
        os.path.join(ROOT, "4.5"),
    ]:
        path = os.path.join(d, name)
        if os.path.isfile(path):
            return path
    return None


def _add_picture(doc, name, width=6.0):
    path = _find_fig(name)
    if not path:
        _p(doc, f"[Figure missing: {name}]", italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
        return False
    doc.add_picture(path, width=Inches(width))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return True


def _table(doc, caption, headers, rows, highlight_last=False):
    _caption(doc, caption, space_after=4)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        cell = t.rows[0].cells[j]
        cell.text = ""
        run = cell.paragraphs[0].add_run(str(h))
        _set_run_font(run, size=9, bold=True)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.rows[i + 1].cells[j]
            cell.text = ""
            run = cell.paragraphs[0].add_run(str(val))
            bold = highlight_last and i == len(rows) - 1
            _set_run_font(run, size=9, bold=bold)
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2.0)

    # ---------- Page 1: Title + Abstract ----------
    _p(
        doc,
        "LLM-Trace: Large Language Model-Infused Safety Semantic Compilation "
        "and Provenance Graph Pruning for Zero-Trust Auditing",
        bold=True,
        size=15,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=8,
    )
    _p(doc, "[Your Name]", bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
    _p(
        doc,
        "[Your Affiliation]",
        size=11,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=2,
    )
    _p(
        doc,
        "Submitted to ISPEC 2026 (under review)",
        italic=True,
        size=10,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=12,
    )

    _heading(doc, "Abstract", size=12)
    _p(
        doc,
        "Zero-trust Tier-2/3 compliance auditing relies on application-layer logs "
        "from bastion hosts, privileged-access systems, and database audits. On these "
        "logs, existing provenance approaches face a practical tension: wide-window "
        "behavioral abstraction tends to inflate false positives at hub nodes, while "
        "backward closure tracing recovers attack edges with high recall but returns "
        "candidate sets that are hard for analysts to review. Pure LLM query generation "
        "also lacks executable validation for cross-source joins.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=8,
    )
    _p(
        doc,
        "We present LLM-Trace, a reproducible offline auditing prototype for "
        "single-path attack-chain accountability. The system injects enterprise "
        "compliance constraints via RAG, compiles analyst intent into executable SPL, "
        "scores candidate edges on a Captain-style backward subgraph with an LLM, and "
        "extracts a maximum-likelihood (MLE) path from chain start to alert. The design "
        "targets post-incident review rather than online intrusion detection, and does "
        "not claim multi-path APT coverage.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=8,
    )
    _p(
        doc,
        "On a synthetic application-layer benchmark (20 campaigns, noise density "
        "rho=3000), LLM-Trace reaches F1=0.96 under both ground-truth chain start and "
        "automated chain-start inference (T1b). Relative to a fair single-path "
        "Captain baseline, the gain is about 4 percentage points under the oracle "
        "setting and about 8 percentage points under T1b. In the full-closure "
        "motivation setting, false-positive edges fall from 3168 to 4. A local "
        "Qwen2.5-7B deployment yields F1=0.90, quantifying the accuracy cost of "
        "keeping logs on-premise. A DARPA syscall slice yields F1 approximately 0.057, "
        "confirming that the method depends on business-semantic application logs "
        "rather than raw system-call graphs.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_after=10,
    )
    _p(
        doc,
        "Keywords: zero trust; compliance auditing; Text-to-SPL; provenance graph; large language model",
        size=10,
        italic=True,
        space_after=6,
    )

    doc.add_page_break()

    # ---------- Page 2: Architecture ----------
    _heading(doc, "1. System Overview", size=13)
    _p(
        doc,
        "LLM-Trace is organized as a four-stage pipeline. Stage 1 captures the "
        "analyst query and retrieves compliance fragments with RAG. Stage 2 compiles "
        "the query into executable SPL with schema and join-key constraints. Stage 3 "
        "builds a directed provenance graph and computes a Captain-style reverse BFS "
        "closure around the alert. Stage 4 applies causal filtering, batch LLM "
        "semantic scoring, and Dijkstra-based MLE single-path extraction. The LLM "
        "operates only on the post-closure candidate set, which keeps token cost and "
        "latency within an offline-review budget.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=8,
    )

    _add_picture(doc, "fig_architecture.png", width=6.1)
    _p(
        doc,
        "Figure 1. Four-stage pipeline of LLM-Trace: intent capture with RAG, "
        "Text-to-SPL compilation, Captain-style closure, and MLE single-path pruning.",
        italic=True,
        size=9,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=10,
    )

    _p(
        doc,
        "Implementation note. The prototype includes reverse BFS closure, "
        "I_causal time/entity filtering, fingerprint-batched LLM scoring with path "
        "refine, and weighted shortest-path extraction. Baselines used in the paper "
        "are in-repo simplified reimplementations of SIEM, WATSON, and Captain-style "
        "graph heuristics; they are not official open-source releases of the original "
        "systems.",
        size=10,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=6,
    )

    doc.add_page_break()

    # ---------- Page 3: Core results ----------
    _heading(doc, "2. Core Evaluation Results", size=13)
    _p(
        doc,
        "Two complementary results are highlighted below. Table 1 isolates the "
        "Text-to-SPL front end (execution success rate, ESR). Table 2 reports the "
        "main single-path accountability comparison under ground-truth chain start. "
        "These two tables should not be read as one metric: ESR measures whether SPL "
        "queries execute; F1 measures attack-edge recovery after graph pruning.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=8,
    )

    _table(
        doc,
        "Table 1. Text-to-SPL ESR by query difficulty (+Schema vs. +Schema+RAG; 500 self-built compliance queries).",
        ["Difficulty", "Queries", "ESR (+Schema)", "ESR (+Schema+RAG)"],
        [
            ["Easy (L1)", "150", "88.0%", "100%"],
            ["Medium (L2)", "200", "93.5%", "100%"],
            ["Hard (L3)", "150", "52.0%", "100%"],
        ],
    )
    _p(
        doc,
        "RAG mainly helps hard cross-source queries with temporal constraints: "
        "L3 ESR rises from 52% to 100%. This supports the claim that schema alone is "
        "insufficient for heterogeneous compliance joins.",
        size=10,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=10,
    )

    _table(
        doc,
        "Table 2. Fair single-path comparison (rho=3000, 20 campaigns, ground-truth chain start).",
        ["System", "LLM", "P", "R", "F1", "FP", "FN"],
        [
            ["Captain-SinglePath-Rule", "No", "0.900", "0.900", "0.900", "10", "10"],
            ["Captain-SinglePath", "No", "0.920", "0.920", "0.920", "8", "8"],
            ["LLM-Trace", "Yes", "0.960", "0.960", "0.960", "4", "4"],
        ],
        highlight_last=True,
    )
    _p(
        doc,
        "Under the same I_causal subgraph and ground-truth chain start, LLM-Trace "
        "improves F1 by 4 percentage points over Captain-SinglePath and by 6 "
        "percentage points over the stronger rule-weighted heuristic. Separately, "
        "the full-closure motivation setting shows why reviewability matters: "
        "Captain-style closure yields FP=3168, while the MLE single path yields FP=4.",
        size=10,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=8,
    )

    _add_picture(doc, "fig_baseline_prf.png", width=5.2)
    _p(
        doc,
        "Figure 2. Precision / Recall / F1 under the full-closure motivation setting "
        "(ground-truth chain start, rho=3000). High recall of closure baselines does "
        "not imply reviewable accountability.",
        italic=True,
        size=9,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=8,
    )

    doc.add_page_break()

    # ---------- Page 4: Why the gain exists ----------
    _heading(doc, "3. Why the Gain Exists", size=13)
    _p(
        doc,
        "The headline +4pp improvement is not uniform across campaigns. Table 3 "
        "shows that the gain concentrates on S_gain, the four campaigns where "
        "Captain-SinglePath already fails (Captain F1=0.60, LLM F1=1.00, "
        "Delta F1=+0.40). On the remaining 16 campaigns Captain already reaches "
        "F1=1.0, so the LLM adds no incremental benefit. This conditional-gain "
        "view is more informative than a single macro number: the model is used "
        "where topology heuristics break at hub-confused nodes.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=6,
    )
    _table(
        doc,
        "Table 3. Conditional gain boundary (ground-truth chain start, rho=3000).",
        ["Subset", "Campaigns", "Captain F1", "LLM F1", "Delta F1"],
        [
            ["All campaigns", "20", "0.92", "0.98*", "+0.06"],
            ["S_gain (Captain < 1.0)", "4", "0.60", "1.00", "+0.40"],
            ["S_hub intersect S_gain", "4", "0.60", "1.00", "+0.40"],
        ],
    )
    _p(
        doc,
        "*The 0.98 figure comes from a per-campaign replay pipeline and must not be "
        "mixed with the main Table 2 number (0.96).",
        italic=True,
        size=9,
        space_after=8,
    )

    _p(
        doc,
        "Ablation further localizes the source of false-positive compression. "
        "Table 4 shows that I_causal time/entity filtering does not reduce average "
        "edge count on this benchmark (L1=L2=163; prune rate 0%). Only L3 semantic "
        "MLE single-path extraction compresses the graph to five edges on average "
        "and lifts F1 to 0.96. Hard filters alone are therefore insufficient; the "
        "LLM scoring stage is the operative component.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=6,
    )
    _table(
        doc,
        "Table 4. Three-level ablation (rho=3000, 20 campaigns).",
        ["Level", "Description", "Avg |E|", "F1", "FP"],
        [
            ["L1", "Captain full closure", "163", "0.059", "3168"],
            ["L2", "+ I_causal filtering", "163", "0.059", "3168"],
            ["L3", "+ LLM MLE single path", "5", "0.960", "4"],
        ],
        highlight_last=True,
    )

    _p(
        doc,
        "RAG plays a complementary role. On the main set the on/off gap is small "
        "(about 0.94 vs. 0.92), because compliance cues are already encoded in event "
        "types. On the compliance-clone stress subset (C_21-C_25), disabling RAG "
        "drops F1 from 1.0 to 0.6. External policy context is therefore necessary "
        "for look-alike LotL behaviors, not for every campaign.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=8,
    )

    _p(
        doc,
        "Latency should be read against the analyst baseline rather than against "
        "millisecond graph heuristics. Manual cross-source join typically takes "
        "30-45 minutes per ticket; LLM-Trace API cold run is about 37 seconds per "
        "campaign (C_08 P95 about 10.5 seconds). The system is slower than "
        "Captain-SinglePath, but the trade-off targets offline Tier-2/3 review, "
        "not online detection.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=6,
    )

    doc.add_page_break()

    # ---------- Page 5: Deployment + scope ----------
    _heading(doc, "4. Deployment Track and Scope", size=13)
    _p(
        doc,
        "Production settings do not provide ground-truth chain starts. On the "
        "synthetic benchmark, automated chain-start inference (T1b) recovers the "
        "annotated start in 20/20 campaigns and preserves LLM-Trace F1=0.96, while "
        "Captain falls to 0.88. UEBA 1-hop anchoring yields F1=0.33 for both systems, "
        "showing that semantic pruning cannot compensate for an overly late start. "
        "These results are currently limited to synthetic topology and still require "
        "validation on real enterprise alerts.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=8,
    )

    _table(
        doc,
        "Table 5. Chain-start deployment summary (rho=3000, 20 campaigns).",
        ["Setting", "Chain start", "Captain F1", "LLM F1", "Start hit"],
        [
            ["GT upper bound", "annotated v1", "0.92", "0.96", "oracle"],
            ["T1b deployment", "auto-inferred", "0.88", "0.96", "20/20"],
            ["T2 control", "longest-path", "0.74", "0.78", "0/20"],
            ["T1a lower bound", "UEBA 1-hop", "0.33", "0.33", "-"],
        ],
    )

    _p(
        doc,
        "For on-premise constraints, the same pipeline with Qwen2.5-7B-Instruct "
        "(vLLM, RTX 4090) reaches F1=0.90 under cold semantic cache. This is not an "
        "equivalent substitute for the API backend (F1=0.96); it is a deployment "
        "lower bound under data-locality requirements. A DARPA Transparent Computing "
        "syscall slice yields F1 approximately 0.057, confirming that the method "
        "depends on business-semantic application logs rather than raw system-call "
        "graphs.",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=10,
    )

    _heading(doc, "5. What This Overview Is (and Is Not)", size=12)
    _p(
        doc,
        "This document is a short preview for discussion with potential advisors. "
        "It extracts the problem setting, system pipeline, main results, and the "
        "mechanism evidence behind those results from the Chinese manuscript "
        "prepared for ISPEC 2026. It is not a camera-ready English paper, not a "
        "claim of production IDS performance, and not a substitute for the full "
        "protocol (synthetic generator, simplified baselines, and pending real-log "
        "validation).",
        size=10.5,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_indent=True,
        space_after=10,
    )

    _p(
        doc,
        "Note. The complete manuscript is currently available in Chinese for "
        "preview. A standardized English version is under final polishing.",
        italic=True,
        size=9,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_after=4,
    )

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
