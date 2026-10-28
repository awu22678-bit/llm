# -*- coding: utf-8 -*-
"""生成唯一写作总纲 Word：修改计划 + 章节规划 + 实验清单 + 待办状态。"""
from __future__ import annotations

import os
from datetime import date

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_写作大纲与修改计划.docx")


def H(doc, text, level=1):
    return doc.add_heading(text, level=level)


def P(doc, text, bold=False):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(10.5)
    run.bold = bold
    return r


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2.5)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run("LLM-Trace 论文写作大纲与修改总计划")
    tr.bold = True
    tr.font.size = Pt(16)
    P(doc, f"更新日期：{date.today().isoformat()}　|　投稿：EI 检索国际会议（在投）", bold=False)
    P(doc, "本文档为唯一写作母版；下一版目标稿：v4（勿直接投 v2/v3/15p）。", bold=True)

    H(doc, "一、定位与 Claim 边界（必读）", 1)
    P(doc, "1. 本文做：合成 ZTA 靶场上的 Text-to-SPL + Captain 闭包上 LLM 语义 MLE 单路径。")
    P(doc, "2. 不做：NDSS'21 WATSON / NDSS'25 CAPTAIN 官方复现；不得写超越 92.8% 或全检出。")
    P(doc, "3. 主 F1=0.96 来自 results_431（四系统同跑）；RAG 主集 0.94/0.92 为另一配置，不可混写。")
    P(doc, "4. 三级消融：L1/L2 边集 F1≈0.059；L3 MLE 单路径 F1=0.96；增益来自单路径非 I_causal alone。")
    P(doc, "5. Captain 输出全闭包 vs LLM 输出单路径——任务不对称须在 §4 披露。")

    H(doc, "二、P0–P2 修改计划", 1)
    H(doc, "P0 投稿前（已完成/持续）", 2)
    for x in [
        "摘要/结论：vs 简化范式基线；非 NDSS 复现",
        "§4.1 基线条目 + §5.4 外部效度",
        "F1 口径统一（METRICS_F1_MTTR.md）",
        "三级消融表 results_three_level_ablation.csv",
        "删除 93.6% 等陈旧数字",
    ]:
        P(doc, "☑ " + x)

    H(doc, "P1 提接受率（已完成）", 2)
    for x in [
        "Token 埋点：LLM_USAGE；C_08 P95 tokens≈17648",
        "latency n=10 P95：C_08 total≈10.51s（results_452_pipeline_p95_ms_measured.csv）",
        "全战役 multiseed：seeds 42–44 macro F1 0.92–0.96",
        "DARPA pilot：results_darpa_tc_pilot.csv（slice，非官方 TC）",
        "链起点 oracle 敏感性（待补）",
    ]:
        P(doc, "☑ " + x if "待补" not in x else "□ " + x)

    H(doc, "P2 增强", 2)
    for x in [
        "官方 CAPTAIN 移植或 documented failure",
        "DARPA TC 真实 JSON 下载替换 pilot slice",
        "ρ=10⁵ 多 seed",
    ]:
        P(doc, "□ " + x)

    H(doc, "三、论文章节写作规划（EI 6 页结构）", 1)
    sections = [
        ("摘要", "背景1句+方法2句+结果1句；含 ESR 100%、F1 0.96、非 NDSS 复现声明"),
        ("1 引言", "LotL+异构+咽喉爆炸；贡献4条；勿写断层优势"),
        ("2 方法与威胁模型", "图1 架构；RAG/Text-to-SPL/剪枝；MLE 单路径；trade-off"),
        ("3 实验设置", "合成基准规模；简化基线表；评测任务边界"),
        ("4.1 端到端", "表1 results_431；图2 PRF；四系统解读"),
        ("4.2 三级消融", "表2 three_level；图3；边规模 97% 压缩"),
        ("4.3 RAG", "主集 0.94/0.92；压力 0.6→1.0；表3"),
        ("4.4 成本", "928s vs 2ms；Token；n=10 P95；图4"),
        ("4.5 外部效度", "DARPA pilot；multiseed；oracle 规划"),
        ("5 结论", "原型+FP 压缩；局限四条"),
    ]
    for name, brief in sections:
        P(doc, f"【{name}】{brief}", bold=True)

    H(doc, "四、图表与 CSV 权威映射", 1)
    mapping = [
        ("fig_architecture.png", "图1 架构"),
        ("fig_baseline_prf.png", "图2 四系统 PRF"),
        ("fig_three_level_ablation.png", "图3 三级消融"),
        ("fig_cost_tradeoff.png", "图4 成本权衡"),
        ("results_431.csv", "主表 F1=0.96"),
        ("results_three_level_ablation.csv", "三级消融"),
        ("results_441_stress_rag_prf_summary.csv", "RAG 压力集"),
        ("results_452_cost_qoa_summary.csv", "单战役成本"),
        ("results_441_multiseed_summary.csv", "multiseed"),
        ("results_darpa_tc_pilot.csv", "DARPA pilot"),
    ]
    for path, role in mapping:
        P(doc, f"{path} → {role}")

    H(doc, "五、基线四系统（写作时引用）", 1)
    P(doc, "SIEM：2 规则下界，LotL→F1=0。WATSON：600s 实体窗，≠92.8%。Captain：反向 BFS，≠DARPA 全检出。LLM-Trace：MLE 单路径。")

    H(doc, "六、复现命令", 1)
    cmds = [
        "python scripts/run_three_level_ablation.py",
        "set DRY_RUN=false & set PIPELINE_452_N=10 & python 4.5/run_452_pipeline_bench.py",
        "set DRY_RUN=false & set MULTISEED_CIDS=ALL & python 4.4/run_44_multi_seed_full.py",
        "python tools/run_darpa_tc_pilot.py",
        "python 4.5/run_452_token_qoa_summary.py",
        "python scripts/build_ei_conference_paper.py",
    ]
    for c in cmds:
        P(doc, c)

    H(doc, "七、审稿预判与 Rebuttal", 1)
    P(doc, "弱项：合成数据、oracle 链起点、Token、multiseed、DARPA 真实数据。")
    P(doc, "Rebuttal 核心句：同图同 GT 范式级对照；F1 增益=闭包 FP 压缩；非系统级 SOTA 声明。")

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
