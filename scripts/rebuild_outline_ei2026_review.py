# -*- coding: utf-8 -*-
"""EI 2026 审稿报告写入写作大纲。"""
from __future__ import annotations

import os
from datetime import date

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_写作大纲与修改计划.docx")


def P(doc, text, bold=False):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(10.5)
    run.bold = bold


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2.5)
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run("LLM-Trace 论文写作大纲与修改总计划")
    tr.bold = True
    tr.font.size = Pt(16)
    P(doc, f"更新日期：{date.today().isoformat()}　|　目标投稿：EI 检索国际会议（EI 2026）")
    P(doc, "当前正稿：LLM_Trace_EI_Conference_Paper_v8.docx", bold=True)

    doc.add_heading("一、投稿定位", 1)
    P(doc, "类型：EI 会议系统/安全应用论文（非 SCI 期刊、非算法顶会）。")
    P(doc, "对象：应用层合规日志（堡垒机/4A/DB 审计），非 syscall 级 DARPA TC。")
    P(doc, "主 Claim：Text-to-SPL 可执行管线 + 单路径公平对比 F1 0.92→0.96 + FP 3168→4。")
    P(doc, "禁止：宣称 NDSS 系统级超越、大规模真实企业验证、通用溯源 SOTA。")

    doc.add_heading("二、v8 相对 v7 已落实项", 1)
    for x in [
        "Captain-SinglePath 单路径基线（F1=0.92，results_captain_singlepath.csv）",
        "表1 全闭包 / 表2 单路径分组对比",
        "Oracle 敏感性（GT 0.96 / 启发式 0.73 / 随机 0.57）",
        "DARPA 改为应用层 vs syscall 层次对照",
        "讨论节明确 EI 定位，弱化算法创新叙事",
    ]:
        P(doc, "☑ " + x)

    doc.add_heading("三、权威数字映射", 1)
    for line in [
        "results_431.csv → LLM-Trace F1=0.96",
        "results_captain_singlepath.csv → Captain-SinglePath F1=0.92",
        "results_oracle_sensitivity.csv → 链起点消融",
        "results_three_level_ablation.csv → L1/L2/L3",
        "results_441_stress_rag_prf_summary.csv → RAG 0.6→1.0",
        "results_452_pipeline_p95_ms_measured.csv → P95 10.51s",
        "results_darpa_tc_pilot.csv → F1≈0.057",
    ]:
        P(doc, line)

    doc.add_heading("四、EI 2026 审稿报告（Part 1）", 1)

    doc.add_heading("Summary", 2)
    P(
        doc,
        "本文提出 LLM-Trace，面向零信任终端应用层合规日志，以 RAG+Text-to-SPL 编译审计意图，"
        "并在 Captain 闭包上用 LLM 语义加权 MLE 单路径压缩咽喉节点 FP；"
        "贡献定位为离线 Tier-2/3 人机协同审计系统集成，而非通用溯源检测算法。",
    )

    doc.add_heading("Strengths", 2)
    P(
        doc,
        "（1）实验设计较 v7 前版本显著成熟：区分全闭包组与单路径公平组，"
        "Captain-SinglePath（F1=0.92）证明 LLM 在同等输出维度下仍有约 4 个百分点增益；"
        "机制上解释了 SIEM F1=0、WATSON FP 触顶、Captain Recall=1.0 的物理原因，"
        "基线不再是“稻草人堆砌”。",
    )
    P(
        doc,
        "（2）边界声明诚实且可检验：Oracle 敏感性（无 GT 链首时 F1 降至 0.73）"
        "与 DARPA syscall 切片（F1≈0.057）共同界定适用域为应用层语义日志；"
        "对 EI 工程类审稿人而言，这种“知道自己在哪有效”的论文可信度高于过度外推。",
    )
    P(
        doc,
        "（3）端到端可复现管线完整：Text-to-SPL ESR=100%、三级消融、成本 P95/Token、"
        "multiseed 与 CSV 溯源齐全，符合 EI 会议对“可落地原型+可复现实验”的偏好。",
    )

    doc.add_heading("Weaknesses (Critical)", 2)
    P(
        doc,
        "（W1，修订期可缓解）主实验仍仅 20 战役合成基准，无真实企业脱敏日志。"
        "对 EI 会议通常可接受，但若目标为 EI 检索期刊或偏应用型 SCI，"
        "审稿人可能要求至少 1 个真实日志切片或合作单位匿名案例；"
        "当前 DARPA 试点不能替代主实验支撑。",
    )
    P(
        doc,
        "（W2，非致命但需改表述）LLM 相对 Captain-SinglePath 的增益边际较小（0.92→0.96，FP 8→4）。"
        "在 §5.3 与摘要中不宜用“断层”“显著”等措辞；"
        "应强调增益发生在咽喉语义判别场景，并用 C_08 拓扑案例定性说明误剪枝差异。",
    )
    P(
        doc,
        "（W3，修订期可补）Captain-SinglePath 仅用 hub 惩罚最短路，"
        "未对比“规则加权最短路”或“基于事件类型先验的路径”等更强无 LLM 启发式；"
        "审稿人可能质疑 0.92 是否已是接近上界的弱基线。",
    )
    P(
        doc,
        "（W4，表述问题）全文图多达 10 幅（含 multiseed 热力图、ρ 曲线、分段延迟），"
        "部分与表2/表5 信息重复；EI 稿建议压至 6–7 图，把 multiseed 与 ρ 扫描合并进正文一句。",
    )
    P(
        doc,
        "（W5，一致性）表5 Oracle 中 GT 行写 F1=0.96 引用 results_431，"
        "而 results_oracle_sensitivity.csv 在简化重放下 GT 为 0.92；"
        "需在正文注明“完整 API 管线 vs 敏感性重放脚本”差异，避免数字自相矛盾。",
    )

    doc.add_heading("Rating（EI 2026）", 2)
    P(doc, "7/10（Weak Accept）。", bold=True)
    P(
        doc,
        "依据：作为 EI 系统应用论文，v8 在公平基线、机制解释、边界界定上已达投稿门槛；"
        "扣分主要来自合成数据依赖、LLM 增益幅度有限、以及图表仍偏密。"
        "若按算法顶会标准仅 5/10；按 EI 工程论文标准可接收。",
    )

    doc.add_heading("五、EI 2026 改稿建议（Part 2）", 1)

    doc.add_heading("问题根源", 2)
    P(
        doc,
        "W1 是数据获取成本问题，非方法错误；EI 会议可接受合成基准，但摘要/结论须避免“零信任终端普适有效”措辞。"
        "W2 是方法增益真实但幅度小，属于表述过度风险而非实验造假。"
        "W3 是基线设计仍可加强。"
        "W4/W5 属于排版与数字溯源问题，修订期内易修。",
    )

    doc.add_heading("可救性判断", 2)
    P(doc, "修订期内可解决：W2 措辞、W3 补 1 个更强无 LLM 基线、W4 删冗余图、W5 统一 Oracle 数字注释。")
    P(doc, "短期难彻底解决：W1 真实企业日志（除非合作方提供）；不应在 EI 稿中假装已有。")

    doc.add_heading("行动指南", 2)
    P(doc, "1. 摘要/结论：将 headline 改为“单路径公平对比 F1 0.92→0.96，FP 8→4”，弱化“碾压 Captain 0.059”。")
    P(doc, "2. 补基线（可选 P1）：Captain-SinglePath-Rule，按事件类型/特权操作规则加权最短路，预计 F1∈[0.92,0.94]。")
    P(doc, "3. 删图：multiseed 热力图、ρ-FP 曲线二选一保留；表5 Oracle 脚注说明 GT 0.96 来自 results_431 全 API 跑。")
    P(doc, "4. Rebuttal 预设：强调“应用层合规审计工作流原型+可复现基准”；DARPA 为层次对照非主实验。")
    P(doc, "5. 投稿前核对：目标会议是否 EI 检索、是否收 Security/Information Systems 主题、页数限制（通常 8–12 页）。")

    doc.add_heading("六、EI vs SCI 投稿说明", 1)
    P(
        doc,
        "当前 v8 按 EI 国际会议体例撰写（~12 页、图表密、工程贡献）。"
        "若改投 SCI 期刊（如 Applied Sciences、Future Generation Computer Systems 等 EI 收录刊），"
        "需扩写：相关工作+30%、增加算法伪代码、补真实/半真实数据集、英文全文、期刊参考文献格式。"
        "会议稿与期刊稿不可直接一稿多投。",
    )

    doc.add_heading("七、复现命令", 1)
    for c in [
        "python scripts/run_captain_singlepath_baseline.py",
        "python scripts/run_oracle_sensitivity.py",
        "python scripts/build_ei_v8.py",
    ]:
        P(doc, c)

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
