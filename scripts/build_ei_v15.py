# -*- coding: utf-8 -*-
import json
import os

from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_EI_Conference_Paper_v15.docx")

PER_CAMPAIGN_F1 = [
    ("C_00", "0.8"), ("C_01", "0.8"), ("C_02", "1.0"), ("C_03", "0.8"), ("C_04", "1.0"),
    ("C_05", "1.0"), ("C_06", "1.0"), ("C_07", "1.0"), ("C_08", "1.0"), ("C_09", "0.8"),
    ("C_10", "1.0"), ("C_11", "1.0"), ("C_12", "1.0"), ("C_13", "1.0"), ("C_14", "1.0"),
    ("C_15", "1.0"), ("C_16", "1.0"), ("C_17", "1.0"), ("C_18", "1.0"), ("C_19", "1.0"),
]
REFS_PATH = os.path.join(ROOT, "references", "ei_references_curated.json")

_KIND_TAG = {"C": "[C]", "J": "[J]", "S": "[S]", "R": "[R]", "EB": "[EB/OL]"}


def _load_refs():
    with open(REFS_PATH, encoding="utf-8") as f:
        return json.load(f)


def _format_ei(ref):
    auth = ", ".join(ref["authors"])
    tag = _KIND_TAG.get(ref.get("kind", "C"), "[C]")
    body = f"{auth}. {ref['title']}{tag}. {ref['venue']}, {ref['year']}."
    if ref.get("doi"):
        body += f" DOI:{ref['doi']}"
    elif ref.get("url"):
        body += f" {ref['url']}"
    return f"[{ref['id']}] {body}"


def _px(doc, segments, bold=False, size=10.5, align=None):
    r = doc.add_paragraph()
    if align:
        r.alignment = align
    for seg in segments:
        if isinstance(seg, str):
            text, cites = seg, None
        else:
            text, cites = seg[0], seg[1]
        if not text:
            continue
        run = r.add_run(text)
        run.font.size = Pt(size)
        run.bold = bold
        if cites:
            for n in cites:
                cr = r.add_run(f"[{n}]")
                cr.font.superscript = True
                cr.font.size = Pt(size)


def _p(doc, text, bold=False, size=10.5, align=None, cites=None):
    if cites:
        _px(doc, [(text, cites)], bold=bold, size=size, align=align)
        return
    r = doc.add_paragraph()
    if align:
        r.alignment = align
    run = r.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold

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
    _p(doc, "（投稿：ISPEC 2026 — Information Security Practice and Experience）", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()

    _p(doc, "摘要", bold=True)
    _px(doc, [
        ("零信任架构要求对终端与特权访问实施持续验证与事后审计", [1]),
        ("。Tier-2/3 合规审计处理堡垒机、4A、数据库审计等应用层语义日志。现有出处图方案面临三类瓶颈：WATSON 类宽窗行为抽象在咽喉节点产生海量误报", [2]),
        ("；Captain 类反向闭包追溯虽召回率高但 FP 不可审阅", [3]),
        ("；纯 LLM 生成查询缺乏可执行校验且难以跨源 join", [4]),
        ("。Text-to-SQL 研究为自然语言查询编译提供基础", [5, 6]),
        ("，但尚未覆盖异构合规日志的跨源关联。本文提出 LLM-Trace 可复现审计原型：以 RAG 注入企业合规软约束", [7]),
        ("，将分析师自然语言意图编译为可执行 SPL，在 Captain 式反向子图上批处理语义打分并提取 MLE 单路径，面向 Tier-2/3 离线人机协同定责（Practice and Experience 取向，非在线 IDS 替代）。"),
    ])
    _px(doc, [
        ("在合成应用层基准（20 战役、ρ=3000）上，自建合规查询集 Text-to-SPL ESR 达 100%（§5.1，与溯源 F1 独立）。溯源定责呈双轨：GT 链首下 Captain-SinglePath F1=0.92、LLM-Trace F1=0.96；longest-path 启发式链首下 0.74→0.78（表7b）；UEBA 1-hop 链首下双方均为 F1=0.33（表7c）——LLM 仅在链首可获取时提供 +4pp 咽喉语义增益，不可替代初始失陷定位。DARPA syscall 切片 F1≈0.057", [10]),
        ("，界定适用域为具备业务语义的应用层日志。"),
    ])
    _p(doc, "关键词：零信任；合规审计；Text-to-SPL；出处图；大语言模型", size=10)

    doc.add_heading("1  引言", level=1)
    _px(doc, [
        ("本文研究对象为零信任环境下 Tier-2/3 合规审计所依赖的应用层日志——堡垒机会话、4A 特权操作、数据库审计等，其节点携带账户、审批策略、数据分级等业务语义。这与 DARPA Transparent Computing", [10]),
        ("等系统调用级溯源数据不在同一抽象层次；后文将 DARPA 试点作为日志语义层次的负面对照。"),
    ])
    _px(doc, [
        ("零信任（Zero Trust Architecture, ZTA）将“永不信任、持续验证”作为终端与身份治理的核心原则", [1]),
        ("。分析师需跨堡垒机、4A、数据库审计等异构日志源编写 SPL/SQL/DSL，手工成本高。攻击者广泛采用 LotL 技术", [9]),
        ("，使基于 Sigma 规则的传统 SIEM 在召回与可解释性上同时失效", [8]),
        ("。企业零信任落地后日志体量指数增长，分析师在 SOC 工单中常需 30–45 分钟完成一次跨源 join。"),
    ])
    _px(doc, [
        ("现有出处图方案存在结构性限制：(i) WATSON 类行为抽象", [2]),
        ("在咽喉节点吸纳大量良性事件；(ii) Captain 类反向 BFS 全闭包", [3]),
        ("在 ρ=3000 时 FP 爆炸至数千条；(iii) 纯 LLM 生成查询缺乏可执行校验", [4, 5]),
        ("。三者均未同时解决「可编译检索 + 闭包 FP 压缩 + 攻击边定责」。"),
    ])
    _px(doc, [
        ("本文提出 LLM-Trace，以 RAG 合规注入", [7]),
        ("、Text-to-SPL 与出处图剪枝统摄审计工作流。四阶段为：意图捕获与 RAG、Text-to-SPL 编译、Captain 闭包提取、MLE 单路径剪枝。LLM 仅在闭包后百边量级候选集上批处理打分，控制 Token 与延迟。"),
    ])
    _p(doc, "主要贡献如下：")
    _p(doc, "（1）Text-to-SPL 可执行编译：自建 500 问句合规查询集 ESR=100%（easy/medium/hard 均 100%，§5.1）；")
    _p(doc, "（2）出处图单路径定责：GT 链首 0.92→0.96；longest-path 启发式 0.74→0.78（表7b）；UEBA 1-hop 双方 0.33（表7c）——明确 LLM 不替代链首定位；")
    _p(doc, "（3）链首谱系、词汇表扰动（表9）与 DARPA 负面对照，界定「应用层语义日志 + 可获取链首线索 + RAG 词汇桥接」的适用边界。")

    doc.add_heading("2  相关工作", level=1)
    _px(doc, [
        ("出处图与攻击检测。CamFlow 将系统调用与文件/网络事件建成溯源图", [11]),
        ("；HOLMES、POIROT 通过信息流关联与攻击模式对齐检测 APT", [12, 13]),
        ("。Kairos、ProvDetector、MORSE 探索溯源图异常检测与告警分诊", [14, 15, 16]),
        ("。该类方法依赖系统级日志，与本文应用层合规日志粒度不同。WATSON 将会话级抽象用于降噪", [2]),
        ("，StreamSpot 在流式异构图上检测系统级异常", [17]),
        ("，但评价目标均非攻击边定责。"),
    ])
    _px(doc, [
        ("实时检测与事后追溯。Captain 以梯度规则与溯源图 GNN 学习自适应检测", [3]),
        ("；ThreaTrace、ShadeWatcher 以 GNN 或推荐模型追踪威胁", [18, 19]),
        ("。NoDoze、RapSheet 关注溯源告警分诊与关联挖掘", [20, 21]),
        ("。本文复用 Captain 反向 BFS 闭包范式作 FP 对照，以 LLM 零样本软评分替代 GNN 训练。SIEM 规则引擎作为 LotL 下界基线", [8]),
        ("。"),
    ])
    _px(doc, [
        ("LLM 与安全分析。综述工作梳理了 LLM 在网络安全中的应用", [4]),
        ("；LogGPT 与提示式日志解析探索 LLM 日志理解", [22, 23]),
        ("。ISPEC 近年工作将 GPT 用于异常检测与入侵检测实践", [28, 30]),
        ("，复杂攻击流量检测强调可解释定责", [29]),
        ("。Text-to-SQL 为自然语言查询编译提供基础", [5, 6]),
        ("；SAQL 支撑流式安全分析查询", [24]),
        ("。本文以 RAG 字段映射保障跨源 join 可执行性", [7]),
        ("，Text-to-SPL 产出经 ESR 校验的 SPL，剪枝阶段仅对候选边批打分。"),
    ])

    doc.add_heading("3  方法", level=1)
    _fig(doc, "fig_architecture.png", "图1  LLM-Trace 总体架构与四段流水线")

    doc.add_heading("3.1  威胁模型与问题定义", level=2)
    _px(doc, [
        ("攻击者能力：能够在已授权终端上执行 LotL 操作，可经由堡垒机横向移动并访问敏感数据库。", [9]),
    ])
    _px(doc, [
        ("防御者能力：拥有异构日志采集与集中存储，具备 UEBA/DLP 告警", [25]),
        ("，但缺乏统一查询语言；分析师可提供自然语言审计意图。"),
    ])
    _p(doc, "目标：设日志经编译器生成实体集合 V 与事件序列，出处图 G=(V,E)，|V|≈10^3 量级/战役。告警节点 a∈V 由规则或 UEBA 触发。给定告警节点 a，在出处图 G 上恢复攻击边子集 E_attack ⊆ E，使 v_start → a 路径可解释且 FP 最小。")
    _p(doc, "链首 v_start（部署，三级）：(T1) UEBA/规则触发告警节点 a 后，取闭包内 a 的直接前驱作为 v_start（告警 1-hop，模拟工单仅定位末跳异常；§5.7 表7c）；(T2) 在 a 的反向闭包子图内取入度为 0 的源点中到 a 最短路径跳数最大者（longest-path 启发式，§5.7 表7b）；(T3) 分析师据 UEBA 工单手工指定初始失陷主机。多前驱时优先攻击边、再按时间戳最早者打破平局。评测以 GT 链首 v1 为上界，三级在 §5.7 分列报告。")

    doc.add_heading("3.2  意图捕获与 RAG 合规注入", level=2)
    _p(doc, "分析师输入自然语言问题。系统从合规知识库检索 Top-k 策略片段，拼接至 LLM 提示，降低字段误映射。检索采用 BM25+向量混合 Top-5。", cites=[7])

    doc.add_heading("3.3  Text-to-SPL 编译与执行", level=2)
    _p(doc, "LLM 将意图映射为 SPL 模板（含时间窗、实体过滤器、join 键），经语法校验与试跑验证可执行性。", cites=[5, 6, 24])

    doc.add_heading("3.4  出处图构建与 Captain 闭包", level=2)
    _px(doc, [
        ("检索结果与主机、会话、文件事件对齐，构建有向出处图 G。以告警节点 a 为 sink，沿依赖边反向 BFS 得到候选闭包 C_E。这与 Captain、UNICORN、PrioTracker 等反向追溯范式一致", [3, 26, 27]),
        ("。"),
    ])

    doc.add_heading("3.5  时空过滤与 MLE 单路径", level=2)
    _p(doc, "对闭包内边 (u,v) 施加 Δt ≤ 3600s 与实体弱交集约束，得到过滤后的边集 C_I。随后，对 e ∈ C_I 批处理请求 LLM 输出语义一致性分数 p(e) ∈ [0,1]，定义语义代价 c(e) = 1 - p(e)。边权设定为 w(e) = -log(max(c(e), ε))。")
    _p(doc, "LLM 剪枝批处理：将闭包边按 (src_entity, dst_entity, event_type) 分组，每组构造短提示：“该边是否属于同一攻击叙事？”输出 YES/NO 概率 p。同组边共享上下文，降低 Token。指纹类计数为去重后的提示模板数。")
    _p(doc, "以 Dijkstra 算法求解 v_start → a 的最小权路径 P* = argmin_{P: v_start→a} Σ_{e∈P} w(e)，输出单条攻击链 E_out = E(P*)。")
    _p(doc, "公平单路径基线：（i）Captain-SinglePath 在 I_causal 子图上以 w=1+0.1·indeg(v) 的 hub 惩罚最短路提取单链（results_captain_singlepath.csv）；（ii）Captain-SinglePath-Rule 在同子图上按事件类型先验（ssh_login、file_transfer 等降权，concurrent_session 升权）加权最短路，代表更强无 LLM 启发式（results_captain_singlepath_rule.csv）。")
    _p(doc, "复杂度：BFS O(|V|+|E|)；I_causal O(|C_E|)；LLM 批 O(|C_I|/batch)；Dijkstra O(|C_I|log|C_I|)。主导项为 LLM API 墙钟。")

    doc.add_heading("4  实验设置", level=1)
    _p(doc, "战役设计：合成零信任战役 C_00–C_19（主集）覆盖办公网、特权运维、数据库渗出三类场景；每战役植入 5 条 GT 攻击边，chain_start 为初始失陷主机上的首次恶意执行。压力子集 C_21–C_25 故意构造与合规条目高度相似但时间窗外联的克隆行为。SEED=42。")
    _p(doc, "ρ 扫描：ρ 控制背景良性事件密度，ρ∈{100,500,1000,3000,5000,10000}。主实验 ρ=3000，约 3268 条日志/战役。")
    _p(doc, "公平基线设置：为保证对照公平性，所有基线均在同一张出处图 G 上运行。")
    _p(doc, " - SIEM-2Rule：2 条 LotL 规则 + 300s 时窗，作为规则下界基线。", cites=[8, 9])
    _p(doc, " - WATSON-simplified：代表基于时间窗的行为聚类。设置 600s 实体窗，用于验证纯时空相关性在咽喉节点处的表现。", cites=[2])
    _p(doc, " - Captain-simplified：代表基于图连通性的反向追溯。输出告警节点反向可达的全闭包边集，作为 FP 爆炸的对照组。", cites=[3])
    _p(doc, " - Captain-SinglePath：I_causal 子图 hub 惩罚最短路，无 LLM。")
    _p(doc, " - Captain-SinglePath-Rule：I_causal 子图事件类型先验加权最短路，无 LLM。")
    _p(doc, " - LLM-Trace（本文）：MLE 单路径输出。")
    _p(doc, "对比分两组：表1 全闭包组解释 FP 爆炸（非公平 F1 对比）；表2 单路径组作公平 F1 对比。")
    _p(doc, "评价指标：攻击边 macro P/R/F1（对 20 战役 TP/FP/FN 求和后计算 P/R/F1）；辅助报告 FP/FN 绝对数、单战役墙钟、Token 消耗、图压缩率。")

    doc.add_heading("4.1  LLM 与复现配置", level=2)
    _p(doc, "LLM 后端：DeepSeek API，模型 deepseek-chat，temperature=0.0（贪婪解码）。剪枝语义阈值 τ=0.85；批处理 batch≤20；I_causal 时间窗 Δt≤3600 s。主实验语义分写入 4.3/llm_trace_cache.json（真实 API 调用）；DRY_RUN=false 为论文数字来源；DRY_RUN=true 仅用于断网调试。")
    _p(doc, "Text-to-SPL 评测集：自建合规查询集 llm_trace_benchmark_v1.csv（500 问句，SEED=42，由 4.2/generate_benchmark.py 生成）；GT 可执行性由规则模板校验，非公开 Text-to-SQL 基准。")
    _p(doc, "基线说明：SIEM/WATSON/Captain 均为仓内 simplified reimplementation（见 docs/BASELINE_DECLARATION.md），捕获核心图范式，非官方开源复现。")

    doc.add_heading("5  实验结果与分析", level=1)

    doc.add_heading("5.1  Text-to-SPL 编译有效性", level=2)
    _p(doc, "评测集为自建 500 条自然语言合规查询（llm_trace_benchmark_v1.csv），分为三个难度层级：L1 单源查询（如“查找主机 A 的外联记录”）、L2 跨源关联（如“查找用户 B 登录 VPN 后的数据库操作”）、L3 复杂时空约束（如“查找告警前 10 分钟内的特权进程树”）。")
    _p(doc, "实验表明，500 问句 ESR 达 100%。该评测仅验证查询编译与字段映射，不参与 §5.3 攻击边 F1 聚合。", cites=[7, 5])
    _table_from_data(doc, "表1a  Text-to-SPL ESR 按难度分层（Full LLM-Trace vs +Schema）",
                     ["难度", "问句数", "ESR(+Schema)", "ESR(Full+RAG)"],
                     [
                         ["easy (L1)", "150", "88.0%", "100%"],
                         ["medium (L2)", "200", "93.5%", "100%"],
                         ["hard (L3)", "150", "52.0%", "100%"],
                     ])
    _fig(doc, "Fig_4_1_ESR_Comparison.png", "图2  Text-to-SPL ESR 对比")
    _p(doc, "Takeaway：RAG 字段映射对 hard 级跨源 join 决定性（52%→100%）；该评测 GT 由规则模板校验，与溯源 F1 实验独立。")

    doc.add_heading("5.2  端到端对比：FP 压缩与定责", level=2)
    _px(doc, [
        ("如表1所示，SIEM 针对 LotL 攻击 F1=0", [8, 9]),
        ("。WATSON 的 FP 触顶 50000", [2]),
        ("。Captain-simplified 全闭包 FP 高达 3168", [3]),
        ("。"),
    ])
    _p(doc, "LLM-Trace 通过强制输出单条 MLE 路径，牺牲了极少量的召回率（FN=4，未能覆盖并行攻击分支），换取 FP 的极度压缩（3168 → 4），macro-F1 达 0.96。")
    _table_from_data(doc, "表1  全闭包 FP 爆炸对照（ρ=3000，20战役聚合；非公平 F1 对比）",
                     ["System", "Precision", "Recall", "F1-Score", "FP", "FN", "Time_ms"],
                     [
                         ["SIEM", "0.000", "0.000", "0.000", "2", "100", "6.6"],
                         ["WATSON", "0.002", "1.000", "0.004", "50000", "0", "51.6"],
                         ["Captain", "0.031", "1.000", "0.059", "3168", "0", "2.2"],
                         ["LLM-Trace", "0.960", "0.960", "0.960", "4", "4", "928332.8"]
                     ])
    _p(doc, "注：SIEM/WATSON/Captain 为仓内 simplified 基线，非 NDSS 原文官方实现；表1 用于说明全闭包 FP 不可审阅，公平 F1 对比见表2。", size=9)
    _fig(doc, "fig_baseline_prf.png", "图3  四系统攻击边 P/R/F1 对比")
    _p(doc, "ρ 扫描（ρ∈{100,…,10000}）显示 Captain 全闭包 FP 随噪声近似线性膨胀，而 LLM-Trace 单路径 FP 在 ρ=3000–10000 区间保持个位数（ρ=3000 时 FP=4，ρ=10000 时 FP≤8），体现语义剪枝对 hub 爆炸的抑制。")
    _p(doc, "Takeaway：宽窗/全闭包基线的高 Recall 来自边集纳入方式，非精准定责；表1 回答“为何不能直接用闭包定责”。")

    doc.add_heading("5.3  单路径公平对比：LLM 的增量价值", level=2)
    _p(doc, "表2 将输出维度对齐为单路径。Captain-SinglePath（hub 惩罚最短路）macro-F1=0.92、FP=8；Captain-SinglePath-Rule（事件类型手工先验加权：ssh_login/file_transfer 降权、concurrent_session 升权）F1=0.90、FP=10，表明静态规则先验在咽喉语义克隆场景反而劣于简单 hub 惩罚。LLM-Trace F1=0.96、FP=4，相对最强无 LLM 基线提升约 4 个百分点。")
    _p(doc, "定性案例 C_08：闭包经 I_causal 后仍含 161 条候选边；Captain-SinglePath 在咽喉 hub 处误选 concurrent_session 语义克隆边（与合规 tar/chmod 模板同形）；LLM-Trace 结合 RAG 策略条目与命令客体语义，将可见边压至 5 条并保留 v1→v6 攻击链。", cites=[7, 2])
    _table_from_data(doc, "表2  单路径公平对比（ρ=3000）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN", "Time_ms"],
                     [
                         ["Captain-SinglePath-Rule", "否", "0.9000", "0.9000", "0.9000", "10", "10", "92.06"],
                         ["Captain-SinglePath", "否", "0.9200", "0.9200", "0.9200", "8", "8", "94.08"],
                         ["LLM-Trace", "是", "0.9600", "0.9600", "0.9600", "4", "4", "928332.8"],
                     ])
    _p(doc, "注：三系统均在同一出处图 G 与 I_causal 子图上运行；LLM-Trace 额外调用 deepseek-chat 语义打分。", size=9)
    _p(doc, "Takeaway：LLM 增益发生在咽喉处语义判别，而非路径提取本身；不宜仅用全闭包 Captain F1=0.059 论证优势。")

    doc.add_heading("5.4  三级消融与拓扑剪枝", level=2)
    _p(doc, "表3 显示，L2 仅加入时空硬过滤（I_causal），F1 仍为 0.059，FP 依然高达 3168。只有在 L3 加入 LLM 语义 MLE 单路径后，F1 才跃迁至 0.96。L2 与 L1 边集相同，因为 I_causal 仅删除远离时间窗的边，咽喉内良性边仍保留。图5 以 C_08 战役为例，直观展示了节点从 162 降至 6，边从 161 降至 5 的拓扑剪枝过程。")
    _table_from_data(doc, "表3  三级消融结果",
                     ["Level", "Description", "F1", "FP"],
                     [
                         ["L1", "Captain 全闭包", "0.059", "3168"],
                         ["L2", "+ I_causal 时空过滤", "0.059", "3168"],
                         ["L3", "+ LLM MLE 单路径", "0.960", "4"]
                     ])
    _fig(doc, "fig_three_level_ablation.png", "图4  三级消融 F1 与 FP（对数轴）")
    _fig(doc, "fig_4442_c08_topology_pruning.png", "图5  C_08 战役拓扑剪枝前后对比")
    _p(doc, "Takeaway：时空硬过滤无法单独解决咽喉误报，语义 MLE 是实现 FP 压缩的必要条件。")

    doc.add_heading("5.5  RAG 消融与语义克隆压力测试", level=2)
    _p(doc, "在主集上，RAG 开/关 macro-F1 约为 0.94/0.92，增益边际。主集 0.94 vs 0.92 差距小，因主集合规线索已编码在事件类型中。")
    _px(doc, [
        ("但在压力子集 C_21–C_25 上，无 RAG 时 F1=0.6，开 RAG 后 F1=1.0", [7]),
        ("。这表明 RAG 的核心价值在于应对与合规操作在字面上高度相似的克隆攻击。"),
    ])
    _table_from_data(doc, "表4  压力子集 RAG 消融",
                     ["Mode", "Enable_RAG", "FP", "FN", "TP", "Precision", "Recall", "F1"],
                     [
                         ["LLM-Trace (w/ RAG)", "True", "0", "0", "25", "1.0", "1.0", "1.0"],
                         ["w/o RAG", "False", "10", "10", "15", "0.6", "0.6", "0.6"]
                     ])
    _p(doc, "Takeaway：RAG 在合规克隆战役上提供外部策略判别。另：RAG 消融 multiseed（seeds 42–44）逐战役 F1 落在 0.6–1.0，macro 约 0.90–0.96（results_441_multiseed_summary.csv），属 RAG 开关对照实验，与表2 主实验 results_431.csv 配置不同，不得与表2 混读。")

    doc.add_heading("5.6  成本与延迟权衡", level=2)
    _p(doc, "Captain-SinglePath 仅需约 94 ms/20 战役，LLM-Trace 总墙钟约 928 s。单战役（C_08）冷启动 P95 墙钟为 10.51 s，其中 LLM 剪枝耗时超 95%，Token 消耗约 17648。")
    _table_from_data(doc, "表6  精度—成本帕累托（ρ=3000，20 战役）",
                     ["System", "F1 (GT链首)", "FP", "Time_ms", "LLM Token"],
                     [
                         ["Captain-SinglePath", "0.92", "8", "94", "0"],
                         ["Captain-SinglePath-Rule", "0.90", "10", "92", "0"],
                         ["LLM-Trace", "0.96", "4", "928333", "~17648/战役"],
                     ])
    _fig(doc, "fig08_latency_stack.png", "图6  管线分段延迟 P95")
    _p(doc, "Takeaway：LLM-Trace 以约 4pp F1 增益换取 ~10^4× 延迟与 Token 成本，适用于 Tier-2/3 离线定责，不适用于毫秒级在线阻断。")

    doc.add_heading("5.7  链起点先验（Oracle）敏感性分析", level=2)
    _p(doc, "MLE 路径提取依赖 chain_start。表7 仅报告完整 API 管线（deepseek-chat + llm_trace_cache.json）；mock 重放结果见仓库脚本 scripts/run_oracle_sensitivity.py。")
    _table_from_data(doc, "表7  链起点敏感性（Full API）",
                     ["Oracle", "P", "R", "F1", "说明"],
                     [
                         ["GT 链首 + LLM-Trace", "0.960", "0.960", "0.960", "results_431.csv"],
                         ["longest-path 启发式 + LLM-Trace", "0.780", "0.780", "0.780", "results_oracle_heuristic_api.csv"],
                         ["UEBA 1-hop + LLM-Trace", "1.000", "0.200", "0.333", "results_oracle_ueba_1hop_api.csv"],
                     ])
    _table_from_data(doc, "表7b  启发式链首下单路径公平对比（ρ=3000，同一 longest-path 源点）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN"],
                     [
                         ["Captain-SinglePath-Heuristic", "否", "0.740", "0.740", "0.740", "26", "26"],
                         ["LLM-Trace-Heuristic-FullAPI", "是", "0.780", "0.780", "0.780", "22", "22"],
                     ])
    _p(doc, "注：数据来自 results_captain_singlepath_heuristic.csv 与 results_oracle_heuristic_api.csv。无 GT 链首时 LLM 仍优于最强无 LLM 单路径基线（+4pp），但均显著低于 GT 设定。", size=9)
    _table_from_data(doc, "表7c  UEBA 告警 1-hop 链首公平对比（ρ=3000）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN"],
                     [
                         ["Captain-SinglePath-UEBA-1hop", "否", "1.000", "0.200", "0.333", "0", "80"],
                         ["LLM-Trace-UEBA-1hop-FullAPI", "是", "1.000", "0.200", "0.333", "0", "80"],
                     ])
    _p(doc, "注：UEBA 1-hop 下 LLM 与 Captain 完全一致（F1=0.33），语义剪枝无法弥补链首过近；生产需 T2 启发式或 T3 分析师指定初始失陷主机。", size=9)
    _p(doc, "Takeaway：longest-path 启发式（0.78）为无人工线索时的默认部署选项；UEBA 告警仅定位末跳，不可替代链首。")

    _p(doc, "表8 给出逐战役 F1（GT 链首；macro F1=0.96，FN=4）。数据：4.3/results_per_campaign_f1_431.csv。")
    _table_from_data(doc, "表8  逐战役攻击边 F1（ρ=3000，GT chain_start）",
                     ["Campaign", "F1", "Campaign", "F1"],
                     [
                         ["C_00", "0.8", "C_10", "1.0"],
                         ["C_01", "0.8", "C_11", "1.0"],
                         ["C_02", "1.0", "C_12", "1.0"],
                         ["C_03", "0.8", "C_13", "1.0"],
                         ["C_04", "1.0", "C_14", "1.0"],
                         ["C_05", "1.0", "C_15", "1.0"],
                         ["C_06", "1.0", "C_16", "1.0"],
                         ["C_07", "1.0", "C_17", "1.0"],
                         ["C_08", "1.0", "C_18", "1.0"],
                         ["C_09", "0.8", "C_19", "1.0"],
                     ])

    doc.add_heading("5.8  词汇表扰动与共适应缓解", level=2)
    _p(doc, "为检验合成基准与评测管线的共适应风险，将图中 3 类 action（file_archive→data_bundle、file_transfer→data_export、permission_change→priv_escalate）改名，不改 LLM 提示硬编码。Captain-SinglePath-Rule 的手工先验仍引用旧词汇，扰动后 F1 维持 0.90（与表2 原始 0.90 相同，未随词汇漂移改善亦未额外恶化）。LLM-Trace 通过 RAG 别名表桥接缓存键，F1 维持 0.94；无桥接时降至 0.88（表9）。对比表明：动态词汇映射可部分解耦共适应，但 RAG 桥接与表2 完整管线（0.96）之间仍有 2pp 落差。")
    _table_from_data(doc, "表9  词汇表扰动（GT 链首，ρ=3000）",
                     ["Setting", "P", "R", "F1"],
                     [
                         ["Baseline（原始词汇，LLM+cache）", "0.940", "0.940", "0.940"],
                         ["改名图 + Captain-Rule（未更新先验）", "0.900", "0.900", "0.900"],
                         ["改名图 + LLM + RAG 别名桥接", "0.940", "0.940", "0.940"],
                         ["改名图 + LLM（无 RAG 桥接）", "0.880", "0.880", "0.880"],
                     ])
    _p(doc, "注：数据来自 results_vocab_perturbation.csv（scripts/run_vocab_perturbation.py）。表9 使用简化评分路径（批处理缓存命中、无 path refine），故 baseline F1=0.94；表2 主实验 F1=0.96 来自 results_431.csv 完整 engine_llm_trace 管线。", size=9)

    doc.add_heading("5.9  外部效度：DARPA 层次对照", level=2)
    _px(doc, [
        ("DARPA TC 系统调用级切片（ρ=1000）上 LLM-Trace F1_LLM≈0.057", [10]),
        ("：该结果界定方法不适用无语义 syscall 图，而非目标域内失效。主结论仅适用于具备账户/策略/命令客体等业务语义的应用层合规日志。"),
    ])
    _table_from_data(doc, "表10  DARPA schema 切片",
                     ["dataset", "scenario", "|V|", "|E|", "P_LLM", "R_LLM", "F1_LLM", "F1_Captain"],
                     [
                         ["ZTA_slice", "c00_alert", "1096", "1086", "0.6", "0.03", "0.0571", "0.1689"]
                     ])
    _p(doc, "Takeaway：LLM-Trace 无法 zero-shot 泛化到无语义的底层系统调用图。其有效性严格限定在具备丰富业务语义的应用层合规审计场景。")

    doc.add_heading("6  讨论与局限性", level=1)
    _p(doc, "任务不对称性：Captain 输出全闭包边集，LLM-Trace 输出单路径。在 macro-F1 上比较，LLM-Trace 的优势部分来自“只输出一条路径”的设定。若真实攻击存在并行分叉，单路径 Recall<1 是必然的（本基准 FN=4）。多路径扩展需改为 k-shortest paths 或社区检测，Token 线性增。")
    _p(doc, "LLM 增益幅度：相对最强无 LLM 基线 F1 0.92→0.96，增益有限但可复现；价值主要体现在咽喉语义克隆判别（§5.3 C_08）与 Text-to-SPL 编译闭环，而非数量级性能跃迁。")
    _p(doc, "算法深度：本文为 RAG+Text-to-SPL+图剪枝的系统集成；相较 ThreaTrace、ShadeWatcher 等 GNN 方案", cites=[18, 19])
    _p(doc, "，本文以预训练 LLM 语义先验替代专用模型训练，贡献在工程闭环与可解释定责。")
    _p(doc, "基线声明：不得将本文 F1=0.96 与 WATSON、Captain 原文指标直接数值对比。", cites=[2, 3])
    _p(doc, "数据规模与评测共适应：主实验为 20 战役合成基准。§5.8 词汇表扰动表明：无 RAG 桥接时 F1 降至 0.88，RAG 别名桥接可维持 0.94（简化管线）；Captain-Rule 扰动后仍为 0.90——表2 的 4pp 增益可能部分反映同一生成世界内的共适应。")
    _p(doc, "链首部署：表7c 表明 UEBA 1-hop 下 LLM 与 Captain 均为 F1=0.33，LLM 不替代链首定位；表7b 的 longest-path 启发式（0.78）为默认可部署项。主结论锚定「应用层语义日志 + 可获取链首线索（启发式或人工）」。")
    _p(doc, "适用边界与 DARPA 负面对照：DARPA TC 系统调用切片（表10）F1_LLM≈0.057 表明无语义 syscall 图不在适用域内；该结果应作为边界条件写入摘要与结论，而非附录式一笔带过。")
    _p(doc, "成本与部署：单战役 ~1.8 万 Token 限制大规模实时部署；指纹缓存与批量化是后续优化方向。与工业 SIEM 的关系：LLM-Trace 不替代关联引擎，而是消费其告警与检索结果。部署形态可以是 Splunk Enterprise Security 上的定制 App，或独立 Python 服务异步消费 Kafka 告警流。")
    _p(doc, "伦理与合规：合成数据不含真实 PII；若迁移至生产日志，须脱敏与访问控制。LLM 幻觉可能导致错误 SPL 查询生产数据，试跑行数上限与只读沙箱为强制环节。")

    doc.add_heading("7  结论", level=1)
    _p(doc, "LLM-Trace 为 ZTA Tier-2/3 应用层合规日志的可复现审计原型。GT 链首：0.92→0.96；longest-path：0.74→0.78；UEBA 1-hop：双方 0.33。词汇表扰动下 RAG 桥接维持 F1=0.94。ESR=100% 与 F1 分属独立实验。真实脱敏日志验证留作后续工作。")

    doc.add_heading("参考文献", level=1)
    for ref in _load_refs():
        _p(doc, _format_ei(ref), size=10)

    doc.save(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
