# -*- coding: utf-8 -*-
"""Apply round-1 reviewer fixes to EI paper docx."""
from docx import Document

SRC = r"f:\llm_trace_exp\LLM_Trace_EI_Conference_Paper.docx"
OUT = r"f:\llm_trace_exp\LLM_Trace_EI_Conference_Paper_v2.docx"

ADD_AFTER_451 = (
    "链起点敏感性（规划）：当前 MLE 以 GT 链首节点 v1 为源点；"
    "修订版将补充以告警反向 BFS 叶节点启发式为源点的对比，量化 oracle 信息对 F1 的影响上界。"
)

REVIEW_FIX_INTRO = (
    "本文不声称复现或超越 NDSS'21 WATSON（行为抽象 F1≈92.8%）"
    "或 NDSS'25 CAPTAIN（DARPA 全检出）；所有四系统数字均为同合成图、同 GT 攻击边指标下的范式级对照。"
)


def main():
    doc = Document(SRC)
    for para in doc.paragraphs:
        if "WATSON（NDSS'21）解决会话级" in para.text and REVIEW_FIX_INTRO not in para.text:
            para.text = para.text + REVIEW_FIX_INTRO
        if "DARPA TC E3 最小试点已列入规划" in para.text:
            para.text = para.text + " " + ADD_AFTER_451
    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
