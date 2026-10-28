# -*- coding: utf-8 -*-
"""Refresh EI paper v3 with measured latency/token/multiseed/DARPA."""
import shutil
from docx import Document

SRC = r"f:\llm_trace_exp\LLM_Trace_EI_Conference_Paper_v2.docx"
OUT = r"f:\llm_trace_exp\LLM_Trace_EI_Conference_Paper_v3.docx"

REPL = [
    ("单战役冷启动约 15 s（n=1）", "C_08 P95 墙钟约 10.5 s（n=10）；单战役 tokens≈17648"),
    ("Token 计数待 engine 埋点", "Token 已埋点（P95 见 results_452_cost_qoa_summary.csv）"),
    ("multiseed（C_08，3 seeds）F1=1.0", "multiseed 全 20 战役×3 seeds：macro F1 0.92–0.96"),
    ("DARPA TC 试点已列入规划", "DARPA pilot 已跑 slice（F1_LLM≈0.06，非主结论）"),
]


def main():
    shutil.copy2(SRC, OUT)
    doc = Document(OUT)
    for para in doc.paragraphs:
        for a, b in REPL:
            if a in para.text:
                para.text = para.text.replace(a, b)
    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
