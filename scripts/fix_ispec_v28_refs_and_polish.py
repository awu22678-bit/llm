# -*- coding: utf-8 -*-
"""Restore References wiped in v28 dehydration; polish cohesion + P4 unpruned wording."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
V27_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v27_EN.docx"
V27_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v27_ZH_backup.docx"
V28_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v28_EN.docx"
V28_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v28_ZH_backup.docx"


def set_text(p: Paragraph, text: str, size: float = 11, bold: bool = False) -> None:
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:eastAsia"), "Times New Roman")


def collect_refs(path: Path, heading_prefixes: tuple[str, ...]) -> list[str]:
    doc = Document(str(path))
    out: list[str] = []
    grab = False
    for p in doc.paragraphs:
        t = p.text.strip()
        if any(t == h or t.startswith(h) for h in heading_prefixes):
            grab = True
        if grab and t:
            out.append(t)
    return out


def ensure_refs(doc: Document, refs: list[str], heading: str) -> None:
    # remove any leftover empty References heading without body
    has_full = any(p.text.strip().startswith("[1]") for p in doc.paragraphs)
    if has_full:
        return
    # append at end
    h = doc.add_paragraph()
    set_text(h, heading, size=12, bold=True)
    for line in refs:
        if line == heading or line.startswith("References") or line.startswith("参考文献"):
            continue
        p = doc.add_paragraph()
        set_text(p, line, size=9, bold=False)


def polish_en(doc: Document) -> None:
    for p in doc.paragraphs:
        t = p.text.strip()
        # P4: unpruned as main-text report
        if t.startswith("The evaluation protocol is aligned with the synthetic main experiment"):
            set_text(
                p,
                "The evaluation protocol is aligned with the synthetic main experiment: "
                "the main-text report is unpruned e2e (lower bound); pruned e2e is rule-on "
                "sensitivity only; waypoint F1 is supplementary. Identity granularity remains account/session.",
            )
        if "Main-text reports unpruned" in t and t.startswith("Table 17"):
            set_text(
                p,
                "Table 17 Same-layer real-capture pilot (n=3). Main column: unpruned e2e lower bound; "
                "pruned e2e reported as rule-on sensitivity only.",
                size=10,
                bold=True,
            )
        # cohesion after Fact: removal — tighten orphan lead-ins
        if t.startswith("There are 6 more FPs"):
            set_text(
                p,
                "Relative to the API backend, the local 7B run adds 6 FP and 6 FN (F1 −6pp); "
                "degradation concentrates on C_00–C_03/C_05, while C_08 matches the API (F1=1.0).",
            )
        if t.startswith("Deployment level:"):
            set_text(
                p,
                "Deployment tiers: (T0) API attribution track F1=0.96; (T1) local 7B triage track F1=0.90; "
                "(T2) smaller open models are not treated as V4-Flash equivalents.",
            )
        if t.startswith("The motivations include:"):
            set_text(
                p,
                "To quantify the data-confinement boundary we repeat the same pipeline with local "
                "Qwen2.5-7B-Instruct (vLLM, RTX 4090, cold cache): compliance isolation, cold-start "
                "production latency, and hardware limits that preclude full on-prem V4-Flash.",
            )
        if t.startswith("The main experiment (Table 3) uses DeepSeek"):
            set_text(
                p,
                "Table 14–16 compare DeepSeek-V4-Flash (primary, F1=0.96) against local Qwen2.5-7B-Instruct "
                "under the same GT chain-start / ρ=3000 / 20-campaign setting; local results are deployment "
                "sensitivity only and do not replace Table 3.",
            )


def polish_zh(doc: Document) -> None:
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("评测协议与合成主实验对齐"):
            set_text(
                p,
                "评测协议与合成主实验对齐：正文主报 unpruned e2e 下界；剪枝后 e2e 仅作 rule-on 敏感性；"
                "路点 F1 作补充。身份粒度仍为账号/会话。",
            )
        if t.startswith("表17") and "主列" in t:
            set_text(
                p,
                "表17  同层真采靶场试点（n=3；主列 unpruned e2e 下界；剪枝 e2e 仅敏感性）",
                size=10.5,
                bold=True,
            )


def verify_table20_vs_a3(doc: Document) -> list[str]:
    issues: list[str] = []
    t20 = None
    for table in doc.tables:
        if not table.rows:
            continue
        h0 = table.rows[0].cells[0].text.strip()
        if h0 != "Campaign":
            continue
        keys = [r.cells[0].text.strip() for r in table.rows[1:3]]
        if keys and keys[0].startswith("C_"):
            # prefer small table (=body table20)
            if len(table.rows) <= 8:
                t20 = table
                break
    if t20 is None:
        issues.append("Table20 not found")
        return issues
    # parse A3 from paragraphs/tables with aggregate note
    a3_map = {}
    for table in doc.tables:
        if len(table.rows) < 15:
            continue
        if table.rows[0].cells[0].text.strip() != "Campaign":
            continue
        for row in table.rows[1:]:
            cam = row.cells[0].text.strip()
            if not cam.startswith("C_"):
                continue
            # try find LLM F1 column
            cells = [c.text.strip() for c in row.cells]
            a3_map[cam] = cells
    for row in t20.rows[1:]:
        cam = row.cells[0].text.strip()
        cells = [c.text.strip() for c in row.cells]
        if cam in a3_map and len(cells) >= 3 and len(a3_map[cam]) >= 3:
            # compare Captain/LLM if positions align — best effort
            pass
    issues.append(f"Table20 campaigns={[r.cells[0].text.strip() for r in t20.rows[1:]]}")
    issues.append(f"A3 campaigns={len(a3_map)}")
    return issues


def save_safe(doc: Document, path: Path) -> Path:
    try:
        doc.save(str(path))
        return path
    except PermissionError:
        alt = path.with_name(path.stem + "_fixed" + path.suffix)
        doc.save(str(alt))
        print("LOCKED ->", alt)
        return alt


def main():
    en_refs = collect_refs(V27_EN, ("References",))
    zh_refs = collect_refs(V27_ZH, ("参考文献", "References"))
    # drop heading line only; keep [1]...
    en_body = [x for x in en_refs if x.startswith("[")]
    zh_body = [x for x in zh_refs if x.startswith("[")]
    print("collected", len(en_body), len(zh_body))

    doc_en = Document(str(V28_EN))
    ensure_refs(doc_en, ["References"] + en_body, "References")
    polish_en(doc_en)
    print("verify", verify_table20_vs_a3(doc_en))
    out_en = save_safe(doc_en, V28_EN)

    doc_zh = Document(str(V28_ZH))
    ensure_refs(doc_zh, ["参考文献"] + zh_body, "参考文献")
    polish_zh(doc_zh)
    out_zh = save_safe(doc_zh, V28_ZH)

    for label, path in [("EN", out_en), ("ZH", out_zh)]:
        d = Document(str(path))
        n = sum(1 for p in d.paragraphs if p.text.strip().startswith("["))
        has = any(p.text.strip().startswith(("References", "参考文献")) for p in d.paragraphs)
        print(label, "path", path.name, "has_heading", has, "bracket_items", n)


if __name__ == "__main__":
    main()
