# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_EI_Conference_Paper_v4.docx")

def _p(doc, text, bold=False, size=10.5, align=None):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    if align:
        r.alignment = align

def _fig(doc, name, caption, w=5.4):
    path = None
    for d in [os.path.join(ROOT, "figures", "paper"), os.path.join(ROOT, "figures"), os.path.join(ROOT, "4.4")]:
        p = os.path.join(d, name)
        if os.path.isfile(p):
            path = p
            break
    if not path:
        _p(doc, f"[图缺失] {name}", size=9)
        return
    doc.add_picture(path, width=Inches(w))
    c = doc.add_paragraph(caption)
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if c.runs:
        c.runs[0].font.size = Pt(9)
    doc.add_paragraph()

def _table_from_data(doc, title, headers, rows):
    _p(doc, title, bold=True, size=10.5)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        t.rows[0].cells[j].text = str(h)
    for i, row in enumerate(rows, 1):
        for j, val in enumerate(row):
            t.rows[i].cells[j].text = str(val)
    doc.add_paragraph()

def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.5)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run("LLM-Trace：面向零信任终端合规审计的安全语义编译与出处图剪枝")
    tr.bold, tr.font.size = True, Pt(15)
    _p(doc, "（投稿：EI 检索国际会议）", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()

    _p(doc, "摘要", bold=True)
    _p(doc, "零信任架构下，终端合规审计要求分析师在堡垒机、4A 平台等多源异构日志间手工编写 SPL/SQL 查询；离地攻击（LotL）使传统规则 SIEM 难以命中，而基于告警反向遍历的出处图方法在咽喉节点处易产生依赖爆炸，将数千条良性边与少量攻击边混为一体。本文提出 LLM-Trace：以检索增强生成（RAG）注入企业合规软约束，通过 Text-to-SPL 将自然语言编译为可执行查询，并在 Captain 式告警反向子图上结合时空因果过滤与 LLM 语义评分，以最大似然单路径（MLE）输出分析师可读的攻击链。在可复现合成零信任基准（20 战役、ρ=3000）上，Text-to-SPL 编译有效成功率达 100%；攻击边检测 macro-F1 达 0.96（FP=4），相对仓内简化 Captain 反向 BFS 基线（F1=0.059，FP=3168）实现约 97% 的边规模压缩。三级消融表明精度增益主要来自 MLE 单路径语义剪枝。单战役管线 P95 墙钟约 10.5 s。本文结论限于同图、简化基线与单路径输出任务设定，不与原论文系统级指标直接数值对齐。")
    _p(doc, "关键词：零信任；合规审计；Text-to-SPL；出处图；大语言模型", size=10)

    doc.add_heading("1  引言", level=1)
    _p(doc, "零信任（Zero Trust Architecture, ZTA）将“永不信任、持续验证”作为终端与身份治理的核心原则。在 Tier-2/3 事后合规审计场景中，安全分析师面对的是跨堡垒机会话、4A 特权操作、数据库审计等异构日志源：同一审计问题往往需分别编写 SPL、SQL 或专有 DSL，手工成本高且难以复用。与此同时，攻击者广泛采用 LotL 技术，复用系统自带工具完成横向移动与数据渗出，使基于静态 IOC 或少量关联规则的传统 SIEM 在召回与可解释性上同时失效。")
    _p(doc, "现有出处图（Provenance Graph）方案存在结构性限制：(i) WATSON 类行为抽象优化会话级单元，评价指标非攻击边 F1；(ii) Captain 类反向 BFS 输出全闭包边集，当背景噪声密度 ρ=3000 时，咽喉节点（Hub nodes）并发会导致误报边（FP）爆炸至数千条，分析师不可审阅；(iii) 纯 LLM 生成查询缺乏可执行校验，字段误映射容易导致检索失败。三者均未同时解决「可编译检索 + 闭包 FP 压缩 + 攻击边定责」的问题。")
    _p(doc, "本文提出 LLM-Trace，以「安全语义编译」统摄 RAG 合规注入、Text-to-SPL 与出处图剪枝。主要贡献如下：（1）提出 Text-to-SPL 编译管线，500 问句 ESR 达 100%；（2）在 Captain 闭包上叠加时空过滤与 LLM 批处理语义评分，以 Dijkstra 提取单条 MLE 攻击路径，将单战役可见边从约 161 条降至约 5 条；（3）在可复现基准上给出诚实的边界声明与成本实测。")

    doc.add_heading("2  相关工作", level=1)
    _p(doc, "出处图与攻击检测。PASS 系列工作将系统调用与文件/网络事件建成溯源图。该类方法依赖完整、高质量的系统级日志，与本文面向的企业合规审计日志在粒度上存在差异。WATSON 通过时空相关聚类将细粒度事件抽象为会话级行为单元，显著降低图规模，但其评价指标为行为抽象质量而非攻击边 F1。")
    _p(doc, "实时检测与事后追溯。Captain 面向在线检测，强调低延迟与高召回；本文基线仅复用其“告警反向 BFS 取闭包”范式，输出全边集用于对比 FP 规模，并非复现 Captain 论文中的完整检测流水线。")
    _p(doc, "LLM 与安全分析。近期工作探索 LLM 生成 Sigma/SPL 规则。本文区别于纯生成式方案：Text-to-SPL 产出可执行查询并经 ESR 验证；剪枝阶段 LLM 仅对候选边批打分，控制 Token 与延迟。")

    doc.add_heading("3  方法与威胁模型", level=1)
    _fig(doc, "fig_architecture.png", "图1  LLM-Trace 总体架构与四段流水线")
    _p(doc, "威胁模型：攻击者能够在已授权终端上执行 LotL 操作，不引入明显恶意二进制；防御者拥有异构日志与 UEBA/DLP 告警，分析师可提供自然语言审计意图。目标：给定告警 a，在出处图 G=(V,E) 上恢复攻击边子集，使 chain_start→a 路径可解释且 FP 最小。")
    _p(doc, "LLM-Trace 分四段流水线（图1）：")
    _p(doc, "（1）意图捕获与 RAG 合规注入。系统从合规知识库检索 Top-k 策略片段，拼接至 LLM 提示，降低幻觉导致的字段误映射。")
    _p(doc, "（2）Text-to-SPL 编译与执行。LLM 将意图映射为 SPL 模板。编译结果经语法检查与沙箱试跑，返回行数<10^5 视为成功。")
    _p(doc, "（3）出处图构建与 Captain 闭包。以告警节点为 sink，沿依赖边反向 BFS 得到候选闭包 C——与 Captain 简化基线同范式。")
    _p(doc, "（4）时空过滤与 MLE 单路径。对闭包内边施加 Δt≤3600s 过滤。随后对闭包内边批处理请求 LLM 输出语义一致性分数，边权 w=−log H_sem，以 Dijkstra 求 chain_start→alert 最小权路径，输出单条攻击链。")

    doc.add_heading("4  实验设置", level=1)
    _p(doc, "数据集：合成零信任战役 C_00–C_19（主集）与压力子集 C_21–C_25，SEED=42，每战役 5 条 GT 攻击边。主实验 ρ=3000，约 3268 条日志/战役。")
    _p(doc, "基线（仓内简化实现，均在同一张出处图上运行以保证可比性）：")
    _p(doc, " - SIEM-2Rule：2 条 LotL 规则 + 300s 时窗，作为传统规则下界。")
    _p(doc, " - WATSON-simplified：600s 实体窗，FP 上限 50k。")
    _p(doc, " - Captain-simplified：告警反向 BFS 全闭包。")
    _p(doc, " - LLM-Trace（本文）：MLE 单路径输出。")

    doc.add_heading("5  实验结果与分析", level=1)
    
    doc.add_heading("5.1  端到端对比：FP 压缩与定责", level=2)
    _p(doc, "如表1所示，SIEM 针对 LotL 攻击 F1=0；WATSON 召回率虽达 1.0，但 600s 宽窗在咽喉节点无差别吸纳良性边，导致 FP 触顶 50000，F1 仅 0.004；Captain 反向 BFS 同样由于无法区分并发的良性管理行为，FP 达 3168。相比之下，LLM-Trace 在 P 与 R 同时≥0.96 的条件下，将 FP 压至 4。")
    _table_from_data(doc, "表1  四系统攻击边 P/R/F1（ρ=3000，20战役聚合）", 
                     ["System", "Precision", "Recall", "F1-Score", "FP", "FN", "Time_ms"],
                     [
                         ["SIEM", "0.000", "0.000", "0.000", "2", "100", "6.6"],
                         ["WATSON", "0.002", "1.000", "0.004", "50000", "0", "51.6"],
                         ["Captain", "0.031", "1.000", "0.059", "3168", "0", "2.2"],
                         ["LLM-Trace", "0.960", "0.960", "0.960", "4", "4", "928332.8"]
                     ])
    _fig(doc, "fig_baseline_prf.png", "图2  四系统攻击边 P/R/F1 对比")
    _p(doc, "Takeaway：宽窗/全闭包基线的高 Recall 来自边集纳入方式，非精准定责；LLM-Trace 的高 F1 本质是分析师可见边的极度压缩。")

    doc.add_heading("5.2  三级消融与拓扑剪枝", level=2)
    _p(doc, "表2 显示，L2 仅加入时空硬过滤（I_causal），F1 仍为 0.059，FP 依然高达 3168。只有在 L3 加入 LLM 语义 MLE 单路径后，F1 才跃迁至 0.96。图4 以 C_08 战役为例，直观展示了节点从 162 降至 6，边从 161 降至 5 的拓扑剪枝过程。")
    _table_from_data(doc, "表2  三级消融结果", 
                     ["Level", "Description", "F1", "FP"],
                     [
                         ["L1", "Captain 全闭包", "0.059", "3168"],
                         ["L2", "+ I_causal 时空过滤", "0.059", "3168"],
                         ["L3", "+ LLM MLE 单路径", "0.960", "4"]
                     ])
    _fig(doc, "fig_three_level_ablation.png", "图3  三级消融 F1 与 FP（对数轴）")
    _fig(doc, "fig_4442_c08_topology_pruning.png", "图4  C_08 战役拓扑剪枝前后对比")
    _p(doc, "Takeaway：时空硬过滤无法单独解决咽喉误报，语义 MLE 是实现 FP 压缩的必要条件。")

    doc.add_heading("5.3  成本与延迟权衡", level=2)
    _p(doc, "图5 展示了精度与延迟的权衡。Captain 仅需 2.2 ms，但 F1 极低；LLM-Trace 20 战役总墙钟约 928 s。单战役（如 C_08）冷启动 P95 墙钟为 10.51 s，其中 LLM 剪枝耗时超 95%，Token 消耗约 17648。")
    _fig(doc, "fig_cost_tradeoff.png", "图5  精度—延迟权衡散点图")
    _p(doc, "Takeaway：LLM-Trace 适用于 Tier-2/3 离线合规审计定责，不适用于毫秒级在线阻断。")

    doc.add_heading("6  讨论与局限性", level=1)
    _p(doc, "任务不对称性：Captain 输出全闭包边集，LLM-Trace 输出单路径。在 macro-F1 上比较，LLM-Trace 的优势部分来自“只输出一条路径”的设定。若真实攻击存在并行分叉，单路径 Recall<1 是必然的（本基准 FN=4）。")
    _p(doc, "外部效度与泛化性：在 DARPA TC E3 最小试点切片（ρ=1000）上，LLM-Trace F1 仅为 0.057。这坦诚地表明跨 schema 字段对齐仍是痛点，本文主结论严格限定在合成 ZTA 靶场，不作过度外推。")
    _p(doc, "基线简化声明：本文基线为捕获核心范式的仓内简化实现，不得将本文 F1=0.96 与 WATSON 原文 92.8% 或 Captain 原文全检出率直接进行数值对比。")

    doc.add_heading("7  结论", level=1)
    _p(doc, "LLM-Trace 提出了一种面向零信任终端合规审计的安全语义编译管线。在 ρ=3000 合成基准上，相对简化 Captain 闭包将攻击边 F1 从 0.059 提升至 0.96，FP 从 3168 降至 4。本文通过精简图表与坦诚局限，明确了其作为离线审计辅助工具的定位。")

    doc.save(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
