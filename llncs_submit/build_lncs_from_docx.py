# -*- coding: utf-8 -*-
"""Rebuild LNCS tex from v35: keep figures, real captions, paragraph spacing."""
from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = Path(r"F:\llm_trace_exp")
DOCX = ROOT / "LLM_Trace_ISPEC2026_Paper_v35_EN.docx"
OUT_DIR = ROOT / "llncs_submit"
FIG_DIR = OUT_DIR / "figures"
OUT_TEX = OUT_DIR / "paper_v35_lncs.tex"
MAIN_TEX = OUT_DIR / "main.tex"


def esc(s: str) -> str:
    s = s.replace("\\", "\\textbackslash{}")
    for a, b in {
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }.items():
        s = s.replace(a, b)
    for a, b in {
        "—": "---",
        "–": "--",
        "−": "-",
        "→": r"$\rightarrow$",
        "∈": r"$\in$",
        "⊆": r"$\subseteq$",
        "⊂": r"$\subset$",
        "⊇": r"$\supseteq$",
        "∩": r"$\cap$",
        "∪": r"$\cup$",
        "≈": r"$\approx$",
        "≤": r"$\leq$",
        "≥": r"$\geq$",
        "≠": r"$\neq$",
        "±": r"$\pm$",
        "×": r"$\times$",
        "·": r"$\cdot$",
        "…": r"\ldots{}",
        "§": r"\S{}",
        "Σ": r"$\Sigma$",
        "σ": r"$\sigma$",
        "Δ": r"$\Delta$",
        "δ": r"$\delta$",
        "ρ": r"$\rho$",
        "τ": r"$\tau$",
        "ε": r"$\varepsilon$",
        "α": r"$\alpha$",
        "β": r"$\beta$",
        "γ": r"$\gamma$",
        "λ": r"$\lambda$",
        "μ": r"$\mu$",
        "π": r"$\pi$",
        "φ": r"$\phi$",
        "ω": r"$\omega$",
        "“": "``",
        "”": "''",
        "‘": "`",
        "’": "'",
        "°": r"$^\circ$",
        "†": r"$^\dagger$",
        "‡": r"$^\ddagger$",
        "≤": r"$\leq$",
    }.items():
        s = s.replace(a, b)
    # leftover non-ascii -> safe ascii fallback
    out = []
    for ch in s:
        if ord(ch) < 128:
            out.append(ch)
        else:
            out.append("?")
    return "".join(out)


def heading_cmd(text: str) -> str | None:
    t = text.strip()
    if t in ("Abstract",) or t.startswith("Keywords"):
        return None
    m = re.match(r"^(\d+(?:\.\d+)*)\s+(.+)$", t)
    if not m:
        return None
    num, title = m.group(1), m.group(2)
    depth = num.count(".") + 1
    if depth == 1:
        return f"\\section{{{esc(title)}}}\n"
    if depth == 2:
        return f"\\subsection{{{esc(title)}}}\n"
    return f"\\subsubsection{{{esc(title)}}}\n"


def para_has_drawing(p: Paragraph) -> bool:
    return bool(p._element.findall(".//{http://schemas.openxmlformats.org/drawingml/2006/main}blip"))


def drawing_image_names(p: Paragraph, doc: Document) -> list[str]:
    """Return local figure filenames copied for drawings in this paragraph."""
    names = []
    blips = p._element.findall(
        ".//{http://schemas.openxmlformats.org/drawingml/2006/main}blip"
    )
    for blip in blips:
        rid = blip.get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
        )
        if not rid:
            continue
        try:
            part = doc.part.related_parts[rid]
        except KeyError:
            continue
        src_name = Path(part.partname).name  # image1.png
        dest = FIG_DIR / src_name
        if not dest.exists():
            dest.write_bytes(part.blob)
        names.append(src_name)
    return names


def table_to_latex(table: Table, caption: str, label: str) -> str:
    rows = []
    for row in table.rows:
        cells = [esc(c.text.strip().replace("\n", " ")) for c in row.cells]
        cleaned, prev = [], None
        for c in cells:
            if c == prev:
                cleaned.append("")
            else:
                cleaned.append(c)
                prev = c
        rows.append(cleaned)
    if not rows:
        return ""
    ncol = max(len(r) for r in rows)
    for r in rows:
        while len(r) < ncol:
            r.append("")
    # wide tables: allow up to 10 cols with tiny font
    maxc = 10
    if ncol > maxc:
        rows = [r[:maxc] for r in rows]
        ncol = maxc
    colspec = "l" * ncol
    cap = caption if caption else "Table (imported from manuscript)."
    # strip leading "Table N " from caption text for \caption
    cap_body = re.sub(r"^Table\s+\d+\s*", "", cap).strip() or cap
    lines = [
        r"\begin{table}[htbp]",
        rf"\caption{{{esc(cap_body)}}}\label{{{label}}}",
        r"\centering",
        r"\small" if ncol <= 6 else r"\scriptsize",
        rf"\begin{{tabular}}{{{colspec}}}",
        r"\toprule",
    ]
    for i, r in enumerate(rows):
        lines.append(" & ".join(r) + r" \\")
        if i == 0:
            lines.append(r"\midrule")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    return "\n".join(lines)


def figure_to_latex(img_name: str, caption: str, label: str) -> str:
    cap_body = re.sub(r"^Figure\s+\d+\s*", "", caption).strip() or caption
    return "\n".join(
        [
            r"\begin{figure}[htbp]",
            r"\centering",
            rf"\includegraphics[width=0.95\textwidth]{{figures/{img_name}}}",
            rf"\caption{{{esc(cap_body)}}}\label{{{label}}}",
            r"\end{figure}",
            "",
        ]
    )


def iter_block_items(doc: Document):
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


def extract_media() -> None:
    if FIG_DIR.exists():
        shutil.rmtree(FIG_DIR)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DOCX) as z:
        for name in z.namelist():
            if name.startswith("word/media/"):
                target = FIG_DIR / Path(name).name
                target.write_bytes(z.read(name))


def main() -> None:
    extract_media()
    doc = Document(str(DOCX))
    paras = list(doc.paragraphs)
    title = paras[0].text.strip()
    abstract = ""
    keywords = ""
    for i, p in enumerate(paras):
        if p.text.strip() == "Abstract" and i + 1 < len(paras):
            abstract = paras[i + 1].text.strip()
        if p.text.strip().startswith("Keywords:"):
            raw = p.text.strip()[len("Keywords:") :].strip()
            parts = [k.strip() for k in re.split(r"[·•|,;/]", raw) if k.strip()]
            keywords = " \\and ".join(parts)

    body: list[str] = []
    in_refs = False
    bib: list[str] = []
    appendix_mode = False
    pending_table_caption = ""
    pending_figure_caption = ""
    pending_images: list[str] = []
    table_i = 0
    figure_i = 0

    def flush_pending_figure():
        nonlocal figure_i, pending_images, pending_figure_caption
        while pending_images:
            figure_i += 1
            img = pending_images.pop(0)
            cap = pending_figure_caption or f"Figure {figure_i}."
            body.append(figure_to_latex(img, cap, f"fig:auto{figure_i}"))
            pending_figure_caption = ""

    for block in iter_block_items(doc):
        if isinstance(block, Table):
            # orphan drawings without Figure caption (e.g. Fig.2)
            if pending_images and not pending_figure_caption:
                pending_figure_caption = "Supporting result figure from the manuscript."
            flush_pending_figure()
            table_i += 1
            cap = pending_table_caption or f"Table {table_i}."
            pending_table_caption = ""
            body.append(table_to_latex(block, cap, f"tab:auto{table_i}"))
            body.append("")  # spacing after float
            continue

        text = block.text.strip()

        # drawings may sit in empty or caption paragraphs
        imgs = drawing_image_names(block, doc) if para_has_drawing(block) else []
        if imgs:
            pending_images.extend(imgs)

        if not text:
            if pending_images and pending_figure_caption:
                flush_pending_figure()
            continue

        if text.startswith("References") or text == "References":
            flush_pending_figure()
            in_refs = True
            continue

        if in_refs:
            m = re.match(r"^\[(\d+)\]\s*(.*)$", text)
            if m:
                bib.append(f"\\bibitem{{ref{m.group(1)}}}\n{esc(m.group(2))}")
            continue

        if text in ("Abstract",) or text.startswith("Keywords:"):
            continue
        if abstract and (text == abstract or text.startswith(abstract[:60])):
            continue
        if text.startswith("Anonymous submission"):
            continue
        if text == title or text.startswith("—Semantic") or text.startswith("-Semantic") or text.startswith("Semantic Score Counterfactuals"):
            continue

        # real table captions look like "Table 2 Multi-edge ..." (not "Table 2: prose...")
        if re.match(r"^Table\s+\d+\s+[A-Za-z(]", text) and "summarize" not in text.lower():
            pending_table_caption = text
            continue
        if re.match(r"^Figure\s+\d+", text):
            pending_figure_caption = text
            if pending_images:
                flush_pending_figure()
            continue

        if text.startswith("Appendix"):
            if pending_images and not pending_figure_caption:
                pending_figure_caption = "Supporting result figure from the manuscript."
            flush_pending_figure()
            if not appendix_mode:
                body.append("\\appendix\n")
                appendix_mode = True
            m = re.match(r"^Appendix\s+([A-Z])\s*(.*)$", text)
            title_a = (m.group(2).strip() if m else text) or text
            body.append(f"\\section{{{esc(title_a)}}}\n")
            body.append("")
            continue

        hc = heading_cmd(text)
        if hc:
            if pending_images and not pending_figure_caption:
                pending_figure_caption = "Supporting result figure from the manuscript."
            flush_pending_figure()
            body.append(hc)
            body.append("")  # blank line after heading
            continue

        # normal paragraph — ensure blank line after for spacing
        body.append(esc(text))
        body.append("")

    flush_pending_figure()

    tex = f"""% Regenerated LNCS from v35 - figures + captions + paragraph spacing fixed
\\documentclass[runningheads]{{llncs}}
\\usepackage[T1]{{fontenc}}
\\usepackage{{graphicx}}
\\usepackage{{booktabs}}
\\usepackage{{amsmath,amssymb}}
\\usepackage{{multirow}}
\\usepackage{{array}}
\\usepackage{{url}}
\\usepackage{{microtype}}
\\begin{{document}}
\\title{{{esc(title)}}}
\\titlerunning{{LLM-Trace: Single-Path Semantic Attribution}}
\\author{{Anonymous Author(s)}}
\\authorrunning{{Anonymous et al.}}
\\institute{{Anonymous Organization}}
\\maketitle
\\begin{{abstract}}
{esc(abstract)}
\\keywords{{{keywords}}}
\\end{{abstract}}

{chr(10).join(body)}

\\begin{{thebibliography}}{{99}}
{chr(10).join(bib)}
\\end{{thebibliography}}
\\end{{document}}
"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_TEX.write_text(tex, encoding="utf-8")
    MAIN_TEX.write_text(tex, encoding="utf-8")
    print("wrote", OUT_TEX)
    print("figures", sorted(p.name for p in FIG_DIR.glob("*")))
    print("includegraphics", tex.count("\\includegraphics"))
    print("begin{{figure}}", tex.count("\\begin{figure}"))
    print("begin{{table}}", tex.count("\\begin{table}"))
    print("TODO", tex.count("TODO"))
    print("paragraph*", tex.count("\\paragraph*"))
    print("textfloatsep", "textfloatsep" in tex)


if __name__ == "__main__":
    main()
