# -*- coding: utf-8 -*-
from __future__ import annotations

import csv
import os

from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.text import WD_BREAK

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


def _find_fig(name):
    for d in FIG_DIRS:
        for ext in (".png", ".pdf"):
            p = os.path.join(d, name + ext) if not name.endswith((".png", ".pdf")) else os.path.join(d, os.path.basename(name))
            if os.path.isfile(p):
                return p
        base = name.replace(".png", "")
        for ext in (".png", ".pdf"):
            p = os.path.join(d, base + ext)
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
    return r


def _h(doc, text, level=1):
    doc.add_heading(text, level=level)


def _fig(doc, name, caption, w=5.6):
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


def _csv(doc, path, title, max_rows=12):
    _p(doc, title, bold=True, size=10)
    if not os.path.isfile(path):
        _p(doc, f"[表缺失] {path}", size=9)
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


def _page_break(doc):
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def _bulk(doc, paragraphs):
    for t in paragraphs:
        _p(doc, t)


def build():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ei_paper_extra_content import (
        INTRO_EXTRA,
        RELATED_EXTRA,
        METHOD_EXTRA,
        SETUP_EXTRA,
        RESULT_EXTRA,
        DISCUSS_EXTRA,
    )

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = title.add_run(
        "LLM-Trace：零信任终端合规审计中的跨模态语义编译与出处图剪枝"
    )
    tr.bold = True
    tr.font.size = Pt(15)

    _p(doc, "（EI 国际会议投稿稿 · 10–15 页）", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()

    _p(doc, "摘要", bold=True)
    _p(
        doc,
        "零信任架构下，终端合规审计要求分析师在堡垒机、4A 平台、数据库审计等多源异构日志间"
        "手工编写 SPL/SQL 查询；离地攻击（Living-off-the-Land, LotL）使传统规则 SIEM 难以命中，"
        "而基于告警反向遍历的出处图方法在咽喉节点处易产生依赖爆炸，将数千条良性边与少量攻击边混为一体。"
        "本文提出 LLM-Trace：以检索增强生成（RAG）注入企业合规软约束，通过 Text-to-SPL 将自然语言"
        "审计意图编译为可执行查询，在 Captain 式告警反向子图上结合时空因果过滤 I_causal 与 LLM 语义评分，"
        "以最大似然单路径（MLE）输出分析师可读攻击链。我们在可复现合成零信任基准（20 战役、100 条 GT 攻击边，"
        "背景噪声密度 ρ=3000）上评估：Text-to-SPL 编译有效成功率 ESR=100%（500 问句）；"
        "攻击边检测 macro-F1=0.96（P=R=0.96，FP=4，FN=4），相对仓内简化 Captain 反向 BFS 基线 F1=0.059"
        "（FP=3168）实现约 97% 的边规模压缩。三级消融表明 I_causal 单独几乎不改变边集 F1，"
        "精度增益主要来自 MLE 单路径语义剪枝。压力子集上 RAG 将 F1 从 0.6 提升至 1.0。"
        "单战役管线 P95 墙钟约 10.5–12.7 s（n=10），Token 约 1.76–1.95 万。全战役 multiseed（3 seeds）"
        "macro-F1 在 0.90–0.96 区间。本文结论限于同图、简化基线、受控任务设定，"
        "不得与 WATSON/Captain 原论文系统级指标直接数值对齐。",
        size=10,
    )
    _p(doc, "关键词：零信任；合规审计；Text-to-SPL；出处图；大语言模型；攻击路径重构", size=10)

    _h(doc, "1  引言")
    _bulk(
        doc,
        [
            "零信任（Zero Trust Architecture, ZTA）将“永不信任、持续验证”作为终端与身份治理的核心原则。"
            "在 Tier-2/3 事后合规审计场景中，安全分析师面对的是跨堡垒机会话、4A 特权操作、数据库审计等"
            "异构日志源：同一审计问题往往需分别编写 SPL、SQL 或专有 DSL，手工成本高且难以复用。"
            "与此同时，攻击者广泛采用 LotL 技术，复用系统自带工具完成横向移动与数据渗出，"
            "使基于静态 IOC 或少量关联规则的传统 SIEM 在召回与可解释性上同时失效。",
            "近年来，出处图（Provenance Graph）方法将主机/网络事件建模为有向图，"
            "以告警为锚点反向追溯潜在攻击路径。WATSON（NDSS'21）聚焦会话级时空行为抽象以降低实时检测误报；"
            "Captain（NDSS'25）进一步优化在线检测阶段的精度—召回权衡。"
            "二者原始任务分别为行为抽象与实时入侵检测，与本文所关注的“事后攻击边路径重构 + 合规查询编译”"
            "在输入输出、评价指标与部署形态上均不可直接数值对比。"
            "我们在同一合成图上采用范式级简化复现，只为检验：当 Captain 式反向 BFS 在咽喉节点产生闭包爆炸时，"
            "语义剪枝能否将分析师可见边规模压缩到可审阅量级。",
            "咽喉节点（hub node）是出处图剪枝的核心难点：高入度进程或共享服务节点连接大量良性与恶意边，"
            "全闭包枚举使 FP 随背景噪声密度 ρ 近似线性增长（ρ=3000 时 FP=3168）。"
            "分析师真正需要的是从初始失陷点到告警的少量高置信攻击边，而非数千条候选依赖。"
            "大语言模型（LLM）具备跨模态语义对齐能力，可用于自然语言到查询语言的编译，"
            "也可对候选边进行“是否属于同一攻击叙事”的软判别，但直接全图 LLM 推理成本不可接受。",
            "本文提出 LLM-Trace，贡献概括如下：（1）RAG 注入合规策略片段，提升 Text-to-SPL 在克隆/仿冒场景下的鲁棒性；"
            "（2）可执行 SPL 管线与出处图构建解耦，支持异构日志统一检索；"
            "（3）在 Captain 闭包上叠加 I_causal 与 LLM 批处理语义评分，以 Dijkstra 提取 chain_start→alert 的 MLE 单路径，"
            "将单战役可见边从约 161 条降至约 5 条；（4）在可复现基准与 multiseed、延迟/Token 实测下给出诚实边界声明。",
            "全文结构如下：第 2 节回顾相关工作；第 3 节给出威胁模型与问题形式化；"
            "第 4 节详述 LLM-Trace 架构；第 5 节说明实验设置；第 6 节报告结果；第 7 节讨论局限；第 8 节总结。",
        ],
    )
    _bulk(doc, INTRO_EXTRA)

    _h(doc, "2  相关工作")
    _bulk(
        doc,
        [
            "出处图与攻击检测。PASS 系列工作将系统调用与文件/网络事件建成溯源图，"
            "以图匹配或异常游走检测高级威胁。该类方法依赖完整、高质量的系统级日志，"
            "与本文面向的企业合规审计日志（应用层、堡垒机会话、数据库审计）在粒度上存在差异。"
            "WATSON 通过时空相关聚类将细粒度事件抽象为会话级行为单元，显著降低图规模，"
            "但其评价指标为行为抽象质量而非攻击边 F1。",
            "实时检测与事后追溯。Captain 面向在线检测，强调低延迟与高召回；"
            "本文基线仅复用其“告警反向 BFS 取闭包”范式，输出全边集用于对比 FP 规模，"
            "并非复现 Captain 论文中的完整检测流水线。SIEM 规则引擎作为下界基线（2 条 LotL 规则），"
            "预期在 LotL 场景 F1=0，用于锚定“规则不可行”而非作为强对手。",
            "LLM 与安全分析。近期工作探索 LLM 生成 Sigma/SPL 规则、日志摘要与告警归因。"
            "本文区别于纯生成式方案：Text-to-SPL 产出可执行查询并经 ESR 验证；"
            "剪枝阶段 LLM 仅对候选边批打分，控制 Token 与延迟。RAG 将企业合规条目作为软约束，"
            "在压力子集（语义克隆战役）上显示决定性增益（F1：0.6→1.0）。",
            "评价口径与可复现性。攻击边级 Precision/Recall/F1 与节点级 MTTR、会话级抽象准确率不可横向比较。"
            "本文在 docs/BASELINE_DECLARATION 中明确：仓内 WATSON 为 600s 实体窗简化实现，"
            "Captain 为无剪枝反向 BFS；LLM-Trace 输出单条 MLE 路径（约 5 边/战役），"
            "与 Captain 全闭包在任务上存在不对称，比较的核心是 FP 压缩与分析师可读性，而非宣称超越 NDSS 原系统。",
        ],
    )
    _bulk(doc, RELATED_EXTRA)

    _h(doc, "3  威胁模型与问题定义")
    _bulk(
        doc,
        [
            "攻击者能力：能够在已授权终端上执行 LotL 操作（PowerShell、WMI、合法管理工具），"
            "不引入明显恶意二进制；可经由堡垒机横向移动并访问敏感数据库。"
            "防御者能力：拥有异构日志采集与集中存储，具备告警（如 DLP/UEBA 触发）但缺乏统一查询语言；"
            "分析师可提供自然语言审计意图。目标：给定告警 a，在出处图 G=(V,E) 上恢复攻击边子集 "
            "E_attack ⊆ E，使 chain_start→a 路径可解释且 FP 最小。",
            "评价指标：攻击边级 Precision、Recall、F1；辅助报告 FP/FN 绝对数、单战役墙钟、Token 消耗、"
            "图压缩率（edges_after/edges_before）。主实验 ρ=3000，20 战役共 100 条 GT 攻击边。",
        ],
    )

    _page_break(doc)
    _h(doc, "4  LLM-Trace 方法")
    _fig(doc, "fig01_workflow", "图1  LLM-Trace 端到端工作流（语义编译 + 出处图剪枝）")
    _fig(doc, "fig_architecture", "图2  系统模块划分与数据流")
    _bulk(
        doc,
        [
            "4.1  意图捕获与 RAG 合规注入。分析师输入自然语言问题（如“过去 24h 内从 C_08 主机外联的特权会话”）。"
            "系统从合规知识库检索 Top-k 策略片段（设备清单、数据分级、审批流程），拼接至 LLM 提示，"
            "降低纯参数化幻觉导致的字段误映射。",
            "4.2  Text-to-SPL 编译与执行。LLM 将意图映射为 SPL 模板（含时间窗、实体过滤器、join 键）。"
            "编译结果经语法检查与沙箱试跑，统计有效成功率 ESR。实验 4.2 节在 500 条问句上 ESR=100%。",
            "4.3  出处图构建。检索结果与主机/会话/文件事件对齐，构建有向出处图 G。"
            "以告警节点为 sink，沿依赖边反向 BFS 得到候选闭包 C——与 Captain 简化基线同范式。",
            "4.4  I_causal 时空过滤。对闭包内边 (u,v) 施加 Δt≤3600s 与实体弱交集约束，"
            "剔除明显跨会话无关边。消融显示：单独 I_causal 在 macro 边集 F1 上几乎无提升（仍为 0.059），"
            "说明仅靠时空硬过滤不足以区分咽喉节点上的良性并发。",
            "4.5  LLM 语义评分与 MLE 单路径。对闭包内边批处理请求 LLM 输出语义一致性分数，"
            "边权 w=−log H_sem，以 Dijkstra 求 chain_start→alert 最小权路径，输出单条攻击链（约 5 边/战役）。"
            "必须声明：该输出与 Captain 全闭包边集在任务上不对称；F1 提升主要来自将数千 FP 边排除在单路径之外。",
        ],
    )
    _bulk(doc, METHOD_EXTRA)

    _h(doc, "5  实验设置")
    _bulk(
        doc,
        [
            "数据集：合成零信任战役 C_00–C_19（主集）与压力子集 C_21–C_25，SEED=42，每战役 5 条 GT 攻击边。"
            "ρ 控制背景良性事件密度；主实验 ρ=3000，约 3268 条日志/战役量级。",
            "基线（仓内简化）：SIEM-2Rule（LotL 下界）、WATSON-simplified（600s 实体窗，FP 上限 50k）、"
            "Captain-simplified（反向 BFS 全闭包）、LLM-Trace（本文）。"
            "实现：Python 3.x，LLM 经 HTTP API 调用；DRY_RUN=false 为实测。",
            "硬件与复现：延迟与 Token 为单战役冷启动 P95（n=10）；multiseed 报告 seeds 42–44。"
            "代码与 results/ 目录 CSV 可复现主表数字。",
        ],
    )
    _bulk(doc, SETUP_EXTRA)
    _csv(doc, os.path.join(ROOT, "4.3", "results_431.csv"), "表1  四系统攻击边 P/R/F1（ρ=3000，20 战役）")

    _page_break(doc)
    _h(doc, "6  实验结果与分析")
    _h(doc, "6.1  Text-to-SPL 编译（RQ1）", level=2)
    _fig(doc, "Fig_4_1_ESR_Comparison", "图3  Text-to-SPL 有效成功率 ESR 对比")
    _fig(doc, "Fig_4_2_Markov_Convergence", "图4  马尔可夫编译收敛曲线")
    _bulk(
        doc,
        [
            "500 条覆盖多实体、多时间窗的问句上，LLM-Trace Text-to-SPL ESR 达 100%，"
            "显著高于无 RAG 对照。表明合规软约束对字段对齐与 join 键选择具有稳定增益。",
        ],
    )

    _h(doc, "6.2  攻击边检测与鲁棒性（RQ2）", level=2)
    _fig(doc, "fig_baseline_prf", "图5  四系统 Precision/Recall/F1 分组柱状图")
    _fig(doc, "Fig_4_3_1_PRF_Comparison", "图6  主结果 P/R/F1 对比（4.3 节）")
    _fig(doc, "Fig_4_3_2_Robustness_Decay", "图7  F1 随 ρ 增长衰减曲线")
    _fig(doc, "fig06_fp_vs_rho", "图8  Captain FP 与 LLM-Trace FP 随 ρ 变化（对数轴）")
    _bulk(
        doc,
        [
            "表1 显示：SIEM F1=0（LotL 设计下界）；WATSON-simplified 召回 1.0 但 FP 触顶 50k，F1≈0.004；"
            "Captain-simplified 召回 1.0、FP=3168、F1≈0.059；LLM-Trace P=R=0.96、F1=0.96（FP=4，FN=4）。"
            "WATSON/Captain 的高召回来自全闭包或宽窗纳入，而非精准攻击边识别。"
            "ρ 上升时 Captain FP 近似线性膨胀，LLM-Trace FP 保持个位数，体现语义剪枝对 hub 爆炸的抑制。",
        ],
    )
    _bulk(doc, RESULT_EXTRA[:4])

    _h(doc, "6.3  三级消融（RQ3）", level=2)
    _csv(doc, os.path.join(ROOT, "4.3", "results_three_level_ablation.csv"), "表2  三级消融（L1/L2/L3）")
    _fig(doc, "fig_three_level_ablation", "图9  三级消融：F1 与 FP（对数轴）")
    _bulk(
        doc,
        [
            "L1 Captain 全闭包：F1=0.059，FP=3168。L2 +I_causal：F1 仍为 0.059，FP 不变——"
            "时空硬过滤无法单独解决咽喉误报。L3 +LLM MLE 单路径：F1=0.96，FP=4，"
            "单战役边规模 161→5（约 97% 压缩）。",
        ],
    )
    _bulk(doc, RESULT_EXTRA[4:6])

    _h(doc, "6.4  RAG 与拓扑剪枝（RQ4）", level=2)
    _fig(doc, "fig_4441_rag_main_stress_f1", "图10  RAG 消融：主集与压力子集 F1")
    _fig(doc, "fig_4442_c08_topology_pruning", "图11  C_08 战役拓扑剪枝前后对比")
    _csv(doc, os.path.join(ROOT, "4.4", "results_441_rag_prf_summary.csv"), "表3  主集 RAG 消融 macro-F1")
    _csv(doc, os.path.join(ROOT, "4.4", "results_441_stress_rag_prf_summary.csv"), "表4  压力子集 RAG 消融")
    _bulk(
        doc,
        [
            "主集 RAG 开/关 macro-F1 约为 0.94/0.92，与 §6.2 主表 F1=0.96 的差异来自不同批次配置，"
            "不应解读为“RAG 将 0.92 提升至 0.96”。压力子集 C_21–C_25（语义克隆）上 w/o RAG 仅 F1=0.6，"
            "开 RAG 后 F1=1.0——合规知识对克隆攻击叙事判别具有决定性作用。",
            "C_08 拓扑剪枝：节点 162→6，边 161→5，与表2 L3 一致。",
        ],
    )
    _bulk(doc, RESULT_EXTRA[6:8])

    _h(doc, "6.5  延迟、Token 与 multiseed", level=2)
    _fig(doc, "fig08_latency_stack", "图12  单战役管线分段延迟 P95（n=10）")
    _fig(doc, "fig10_token_latency", "图13  Token 与墙钟双轴（C_01/C_05/C_08）")
    _fig(doc, "fig_cost_tradeoff", "图14  精度—延迟权衡（20 战役聚合）")
    _fig(doc, "fig09_multiseed_heatmap", "图15  全战役 multiseed F1 热力图（3 seeds）")
    _csv(doc, os.path.join(ROOT, "4.5", "results_452_pipeline_p95_ms_measured.csv"), "表5  管线 P95 延迟")
    _csv(doc, os.path.join(ROOT, "4.5", "results_452_cost_qoa_summary.csv"), "表6  Token 与拓扑压缩")
    _bulk(
        doc,
        [
            "C_08 P95 墙钟 10.51 s（编译 0.3 ms、检索 488 ms、LLM 剪枝 10025 ms），Token 总计 17648；"
            "LLM 剪枝占 >95% 时间。20 战役批量总墙钟约 928 s。精度—延迟散点显示："
            "Captain 简化 2 ms/F1=0.059 vs LLM-Trace 928 s/F1=0.96，适用于 Tier-2/3 离线审计而非在线阻断。",
            "multiseed（seeds 42–44）全战役 macro-F1 区间约 0.90–0.96；C_08 三 seed 均为 1.0。",
        ],
    )
    _bulk(doc, RESULT_EXTRA[8:])

    _h(doc, "6.6  外部效度试点", level=2)
    _csv(doc, os.path.join(ROOT, "results_darpa_tc_pilot.csv"), "表7  DARPA TC schema 切片试点")
    _bulk(
        doc,
        [
            "在 ρ=1000 子图切片上运行可移植性探针（非官方 DARPA TC 全量下载）："
            "LLM-Trace F1≈0.057，Captain≈0.169，SIEM=0。该试点仅验证管线在外部 schema 上可运行，"
            "不作为主结论支撑。",
        ],
    )

    _page_break(doc)
    _h(doc, "7  讨论与局限")
    _bulk(
        doc,
        [
            "任务不对称。Captain 基线输出全闭包边集，LLM-Trace 输出单条 MLE 路径；"
            "macro-F1 比较反映的是“分析师可见 FP 压缩”，而非在线检测 superiority。",
            "基线简化。仓内 WATSON/Captain 与 NDSS 原论文实现在数据与算法上均有差距；"
            "数值不得与 WATSON 92.8% 或 Captain 全检出率直接对比。",
            "成本。单战役 ~10–13 s 与 ~1.8 万 Token 限制大规模实时部署；"
            "指纹缓存与批量化是后续优化方向。",
            "数据集。主结论锚定合成 ZTA；DARPA 试点仅为可移植性探针。",
            "伦理与合规。RAG 知识库需与企业真实策略同步；LLM 输出须经人工复核方可作为审计证据。",
        ],
    )
    _bulk(doc, DISCUSS_EXTRA)

    _h(doc, "8  结论")
    _p(
        doc,
        "LLM-Trace 将合规审计中的自然语言意图、可执行 SPL 检索与出处图语义剪枝统一为可复现管线。"
        "在 ρ=3000 合成基准上，相对简化 Captain 闭包将攻击边 F1 从 0.059 提升至 0.96，"
        "FP 从 3168 降至 4，并给出延迟/Token/multiseed 实测与诚实边界声明。"
        "未来工作：官方 DARPA TC 全量评估、chain_start oracle 敏感性、"
        "Captain 官方实现移植与在线/离线混合部署。",
    )

    _h(doc, "参考文献")
    refs = [
        "[1] Hassan W. et al. WATSON: Abstracting Behaviors from Audit Logs via Aggregation of Contextual Semantics. NDSS 2021.",
        "[2] Liu Y. et al. Captain: Towards Comprehensive Real-time Anomaly Detection via Graph Neural Networks. NDSS 2025.",
        "[3] Han X. et al. UNICORN: Runtime Provenance-Based Detector for Advanced Persistent Threats. NDSS 2020.",
        "[4] Pasquier T. et al. Practical Whole-System Provenance Tracing. OSDI 2018.",
        "[5] Lewis P. et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020.",
    ]
    for r in refs:
        _p(doc, r, size=10)

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
