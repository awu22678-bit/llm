# -*- coding: utf-8 -*-
from docx import Document

SRC = r"f:\llm_trace_exp\LLM_Trace_Revised_Draft.docx"
OUT = r"f:\llm_trace_exp\LLM_Trace_Revised_Draft_final.docx"

REPLACEMENTS = [
    (
        "在定制化异构对抗数据集上，ρ=3000 时 LLM-Trace 攻击边还原 F1=0.96",
        "在合成零信任基准（20 战役，ρ=3000）上，LLM-Trace 攻击边 F1=0.96（相对仓内简化 Captain 基线 0.059；非对 NDSS 原文的复现对比）",
    ),
    (
        "表 4-4-1：LLM-Trace F1=0.96 @ ρ=3000。Fig 4-4-1/4-4-2。ρ=10000 时 F1=0.92。",
        "表 4-4-1 汇总同图对比：SIEM F1=0（LotL 下界）；WATSON 简化 F1≈0.004（≠原文 92.8%）；Captain 简化 F1≈0.059（FP=3168）；LLM-Trace F1=0.96（FP 3168→4）。不得表述为超越 WATSON/CAPTAIN 原文。Fig 4-4-1/4-4-2。",
    ),
    (
        "始终未能跨越异构数据检索的技术壁垒",
        "在异构 Schema 映射与事后边级定责上仍依赖分析师手工 SPL/SQL",
    ),
    (
        "但这些方案仍未从根本上解决事后定责推演的断层问题",
        "WATSON/Captain 原文任务分别为行为抽象与实时检测，与本文事后边重构不可数值对齐",
    ),
]


def main():
    doc = Document(SRC)
    for para in doc.paragraphs:
        for old, new in REPLACEMENTS:
            if old in para.text:
                para.text = para.text.replace(old, new)
    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
