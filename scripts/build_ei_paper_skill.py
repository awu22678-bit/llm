# -*- coding: utf-8 -*-
"""按 research-writing-skill 生成 EI 稿（严格 10–15 页）。"""
from __future__ import annotations

import csv
import os
import sys

from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_EI_Full_Paper_15p.docx")
FIG_DIRS = [
    os.path.join(ROOT, "figures", "paper"),
    os.path.join(ROOT, "figures"),
    os.path.join(ROOT, "4.2"),
    os.path.join(ROOT, "4.3"),
    os.path.join(ROOT, "4.4"),
    os.path.join(ROOT, "4.5"),
]
PAGE_MIN, PAGE_MAX = 10.0, 15.0


def _find_fig(name):
    for d in FIG_DIRS:
        for ext in (".png", ".pdf"):
            for base in (name, name.replace(".png", "")):
                p = os.path.join(d, base + ext) if not base.endswith(ext) else os.path.join(d, base)
                if os.path.isfile(p):
                    return p
    return None


def _p(doc, text, bold=False, size=10.5, align=None):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    if align:
        r.alignment = align


def _page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def _fig(doc, name, caption, w=5.4):
    path = _find_fig(name)
    if not path:
        _p(doc, f"[图缺失] {name}", size=9)
        return
    doc.add_picture(path, width=Inches(w))
    c = doc.add_paragraph(caption)
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if c.runs:
        c.runs[0].font.size = Pt(9)
    doc.add_paragraph()


def _csv(doc, rel, title, max_rows=8):
    path = os.path.join(ROOT, rel)
    _p(doc, title, bold=True, size=10)
    if not os.path.isfile(path):
        _p(doc, f"[表缺失] {rel}", size=9)
        return
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return
    hdr = list(rows[0].keys())
    body = rows[:max_rows]
    t = doc.add_table(rows=1 + len(body), cols=len(hdr))
    t.style = "Table Grid"
    for j, h in enumerate(hdr):
        t.rows[0].cells[j].text = str(h)
    for i, row in enumerate(body, 1):
        for j, h in enumerate(hdr):
            t.rows[i].cells[j].text = str(row.get(h, ""))
    doc.add_paragraph()


def _estimate_pages(doc):
    chars = sum(len(p.text) for p in doc.paragraphs)
    imgs = sum(1 for rel in doc.part.rels.values() if "image" in rel.reltype)
    tables = len(doc.tables)
    return chars / 1600 + imgs * 0.45 + tables * 0.28, chars, imgs, tables


def build():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ei_paper_skill_content import (
        ABSTRACT, INTRO, RELATED, METHOD, EVAL_SETUP, RESULTS, DISCUSSION, CONCLUSION, TABLES,
    )

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.5)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run("LLM-Trace：零信任终端合规审计中的安全语义编译与出处图剪枝")
    tr.bold, tr.font.size = True, Pt(14)
    _p(doc, "（EI 国际会议投稿稿）", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()

    _p(doc, "摘要", bold=True)
    _p(doc, ABSTRACT, size=10)
    _p(doc, "关键词：零信任；合规审计；Text-to-SPL；出处图；大语言模型", size=10)

    doc.add_heading("1  引言", level=1)
    for para in INTRO:
        _p(doc, para)

    doc.add_heading("2  相关工作", level=1)
    for para in RELATED:
        _p(doc, para)

    _page_break(doc)
    doc.add_heading("3  方法", level=1)
    _fig(doc, "fig01_workflow", "图1  LLM-Trace 工作流（安全语义编译四段流水线）")
    for para in METHOD:
        _p(doc, para)

    doc.add_heading("4  实验设置", level=1)
    for para in EVAL_SETUP:
        _p(doc, para)

    _page_break(doc)
    doc.add_heading("5  实验结果", level=1)
    table_idx = 0
    for heading, paras, fig_spec in RESULTS:
        doc.add_heading(heading, level=2)
        if table_idx < len(TABLES) and heading.startswith("5.2"):
            rel, cap, mx = TABLES[table_idx]
            _csv(doc, rel, cap, mx)
            table_idx += 1
        for para in paras:
            _p(doc, para)
        if fig_spec:
            items = fig_spec if isinstance(fig_spec[0], tuple) else [tuple(fig_spec)]
            for fname, cap in items:
                _fig(doc, fname, cap)
        if heading.startswith("5.3"):
            rel, cap, mx = TABLES[table_idx]
            _csv(doc, rel, cap, mx)
            table_idx += 1
        if heading.startswith("5.4"):
            for _ in range(2):
                if table_idx < len(TABLES):
                    rel, cap, mx = TABLES[table_idx]
                    _csv(doc, rel, cap, mx)
                    table_idx += 1
        if heading.startswith("5.6"):
            rel, cap, mx = TABLES[table_idx]
            _csv(doc, rel, cap, mx)
            table_idx += 1
            if table_idx < len(TABLES):
                rel, cap, mx = TABLES[table_idx]
                _csv(doc, rel, cap, mx)
                table_idx += 1
        if heading.startswith("5.7"):
            rel, cap, mx = TABLES[table_idx]
            _csv(doc, rel, cap, mx)
            table_idx += 1

    _page_break(doc)
    doc.add_heading("6  讨论", level=1)
    for para in DISCUSSION:
        _p(doc, para)

    doc.add_heading("7  结论", level=1)
    _p(doc, CONCLUSION)

    doc.add_heading("参考文献", level=1)
    for r in [
        "[1] Zeng J. et al. WATSON. NDSS 2021. https://doi.org/10.14722/ndss.2021.24549",
        "[2] Shen M. et al. Captain. NDSS 2025. https://arxiv.org/abs/2404.14720",
        "[3] Lewis P. et al. RAG. NeurIPS 2020.",
        "[4] Pasquier T. et al. Practical Whole-System Provenance Tracing. OSDI 2018.",
    ]:
        _p(doc, r, size=10)

    pages, chars, imgs, tables = _estimate_pages(doc)
    if pages > PAGE_MAX:
        print(f"WARN: est {pages:.1f} pages > {PAGE_MAX}, trim figures/text")
    elif pages < PAGE_MIN:
        print(f"WARN: est {pages:.1f} pages < {PAGE_MIN}")

    doc.save(OUT)
    print(f"wrote {OUT}")
    print(f"est_pages={pages:.1f} chars={chars} imgs={imgs} tables={tables}")


if __name__ == "__main__":
    build()
