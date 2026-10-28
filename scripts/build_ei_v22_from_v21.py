# -*- coding: utf-8 -*-
"""v21 → v22: fold L2-SP into Table5 narrative; point to EN submission draft."""
from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "LLM_Trace_EI_Conference_Paper_v21.docx"
DST = ROOT / "LLM_Trace_EI_Conference_Paper_v22.docx"


def set_text(p: Paragraph, text: str, size: float | None = None, bold: bool | None = None):
    old_bold = bool(p.runs[0].bold) if p.runs else False
    old_size = p.runs[0].font.size if p.runs and p.runs[0].font.size else Pt(10.5)
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    run.bold = old_bold if bold is None else bold
    run.font.size = old_size if size is None else Pt(size)


def main():
    shutil.copy2(SRC, DST)
    doc = Document(str(DST))

    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("（投稿：ISPEC"):
            set_text(
                p,
                "（内部中文工作稿；ISPEC 2026 正式投稿请使用匿名英文稿 "
                "LLM_Trace_ISPEC2026_Paper_v22_EN.docx）",
            )
        if t.startswith("表5  三级消融结果"):
            set_text(
                p,
                "表5  消融结果（含同构单路径对照 L2-SP / L2-SP-const）",
                bold=True,
            )
        if t.startswith("注：Avg |E| 为 20 战役"):
            set_text(
                p,
                "注：表5 建议读作五行协议："
                "L1/L2=多边集（不可审阅性）；"
                "L2-SP=表3 Captain-SinglePath（F1=0.92）；"
                "L2-SP-const=表18 constant（F1=0.90）；"
                "L3=表3 LLM-Trace（F1=0.96）。"
                "语义增量只引用后三行。",
            )

    # Try to extend the existing 3-row ablation table if present
    for table in doc.tables:
        texts = [[c.text.strip() for c in row.cells] for row in table.rows]
        if len(texts) >= 4 and texts[0][0] in {"Level", "阶段"} and any(
            "L1" in r[0] for r in texts[1:]
        ):
            # already extended?
            if any("L2-SP" in r[0] for r in texts):
                break
            # add two rows if columns match Description/Avg/F1/FP pattern
            ncols = len(texts[0])
            if ncols >= 4:
                def add_row(vals):
                    row = table.add_row()
                    for j, v in enumerate(vals[:ncols]):
                        row.cells[j].text = v

                # Detect column layout from header
                hdr = texts[0]
                if "Avg |E|" in hdr[1] or "Avg" in hdr[1]:
                    add_row(["L2-SP", "I_causal+hub最短路(=表3)", "path", "0.92", "8"][:ncols])
                    add_row(["L2-SP-const", "单路径+常数语义分(=表18)", "path", "0.90", "10"][:ncols])
                else:
                    add_row(["L2-SP", "I_causal+hub shortest path (=Tab.3)", "0.92", "8"][:ncols])
                    add_row(["L2-SP-const", "single-path + constant scores (=Tab.18)", "0.90", "10"][:ncols])
            break

    doc.save(str(DST))
    print("WROTE", DST)


if __name__ == "__main__":
    main()
