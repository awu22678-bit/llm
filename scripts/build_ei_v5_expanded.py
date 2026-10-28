# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_EI_Conference_Paper_v5.docx")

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
    _p(doc, "零信任架构下，终端合规审计要求分析师在堡垒机、4A 平台等多源异构日志间手工编写 SPL/SQL 查询；离地攻击（Living-off-the-Land, LotL）使传统规则 SIEM 难以命中，而基于告警反向遍历的出处图方法在咽喉节点处易产生依赖爆炸，将数千条良性边与少量攻击边混为一体。本文提出 LLM-Trace：以检索增强生成（RAG）注入企业合规软约束，通过 Text-to-SPL 将自然语言编译为可执行查询，并在 Captain 式告警反向子图上结合时空因果过滤与 LLM 语义评分，以最大似然单路径（MLE）输出分析师可读的攻击链。在可复现合成零信任基准（20 战役、ρ=3000）上，Text-to-SPL 编译有效成功率达 100%；攻击边检测 macro-F1 达 0.96（FP=4），相对仓内简化 Captain 反向 BFS 基线（F1=0.059，FP=3168）实现约 97% 的边规模压缩。三级消融表明精度增益主要来自 MLE 单路径语义剪枝。单战役管线 P95 墙钟约 10.5 s。本文结论限于同图、简化基线与单路径输出任务设定，不与原论文系统级指标直接数值对齐。")
    _p(doc, "关键词：零信任；合规审计；Text-to-SPL；出处图；大语言模型", size=10)

    doc.add_heading("1  引言", level=1)
    _p(doc, "零信任（Zero Trust Architecture, ZTA）将“永不信任、持续验证”作为终端与身份治理的核心原则。在 Tier-2/3 事后合规审计场景中，安全分析师面对的是跨堡垒机会话、4A 特权操作、数据库审计等异构日志源：同一审计问题往往需分别编写 SPL、SQL 或专有 DSL，手工成本高且难以复用。与此同时，攻击者广泛采用 LotL 技术，复用系统自带工具完成横向移动与数据渗出，使基于静态 IOC 或少量关联规则的传统 SIEM 在召回与可解释性上同时失效。")
    _p(doc, "现有出处图（Provenance Graph）方案存在结构性限制：(i) WATSON 类行为抽象优化会话级单元，评价指标非攻击边 F1；(ii) Captain 类反向 BFS 输出全闭包边集，当背景噪声密度 ρ=3000 时，咽喉节点（Hub nodes）并发会导致误报边（FP）爆炸至数千条，分析师不可审阅；(iii) 纯 LLM 生成查询缺乏可执行校验，字段误映射容易导致检索失败。三者均未同时解决「可编译检索 + 闭包 FP 压缩 + 攻击边定责」的问题。")
    _p(doc, "本文提出 LLM-Trace，以「安全语义编译」统摄 RAG 合规注入、Text-to-SPL 与出处图剪枝。LLM-Trace 分为四个阶段：意图捕获与 RAG 注入、Text-to-SPL 编译执行、出处图构建与 Captain 闭包提取、时空过滤与 MLE 单路径剪枝。通过将大语言模型的跨模态语义对齐能力引入图剪枝阶段，LLM-Trace 能够对候选边进行软判别，从而在保证高召回率的同时大幅度压缩误报边。")
    _p(doc, "主要贡献如下：（1）提出 Text-to-SPL 编译管线，通过 RAG 注入合规策略片段，500 问句 ESR 达 100%；（2）在 Captain 闭包上叠加时空过滤与 LLM 批处理语义评分，以 Dijkstra 提取单条 MLE 攻击路径，将单战役可见边从约 161 条降至约 5 条，macro-F1 提升至 0.96；（3）在可复现基准上给出诚实的边界声明与成本实测，明确了单路径输出与全闭包输出的任务不对称性。")

    doc.add_heading("2  相关工作", level=1)
    _p(doc, "出处图与攻击检测。PASS 系列工作将系统调用与文件/网络事件建成溯源图，以图匹配或异常游走检测高级威胁。该类方法依赖完整、高质量的系统级日志，与本文面向的企业合规审计日志（应用层、堡垒机会话、数据库审计）在粒度上存在差异。WATSON 通过时空相关聚类将细粒度事件抽象为会话级行为单元，显著降低图规模，但其评价指标为行为抽象质量而非攻击边 F1。")
    _p(doc, "实时检测与事后追溯。Captain 面向在线检测，强调低延迟与高召回，通过图神经网络在节点和边嵌入上学习异常模式。本文基线仅复用其“告警反向 BFS 取闭包”范式，输出全边集用于对比 FP 规模，并非复现 Captain 论文中的完整检测流水线。SIEM 规则引擎作为下界基线，预期在 LotL 场景 F1=0，用于锚定“规则不可行”而非作为强对手。")
    _p(doc, "LLM 与安全分析。近期工作探索 LLM 生成 Sigma/SPL 规则、日志摘要与告警归因。本文区别于纯生成式方案：Text-to-SPL 产出可执行查询并经 ESR 验证；剪枝阶段 LLM 仅对候选边批打分，控制 Token 与延迟。RAG 将企业合规条目作为软约束，在压力子集（语义克隆战役）上显示决定性增益。")

    doc.add_heading("3  方法", level=1)
    _fig(doc, "fig_architecture.png", "图1  LLM-Trace 总体架构与四段流水线")
    
    doc.add_heading("3.1  威胁模型与问题定义", level=2)
    _p(doc, "攻击者能力：能够在已授权终端上执行 LotL 操作（PowerShell、WMI、合法管理工具），不引入明显恶意二进制；可经由堡垒机横向移动并访问敏感数据库。")
    _p(doc, "防御者能力：拥有异构日志采集与集中存储，具备告警（如 DLP/UEBA 触发）但缺乏统一查询语言；分析师可提供自然语言审计意图。")
    _p(doc, "目标：给定告警节点 a，在出处图 G=(V,E) 上恢复攻击边子集 E_attack ⊆ E，使 v_start → a 路径可解释且 FP 最小。")

    doc.add_heading("3.2  意图捕获与 RAG 合规注入", level=2)
    _p(doc, "分析师输入自然语言问题。系统从合规知识库检索 Top-k 策略片段（设备清单、数据分级、审批流程），拼接至 LLM 提示，降低纯参数化幻觉导致的字段误映射。RAG 知识库条目示例：{数据分级:L3, 需双因素审批:是, 允许外联窗口:09:00–18:00}。")

    doc.add_heading("3.3  Text-to-SPL 编译与执行", level=2)
    _p(doc, "LLM 将意图映射为 SPL 模板（含时间窗、实体过滤器、join 键）。Text-to-SPL 流水线包含：意图解析、槽位填充、模板实例化、Splunk 语法校验、试跑。若返回行数 < 10^5 视为成功，失败则温度退火重试至多 3 次。")

    doc.add_heading("3.4  出处图构建与 Captain 闭包", level=2)
    _p(doc, "检索结果与主机、会话、文件事件对齐，构建有向出处图 G。以告警节点 a 为 sink，沿依赖边反向 BFS 得到候选闭包 C_E。这与 Captain 简化基线同范式。")

    doc.add_heading("3.5  时空过滤与 MLE 单路径", level=2)
    _p(doc, "对闭包内边 (u,v) 施加 Δt ≤ 3600s 与实体弱交集约束，得到过滤后的边集 C_I。随后，对 e ∈ C_I 批处理请求 LLM 输出语义一致性分数 p(e) ∈ [0,1]，定义语义代价 c(e) = 1 - p(e)。边权设定为 w(e) = -log(max(c(e), ε))。以 Dijkstra 算法求解 v_start → a 的最小权路径 P*，输出单条攻击链 E_out = E(P*)。")

    doc.add_heading("4  实验设置", level=1)
    _p(doc, "数据集：合成零信任战役 C_00–C_19（主集）与压力子集 C_21–C_25，SEED=42，每战役 5 条 GT 攻击边。ρ 控制背景良性事件密度；主实验 ρ=3000，约 3268 条日志/战役。压力子集故意构造与合规条目高度相似但时间窗外联的克隆行为。")
    _p(doc, "基线（仓内简化实现，均在同一张出处图上运行以保证可比性）：")
    _p(doc, " - SIEM-2Rule：2 条 LotL 规则 + 300s 时窗，作为传统规则下界。")
    _p(doc, " - WATSON-simplified：600s 实体窗，FP 上限 50k。")
    _p(doc, " - Captain-simplified：告警反向 BFS 全闭包。")
    _p(doc, " - LLM-Trace（本文）：MLE 单路径输出。")
    _p(doc, "评价指标：攻击边 macro P/R/F1；辅助报告 FP/FN 绝对数、单战役墙钟、Token 消耗、图压缩率。")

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

    doc.add_heading("5.3  RAG 消融与语义克隆压力测试", level=2)
    _p(doc, "在主集上，RAG 开/关 macro-F1 约为 0.94/0.92，增益边际。但在压力子集 C_21–C_25（语义克隆）上，无 RAG 时 LLM 倾向误判为合规（F1=0.6），开 RAG 后可将窗口外操作标为违规边（F1=1.0）。")
    _table_from_data(doc, "表3  压力子集 RAG 消融", 
                     ["Mode", "Enable_RAG", "FP", "FN", "TP", "Precision", "Recall", "F1"],
                     [
                         ["LLM-Trace (w/ RAG)", "True", "0", "0", "25", "1.0", "1.0", "1.0"],
                         ["w/o RAG", "False", "10", "10", "15", "0.6", "0.6", "0.6"]
                     ])
    _p(doc, "Takeaway：RAG 在合规克隆战役上提供外部策略判别，合规知识对克隆攻击叙事判别具有决定性作用。")

    doc.add_heading("5.4  成本与延迟权衡", level=2)
    _p(doc, "图5 展示了精度与延迟的权衡。Captain 仅需 2.2 ms，但 F1 极低；LLM-Trace 20 战役总墙钟约 928 s。单战役（如 C_08）冷启动 P95 墙钟为 10.51 s，其中 LLM 剪枝耗时超 95%，Token 消耗约 17648。")
    _fig(doc, "fig_cost_tradeoff.png", "图5  精度—延迟权衡散点图")
    _p(doc, "Takeaway：LLM-Trace 适用于 Tier-2/3 离线合规审计定责，不适用于毫秒级在线阻断。")

    doc.add_heading("6  讨论与局限性", level=1)
    _p(doc, "任务不对称性：Captain 输出全闭包边集，LLM-Trace 输出单路径。在 macro-F1 上比较，LLM-Trace 的优势部分来自“只输出一条路径”的设定。若真实攻击存在并行分叉，单路径 Recall<1 是必然的（本基准 FN=4）。")
    _p(doc, "外部效度与泛化性：在 DARPA TC E3 最小试点切片（ρ=1000）上，LLM-Trace F1 仅为 0.057。这坦诚地表明跨 schema 字段对齐仍是痛点，本文主结论严格限定在合成 ZTA 靶场，不作过度外推。")
    _p(doc, "基线简化声明：本文基线为捕获核心范式的仓内简化实现，不得将本文 F1=0.96 与 WATSON 原文 92.8% 或 Captain 原文全检出率直接进行数值对比。")
    _p(doc, "成本与部署：单战役 ~1.8 万 Token 限制大规模实时部署；指纹缓存与批量化是后续优化方向。")

    doc.add_heading("7  结论", level=1)
    _p(doc, "LLM-Trace 提出了一种面向零信任终端合规审计的安全语义编译管线。在 ρ=3000 合成基准上，相对简化 Captain 闭包将攻击边 F1 从 0.059 提升至 0.96，FP 从 3168 降至 4。本文通过精简图表与坦诚局限，明确了其作为离线审计辅助工具的定位。后续工作将探索 chain_start oracle 敏感性以及官方 DARPA TC 全量评估。")

    doc.add_heading("参考文献", level=1)
    for r in [
        "[1] Zeng J. et al. WATSON. NDSS 2021. https://doi.org/10.14722/ndss.2021.24549",
        "[2] Shen M. et al. Captain. NDSS 2025. https://arxiv.org/abs/2404.14720",
        "[3] Lewis P. et al. RAG. NeurIPS 2020.",
        "[4] Pasquier T. et al. Practical Whole-System Provenance Tracing. OSDI 2018."
    ]:
        _p(doc, r, size=10)

    doc.save(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
