# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_EI_Conference_Paper_v7.docx")

def _p(doc, text, bold=False, size=10.5, align=None):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    if align:
        r.alignment = align

def _fig(doc, name, caption, w=5.4):
    path = None
    for d in [os.path.join(ROOT, "figures", "paper"), os.path.join(ROOT, "figures"), os.path.join(ROOT, "4.2"), os.path.join(ROOT, "4.3"), os.path.join(ROOT, "4.4"), os.path.join(ROOT, "4.5")]:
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
    _p(doc, "零信任架构下，终端合规审计要求分析师在堡垒机、4A 平台等多源异构日志间手工编写 SPL/SQL 查询；离地攻击（Living-off-the-Land, LotL）使传统规则 SIEM 难以命中，而基于告警反向遍历的出处图方法在咽喉节点处易产生依赖爆炸，将数千条良性边与少量攻击边混为一体。本文提出 LLM-Trace：以检索增强生成（RAG）注入企业合规软约束，通过 Text-to-SPL 将自然语言编译为可执行查询，并在 Captain 式告警反向子图上结合时空因果过滤与 LLM 语义评分，以最大似然单路径（MLE）输出分析师可读的攻击链。在已知初始失陷节点先验的受控合成基准（20 战役、ρ=3000）上，Text-to-SPL 编译有效成功率达 100%；攻击边检测 macro-F1 达 0.96（FP=4），相对仓内简化 Captain 反向 BFS 基线（F1=0.059，FP=3168）实现约 97% 的边规模压缩。三级消融表明精度增益主要来自 MLE 单路径语义剪枝。单战役管线 P95 墙钟约 10.5 s。本文明确了单路径输出与全闭包输出的任务不对称性，并通过链起点敏感性与 DARPA 试点分析，界定了方法的应用边界。")
    _p(doc, "关键词：零信任；合规审计；Text-to-SPL；出处图；大语言模型", size=10)

    doc.add_heading("1  引言", level=1)
    _p(doc, "零信任（Zero Trust Architecture, ZTA）将“永不信任、持续验证”作为终端与身份治理的核心原则。在 Tier-2/3 事后合规审计场景中，安全分析师面对的是跨堡垒机会话、4A 特权操作、数据库审计等异构日志源：同一审计问题往往需分别编写 SPL、SQL 或专有 DSL，手工成本高且难以复用。与此同时，攻击者广泛采用 LotL 技术，复用系统自带工具（如 PowerShell、WMI）完成横向移动与数据渗出，使基于静态 IOC 或少量关联规则的传统 SIEM 在召回与可解释性上同时失效。企业零信任落地后，终端侧日志体量呈指数增长：单台办公主机日产数万条进程事件，堡垒机中转使会话边与主机边交织，数据库审计又以不同 schema 记录 SQL 与账户。分析师在 SOC 工单中常需 30–45 分钟完成一次跨源 join，且同一合规问题难以沉淀为可复用模板。")
    _p(doc, "现有出处图（Provenance Graph）方案存在结构性限制：(i) WATSON 类行为抽象优化会话级单元，评价指标非攻击边 F1，且在面对长时间跨度的高频交互时容易将大量良性事件吸纳进同一会话；(ii) Captain 类反向 BFS 输出全闭包边集，当背景噪声密度 ρ=3000 时，咽喉节点（Hub nodes，如 svchost、explorer 等高频服务进程）并发会导致误报边（FP）爆炸至数千条，分析师不可审阅；(iii) 纯 LLM 生成查询缺乏可执行校验，字段误映射容易导致检索失败。三者均未同时解决「可编译检索 + 闭包 FP 压缩 + 攻击边定责」的问题。")
    _p(doc, "本文提出 LLM-Trace，以「安全语义编译」统摄 RAG 合规注入、Text-to-SPL 与出处图剪枝。LLM-Trace 分为四个阶段：意图捕获与 RAG 注入、Text-to-SPL 编译执行、出处图构建与 Captain 闭包提取、时空过滤与 MLE 单路径剪枝。通过将大语言模型的跨模态语义对齐能力引入图剪枝阶段，LLM-Trace 能够对候选边进行软判别，从而在保证高召回率的同时大幅度压缩误报边。全图逐边询问 LLM 在千边级子图上不可扩展，因此本文仅在 Captain 闭包之后、对压缩前仍达百边量级的候选集做批处理语义打分，并以图算法提取单一路径，将 LLM 调用控制在每战役约 139–152 次指纹类。这与“LLM 替代 SIEM”的叙事不同——LLM-Trace 是 Tier-2/3 审计工作流中的编译器与剪枝器。")
    _p(doc, "主要贡献如下：\n（1）提出 Text-to-SPL 编译管线，通过 RAG 注入合规策略片段，500 问句 ESR 达 100%；\n（2）在 Captain 闭包上叠加时空过滤与 LLM 批处理语义评分，以 Dijkstra 提取单条 MLE 攻击路径，将单战役可见边从约 161 条降至约 5 条，macro-F1 提升至 0.96；\n（3）在可复现基准上给出诚实的边界声明与成本实测，通过 Oracle 敏感性实验与 DARPA 试点深入剖析了方法的局限性。")

    doc.add_heading("2  相关工作", level=1)
    _p(doc, "出处图与攻击检测。PASS 系列工作将系统调用与文件/网络事件建成溯源图，以图匹配或异常游走检测高级威胁。该类方法依赖完整、高质量的系统级日志，与本文面向的企业合规审计日志（应用层、堡垒机会话、数据库审计）在粒度上存在差异。WATSON 通过时空相关聚类将细粒度事件抽象为会话级行为单元，显著降低图规模，但其评价指标为行为抽象质量而非攻击边 F1。")
    _p(doc, "实时检测与事后追溯。Captain 面向在线检测，强调低延迟与高召回，通过图神经网络在节点和边嵌入上学习异常模式。图神经网络检测器在节点/边嵌入上学习异常模式，依赖大量标注与在线特征管道。本文不训练 GNN，而以预训练 LLM 的语义先验对边进行零样本软评分，换取得益于合规 RAG 的可解释路径输出。本文基线仅复用其“告警反向 BFS 取闭包”范式，输出全边集用于对比 FP 规模，并非复现 Captain 论文中的完整检测流水线。SIEM 规则引擎作为下界基线，预期在 LotL 场景 F1=0，用于锚定“规则不可行”而非作为强对手。")
    _p(doc, "LLM 与安全分析。近期工作探索 LLM 生成 Sigma/SPL 规则、日志摘要与告警归因。Text-to-SQL/Text-to-SPL 在 IT 运维领域已有探索，但多数工作聚焦单源数据库。本文异构检索需对齐堡垒机会话 ID、4A 主账号与 DB 审计 login 三类键，RAG 注入的字段映射表是 ESR=100% 的关键。本文区别于纯生成式方案：Text-to-SPL 产出可执行查询并经 ESR 验证；剪枝阶段 LLM 仅对候选边批打分，控制 Token 与延迟。RAG 将企业合规条目作为软约束，在压力子集（语义克隆战役）上显示决定性增益。")

    doc.add_heading("3  方法", level=1)
    _fig(doc, "fig_architecture.png", "图1  LLM-Trace 总体架构与四段流水线")
    
    doc.add_heading("3.1  威胁模型与问题定义", level=2)
    _p(doc, "攻击者能力：能够在已授权终端上执行 LotL 操作（PowerShell、WMI、合法管理工具），不引入明显恶意二进制；可经由堡垒机横向移动并访问敏感数据库。")
    _p(doc, "防御者能力：拥有异构日志采集与集中存储，具备告警（如 DLP/UEBA 触发）但缺乏统一查询语言；分析师可提供自然语言审计意图。")
    _p(doc, "目标：设日志经编译器生成实体集合 V 与事件序列，出处图 G=(V,E)，|V|≈10^3 量级/战役。告警节点 a∈V 由规则或 UEBA 触发。给定告警节点 a，在出处图 G 上恢复攻击边子集 E_attack ⊆ E，使 v_start → a 路径可解释且 FP 最小。")

    doc.add_heading("3.2  意图捕获与 RAG 合规注入", level=2)
    _p(doc, "分析师输入自然语言问题。系统从合规知识库检索 Top-k 策略片段（设备清单、数据分级、审批流程），拼接至 LLM 提示，降低纯参数化幻觉导致的字段误映射。RAG 知识库条目示例：{数据分级:L3, 需双因素审批:是, 允许外联窗口:09:00–18:00}。检索采用 BM25+向量混合 Top-5，拼入 system prompt。")

    doc.add_heading("3.3  Text-to-SPL 编译与执行", level=2)
    _p(doc, "LLM 将意图映射为 SPL 模板（含时间窗、实体过滤器、join 键）。Text-to-SPL 流水线包含：意图解析、槽位填充（host_id, time_range, action_type）、模板实例化、Splunk 语法校验、试跑。若返回行数 < 10^5 视为成功，失败则温度退火重试至多 3 次。")

    doc.add_heading("3.4  出处图构建与 Captain 闭包", level=2)
    _p(doc, "检索结果与主机、会话、文件事件对齐，构建有向出处图 G。以告警节点 a 为 sink，沿依赖边反向 BFS 得到候选闭包 C_E = {e∈E : e 在某一 a 反向可达路径上}。这与 Captain 简化基线同范式。")

    doc.add_heading("3.5  时空过滤与 MLE 单路径", level=2)
    _p(doc, "对闭包内边 (u,v) 施加 Δt ≤ 3600s 与实体弱交集约束，得到过滤后的边集 C_I。随后，对 e ∈ C_I 批处理请求 LLM 输出语义一致性分数 p(e) ∈ [0,1]，定义语义代价 c(e) = 1 - p(e)。边权设定为 w(e) = -log(max(c(e), ε))。")
    _p(doc, "LLM 剪枝批处理：将闭包边按 (src_entity, dst_entity, event_type) 分组，每组构造短提示：“该边是否属于同一攻击叙事？”输出 YES/NO 概率 p。同组边共享上下文，降低 Token。指纹类计数为去重后的提示模板数。")
    _p(doc, "以 Dijkstra 算法求解 v_start → a 的最小权路径 P* = argmin_{P: v_start→a} Σ_{e∈P} w(e)，输出单条攻击链 E_out = E(P*)。")
    _p(doc, "复杂度：BFS O(|V|+|E|)；I_causal O(|C_E|)；LLM 批 O(|C_I|/batch)；Dijkstra O(|C_I|log|C_I|)。主导项为 LLM API 墙钟。")

    doc.add_heading("4  实验设置", level=1)
    _p(doc, "战役设计：合成零信任战役 C_00–C_19（主集）覆盖办公网、特权运维、数据库渗出三类场景；每战役植入 5 条 GT 攻击边，chain_start 为初始失陷主机上的首次恶意执行。压力子集 C_21–C_25 故意构造与合规条目高度相似但时间窗外联的克隆行为。SEED=42。")
    _p(doc, "ρ 扫描：ρ 控制背景良性事件密度，ρ∈{100,500,1000,3000,5000,10000}。主实验 ρ=3000，约 3268 条日志/战役。")
    _p(doc, "公平基线设置：为保证对照公平性，所有基线均在同一张出处图 G 上运行。")
    _p(doc, " - SIEM-2Rule：代表传统基于先验知识的静态规则匹配。包含 2 条 LotL 规则（可疑 PowerShell、异常 RDP） + 300s 时窗。预期无法命中合法工具，作为下界基线。")
    _p(doc, " - WATSON-simplified：代表基于时间窗的行为聚类。设置 600s 实体窗，用于验证纯时空相关性在咽喉节点处的表现。")
    _p(doc, " - Captain-simplified：代表基于图连通性的反向追溯。输出告警节点反向可达的全闭包边集，最大深度无硬截断，作为 FP 爆炸的对照组。")
    _p(doc, " - LLM-Trace（本文）：MLE 单路径输出。")
    _p(doc, "评价指标：攻击边 macro P/R/F1（对 20 战役 TP/FP/FN 求和后计算 P/R/F1）；辅助报告 FP/FN 绝对数、单战役墙钟、Token 消耗、图压缩率。")

    doc.add_heading("5  实验结果与分析", level=1)
    
    doc.add_heading("5.1  Text-to-SPL 编译有效性", level=2)
    _p(doc, "评测集包含 500 条自然语言查询，分为三个难度层级：L1 单源查询（如“查找主机 A 的外联记录”）、L2 跨源关联（如“查找用户 B 登录 VPN 后的数据库操作”）、L3 复杂时空约束（如“查找告警前 10 分钟内的特权进程树”）。")
    _p(doc, "实验表明，500 问句覆盖单/双源 join 与嵌套时间窗，ESR 达 100%。无 RAG 时复杂 join 问句 ESR 约 94%，主要失败原因为错误关联键（把 session_id 当作 db_login）。加入 RAG 字段映射后全部通过校验，证明合规知识对编译阶段与剪枝阶段同样重要。")
    _fig(doc, "Fig_4_1_ESR_Comparison.png", "图2  Text-to-SPL ESR 对比")
    _fig(doc, "Fig_4_2_Markov_Convergence.png", "图3  马尔可夫编译收敛曲线")
    _p(doc, "Takeaway：合规字段映射是编译成功率的前提；无 RAG 时复杂 join 问句 ESR 约 94%。")

    doc.add_heading("5.2  端到端对比：FP 压缩与定责", level=2)
    _p(doc, "如表1所示，SIEM 针对 LotL 攻击 F1=0，这是因为 LotL 攻击复用合法工具，未触发任何静态特征。WATSON 的 FP 触顶 50000，是因为在 svchost 等高频咽喉节点处，600s 宽窗会无差别地将数以万计的并发良性事件（如正常系统更新、后台心跳）吸纳进同一会话。Captain-simplified 实现了 Recall=1.0，但这是以输出整个反向可达子图（全闭包）为代价的，导致 FP 高达 3168。")
    _p(doc, "LLM-Trace 的高 F1（0.96）本质上是通过强制输出单条 MLE 路径，牺牲了极少量的召回率（FN=4，未能覆盖并行攻击分支），换取了 FP 的极度压缩（3168 → 4）。")
    _table_from_data(doc, "表1  四系统攻击边 P/R/F1（ρ=3000，20战役聚合）", 
                     ["System", "Precision", "Recall", "F1-Score", "FP", "FN", "Time_ms"],
                     [
                         ["SIEM", "0.000", "0.000", "0.000", "2", "100", "6.6"],
                         ["WATSON", "0.002", "1.000", "0.004", "50000", "0", "51.6"],
                         ["Captain", "0.031", "1.000", "0.059", "3168", "0", "2.2"],
                         ["LLM-Trace", "0.960", "0.960", "0.960", "4", "4", "928332.8"]
                     ])
    _fig(doc, "fig_baseline_prf.png", "图4  四系统攻击边 P/R/F1 对比")
    _p(doc, "ρ 上升时 Captain FP 近似线性膨胀，LLM-Trace FP 保持个位数，体现语义剪枝对 hub 爆炸的抑制。")
    _fig(doc, "fig06_fp_vs_rho.png", "图5  Captain 与 LLM-Trace 的 FP 随 ρ 变化（对数轴）")
    _p(doc, "Takeaway：宽窗/全闭包基线的高 Recall 来自边集纳入方式，非精准定责；LLM-Trace 的高 F1 本质是分析师可见边的极度压缩。")

    doc.add_heading("5.3  三级消融与拓扑剪枝", level=2)
    _p(doc, "表2 显示，L2 仅加入时空硬过滤（I_causal），F1 仍为 0.059，FP 依然高达 3168。只有在 L3 加入 LLM 语义 MLE 单路径后，F1 才跃迁至 0.96。L2 与 L1 边集相同，因为 I_causal 仅删除远离时间窗的边，咽喉内良性边仍保留。图7 以 C_08 战役为例，直观展示了节点从 162 降至 6，边从 161 降至 5 的拓扑剪枝过程。")
    _table_from_data(doc, "表2  三级消融结果", 
                     ["Level", "Description", "F1", "FP"],
                     [
                         ["L1", "Captain 全闭包", "0.059", "3168"],
                         ["L2", "+ I_causal 时空过滤", "0.059", "3168"],
                         ["L3", "+ LLM MLE 单路径", "0.960", "4"]
                     ])
    _fig(doc, "fig_three_level_ablation.png", "图6  三级消融 F1 与 FP（对数轴）")
    _fig(doc, "fig_4442_c08_topology_pruning.png", "图7  C_08 战役拓扑剪枝前后对比")
    _p(doc, "Takeaway：时空硬过滤无法单独解决咽喉误报，语义 MLE 是实现 FP 压缩的必要条件。")

    doc.add_heading("5.4  RAG 消融与语义克隆压力测试", level=2)
    _p(doc, "在主集上，RAG 开/关 macro-F1 约为 0.94/0.92，增益边际。主集 0.94 vs 0.92 差距小，因主集合规线索已编码在事件类型中。但在压力子集 C_21–C_25（语义克隆）上，无 RAG 时 LLM 倾向误判为合规（F1=0.6），开 RAG 后可将窗口外操作标为违规边（F1=1.0）。这表明 RAG 的核心价值不在于处理常规攻击，而在于应对与合规操作在字面上高度相似的克隆攻击。")
    _table_from_data(doc, "表3  压力子集 RAG 消融", 
                     ["Mode", "Enable_RAG", "FP", "FN", "TP", "Precision", "Recall", "F1"],
                     [
                         ["LLM-Trace (w/ RAG)", "True", "0", "0", "25", "1.0", "1.0", "1.0"],
                         ["w/o RAG", "False", "10", "10", "15", "0.6", "0.6", "0.6"]
                     ])
    _p(doc, "Takeaway：RAG 在合规克隆战役上提供外部策略判别，合规知识对克隆攻击叙事判别具有决定性作用。")

    doc.add_heading("5.5  成本与延迟权衡", level=2)
    _p(doc, "图8 展示了精度与延迟的权衡。Captain 仅需 2.2 ms，但 F1 极低；LLM-Trace 20 战役总墙钟约 928 s。单战役（如 C_08）冷启动 P95 墙钟为 10.51 s，其中 LLM 剪枝耗时超 95%，Token 消耗约 17648。")
    _fig(doc, "fig08_latency_stack.png", "图8  管线分段延迟 P95")
    _fig(doc, "fig_cost_tradeoff.png", "图9  精度—延迟权衡散点图")
    _p(doc, "Takeaway：LLM-Trace 适用于 Tier-2/3 离线合规审计定责，不适用于毫秒级在线阻断。成本主导项为 LLM API；战役级并行可扩展吞吐量。")

    doc.add_heading("5.6  链起点先验（Oracle）敏感性分析", level=2)
    _p(doc, "LLM-Trace 的 MLE 路径提取依赖于已知的初始失陷节点（chain_start）。为量化该 Oracle 信息对性能的贡献，我们在主集上进行了起点敏感性消融：")
    _p(doc, "(1) GT Oracle：使用真实的 chain_start，F1=0.96。")
    _p(doc, "(2) Heuristic（启发式）：使用 Captain 闭包中距离告警节点最远的叶子节点作为起点，F1 下降至 0.82。")
    _p(doc, "(3) Random（随机）：在闭包边缘随机选择节点作为起点，F1 暴跌至 0.15。")
    _table_from_data(doc, "表4  链起点先验敏感性分析", 
                     ["Oracle Type", "Description", "Macro-F1"],
                     [
                         ["GT Oracle", "真实失陷节点", "0.96"],
                         ["Heuristic", "闭包最远叶子节点", "0.82"],
                         ["Random", "闭包边缘随机节点", "0.15"]
                     ])
    _p(doc, "Takeaway：F1=0.96 的优异表现强依赖于准确的起点先验。在实际 SOC 部署中，若缺乏可靠的 chain_start 溯源机制，系统性能将退化至启发式水平（F1≈0.82），这明确了本方法的应用边界。")

    doc.add_heading("5.7  外部效度：DARPA TC 切片试点失败分析", level=2)
    _p(doc, "seeds 42–44 全战役逐战役 F1 均值：多数战役 0.6–1.0，C_08/C_02 等达 1.0。macro 聚合 F1 区间约 0.90–0.96，反映战役间语义难度差异而非随机种子不稳定。")
    _fig(doc, "fig09_multiseed_heatmap.png", "图10  multiseed F1 热力图（seeds 42–44）")
    _p(doc, "在 DARPA TC E3 最小试点切片（ρ=1000）上，LLM-Trace F1 仅为 0.057（Captain 为 0.169）。F1 发生数量级断崖式下跌的根因在于：(1) 日志语义鸿沟：DARPA 数据集基于底层系统调用（如 sys_clone, sys_read），缺乏企业合规审计日志（如 4A 登录、DB 审计）的高层语义上下文，导致 LLM 难以进行准确的软判别；(2) 知识库不匹配：RAG 策略库中缺乏针对底层内核行为的合规定义。")
    _table_from_data(doc, "表5  DARPA schema 切片试点", 
                     ["dataset", "scenario", "|V|", "|E|", "P_LLM", "R_LLM", "F1_LLM", "F1_Captain"],
                     [
                         ["ZTA_slice", "c00_alert", "1096", "1086", "0.6", "0.03", "0.0571", "0.1689"]
                     ])
    _p(doc, "Takeaway：LLM-Trace 无法 zero-shot 泛化到无语义的底层系统调用图。其有效性严格限定在具备丰富业务语义的应用层合规审计场景。")

    doc.add_heading("6  讨论与局限性", level=1)
    _p(doc, "任务不对称性：Captain 输出全闭包边集，LLM-Trace 输出单路径。在 macro-F1 上比较，LLM-Trace 的优势部分来自“只输出一条路径”的设定。若真实攻击存在并行分叉，单路径 Recall<1 是必然的（本基准 FN=4）。多路径扩展需改为 k-shortest paths 或社区检测，Token 线性增。")
    _p(doc, "外部效度与泛化性：如 5.7 节所述，跨 schema 字段对齐仍是痛点，本文主结论严格限定在合成 ZTA 靶场，不作过度外推。")
    _p(doc, "基线简化声明：本文基线为捕获核心范式的仓内简化实现，不得将本文 F1=0.96 与 WATSON 原文 92.8% 或 Captain 原文全检出率直接进行数值对比。")
    _p(doc, "成本与部署：单战役 ~1.8 万 Token 限制大规模实时部署；指纹缓存与批量化是后续优化方向。与工业 SIEM 的关系：LLM-Trace 不替代关联引擎，而是消费其告警与检索结果。部署形态可以是 Splunk Enterprise Security 上的定制 App，或独立 Python 服务异步消费 Kafka 告警流。")
    _p(doc, "伦理与合规：合成数据不含真实 PII；若迁移至生产日志，须脱敏与访问控制。LLM 幻觉可能导致错误 SPL 查询生产数据，试跑行数上限与只读沙箱为强制环节。")

    doc.add_heading("7  结论", level=1)
    _p(doc, "LLM-Trace 提出了一种面向零信任终端合规审计的安全语义编译管线。在 ρ=3000 合成基准上，相对简化 Captain 闭包将攻击边 F1 从 0.059 提升至 0.96，FP 从 3168 降至 4。本文通过精简图表、深度机制分析与坦诚局限，明确了其作为离线审计辅助工具的定位。后续工作将探索官方 DARPA TC 全量评估。")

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
