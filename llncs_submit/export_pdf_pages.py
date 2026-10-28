# -*- coding: utf-8 -*-
import sys
import zipfile
from pathlib import Path

root = Path(r"F:\llm_trace_exp\llncs_submit")
zpath = root / "ISPEC2026_v35_LNCS_Overleaf.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for name in ["paper_v35_lncs.tex", "llncs.cls", "main.tex", "build_lncs_from_docx.py"]:
        p = root / name
        if p.exists():
            z.write(p, name)
print("zip", zpath, zpath.stat().st_size)

docx = Path(r"F:\llm_trace_exp\LLM_Trace_ISPEC2026_Paper_v35_EN.docx")
pdf = root / "v35_word_lncs_margins.pdf"

try:
    import win32com.client
except ImportError:
    import subprocess

    subprocess.check_call([sys.executable, "-m", "pip", "install", "pywin32", "-q"])
    import win32com.client

word = win32com.client.Dispatch("Word.Application")
word.Visible = False
try:
    doc = word.Documents.Open(str(docx))
    # A4 points; LNCS-like text area ~122x193 mm
    for i in range(1, doc.Sections.Count + 1):
        ps = doc.Sections(i).PageSetup
        ps.PageWidth = 595.35
        ps.PageHeight = 841.9
        mm = 2.834645669
        ps.LeftMargin = 44 * mm
        ps.RightMargin = 44 * mm
        ps.TopMargin = 52 * mm
        ps.BottomMargin = 52 * mm
    doc.ExportAsFixedFormat(
        OutputFileName=str(pdf),
        ExportFormat=17,
        OpenAfterExport=False,
        OptimizeFor=0,
        CreateBookmarks=0,
    )
    pages = doc.ComputeStatistics(2)
    print("WORD_PAGES", pages)
    print("PDF", pdf, pdf.stat().st_size if pdf.exists() else 0)
    doc.Close(False)
finally:
    word.Quit()
