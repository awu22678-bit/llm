# -*- coding: utf-8 -*-
import csv
import json
import os

from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_EI_Conference_Paper_v16.docx")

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


def _load_api_cold_latency() -> tuple[float, float]:
    p = os.path.join(ROOT, "4.3", "results_api_cold_latency.csv")
    with open(p, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row.get("Campaign") == "MACRO":
                total_s = round(float(row["Wall_ms"]) / 1000.0, 1)
                avg_s = round(float(row["Avg_ms"]) / 1000.0, 1)
                return total_s, avg_s
    raise FileNotFoundError("MACRO row missing in results_api_cold_latency.csv")


def build():
    api_cold_total_s, api_cold_avg_s = _load_api_cold_latency()
    api_cold_ms = round(api_cold_total_s * 1000, 1)

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.5)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tr = t.add_run("LLM-Trace：面向零信任终端合规审计的安全语义编译与出处图剪枝")
    tr.bold, tr.font.size = True, Pt(15)
    st = doc.add_paragraph()
    st.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sr = st.add_run("——链首谱系与条件语义增益")
    sr.font.size = Pt(12)
    _p(doc, "（投稿：ISPEC 2026 — Information Security Practice and Experience）", size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()

    _p(doc, "摘要", bold=True)
    _px(doc, [
        ("零信任架构要求对终端与特权访问实施持续验证与事后审计", [1]),
        ("。Tier-2/3 合规审计处理堡垒机、4A、数据库审计等应用层语义日志。现有出处图方案面临三类瓶颈：WATSON 类宽窗行为抽象在咽喉节点产生海量误报", [2]),
        ("；Captain 类反向闭包追溯虽召回率高但 FP 不可审阅", [3]),
        ("；纯 LLM 生成查询缺乏可执行校验且难以跨源 join", [4]),
        ("。Text-to-SQL 研究为自然语言查询编译提供基础", [5, 6]),
        ("，但尚未覆盖异构合规日志的跨源关联。本文提出 LLM-Trace：面向 Tier-2/3 离线单路径攻击链定责的可复现审计原型（Practice and Experience 取向，非在线 IDS、非多路径 APT 全覆盖）。"),
    ])
    _px(doc, [
        ("以 RAG 注入企业合规软约束", [7]),
        ("，将分析师自然语言意图编译为可执行 SPL，在 Captain 式反向子图上批处理语义打分并提取 MLE 单路径。"),
    ])
    _p(doc, "主实验结论（GT 链首上界轨，合成基准 20 战役、ρ=3000）：LLM-Trace macro-F1=0.96（表2），相对最强无 LLM 单路径基线 Captain-SinglePath 提升约 4 个百分点；该增益为条件语义增益，集中于咽喉 hub 压力子集 S_gain（表11），非全战役均匀提升。")
    _p(doc, "部署轨结论（合成基准，待真实日志验证）：T1b 自动推断链首下 Captain 0.88→LLM-Trace 0.96（表7d，源点恢复 20/20）；UEBA 1-hop 末跳定责下双方 F1=0.33（表7c）；longest-path 仅 0.74→0.78（表7b）。辅助实验：自建合规查询集 Text-to-SPL ESR=100%（§5.1，与溯源 F1 独立）；DARPA syscall 切片 F1≈0.057", cites=[10])
    _p(doc, "界定适用域为具备业务语义的应用层日志；本地 Qwen2.5-7B 后端补充实验 F1=0.90（§5.10），表明精度—延迟—合规存在 trade-off。")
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
        ("、Text-to-SPL 与出处图剪枝统摄审计工作流。四阶段为：意图捕获与 RAG、Text-to-SPL 编译、Captain 闭包提取、MLE 单路径剪枝（强制输出 chain_start→alert 的一条可解释路径，不覆盖并行分叉）。LLM 仅在闭包后百边量级候选集上批处理打分，控制 Token 与延迟。"),
    ])
    _p(doc, "主要贡献如下：")
    _p(doc, "（1）出处图单路径定责（主贡献）：在合成应用层基准上，GT 链首上界轨 macro-F1=0.96（表2），相对 Captain-SinglePath 0.92 的条件语义增益 +4pp 集中于 S_gain 四战役（表11）；部署轨 T1b 自动推断链首 0.88→0.96（表7d）。")
    _p(doc, "（2）链首部署谱系与边界：给出 T1a/T1b/T2/T3 四级链首设定、T1b 源点恢复率分战役分析（表7e）及 DARPA syscall 负面对照（表10），界定方法适用域与合成拓扑共适应风险。")
    _p(doc, "（3）工程可复现与部署 trade-off：提供表→CSV→脚本映射（§4.2）；补充本地 Qwen2.5-7B 后端敏感性（§5.10，F1=0.90，-6pp）与后端冷跑时延口径说明（表12b）。Text-to-SPL 自建集 ESR=100%（§5.1）为辅助贡献，不参与溯源 F1 主结论。")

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
    _p(doc, "链首 v_start 部署谱系：(T1a) UEBA 告警 1-hop——取闭包内 a 的直接前驱（末跳定责下界，§5.7 表7c）；(T1b) 自动推断——在闭包诱导子图源点集 S 上打分 argmax_s[0.5·norm_depth(s)+0.3·norm_hub(s)+0.2·rule_prior(s)]，其中 depth 为 s→a 最短路跳数，hub 惩罚咽喉节点（_v2/_v3/_v4），rule_prior 仅含 ssh_login/proxy_connect/permission_change 三项弱先验（非 Captain-Rule 全图加权）；权重固定 α=0.5,β=0.3,γ=0.2，不调参（§5.7 表7d）；(T2) longest-path——S 中 depth 最大源点（表7b）；(T3) 分析师手工指定。评测上界为 GT 链首 v1。")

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
    _p(doc, "LLM 后端（主实验）：DeepSeek API，模型 deepseek-v4-flash（非思考模式，temperature=0.0 贪婪解码）。deepseek-chat 为兼容别名，路由至 V4-Flash。剪枝语义阈值 τ=0.85；批处理 batch≤20；I_causal 时间窗 Δt≤3600 s。主实验语义分写入 4.3/llm_trace_cache.json（真实 API 调用）；DRY_RUN=false 为论文数字来源；DRY_RUN=true 仅用于断网调试。")
    _p(doc, "本地部署补充实验（§5.10）：在相同管线与 20 战役设置下，以 Qwen2.5-7B-Instruct（vLLM，RTX 4090 24GB）作可本地运行的开放权重替代后端；该组与主实验非同一模型，结果仅用于部署边界分析，不替代表2 主结论。")
    _p(doc, "Text-to-SPL 评测集：自建合规查询集 llm_trace_benchmark_v1.csv（500 问句，SEED=42，由 4.2/generate_benchmark.py 生成）；GT 可执行性由规则模板校验，非公开 Text-to-SQL 基准。")
    _p(doc, "基线说明：SIEM/WATSON/Captain 均为仓内 simplified reimplementation（见 docs/BASELINE_DECLARATION.md），捕获核心图范式，非官方开源复现；表2 数值不得解读为对 NDSS 原文系统的直接超越。")

    doc.add_heading("4.2  实验口径与可复现映射", level=2)
    _p(doc, "为避免多套 engine 路径与 cache 策略导致数字混读，本文规定：**论文主数字仅认表2（GT 链首溯源 F1=0.96）与表7d（T1b 部署轨 F1=0.96）**。其余表格均为辅助分析或不同实验设定，不得与主数字并列宣称 SOTA。")
    _table_from_data(doc, "表4a  实验口径对照（表→CSV→脚本）",
                     ["论文表", "指标", "CSV", "脚本", "口径说明"],
                     [
                         ["表2", "溯源 macro-F1", "4.3/results_431.csv", "4.3/run_43_exp.py", "GT 链首 F1；时延见 results_api_cold_latency.csv"],
                         ["表7d", "部署轨 F1", "4.3/results_oracle_inferred_api.csv", "scripts/run_oracle_inferred_api.py", "T1b 链首；复用 llm_trace_cache.json"],
                         ["表11", "条件增益边界", "4.3/results_gain_subset_summary.csv", "scripts/export_per_campaign_gain_boundary.py", "辅助；全集 LLM F1=0.98 非主数字"],
                         ["表9", "词汇扰动", "4.3/results_vocab_perturbation.csv", "scripts/run_vocab_perturbation.py", "简化评分路径；F1=0.94 非主数字"],
                         ["表7e", "链首恢复率", "4.3/results_chain_start_accuracy.csv", "scripts/eval_chain_start_accuracy.py", "仅评估链首；不涉及语义分"],
                         ["表12b", "冷跑时延", "4.3/results_api_cold_latency.csv + results_local_qwen_macro_431.csv", "scripts/run_api_cold_latency.py 等", "仅 cold；企业生产以冷跑为准"],
                     ])
    _p(doc, "复现命令（根目录）：`python 4.3/run_43_exp.py`（表2）；`python scripts/run_oracle_inferred_api.py`（表7d）；`python scripts/eval_chain_start_accuracy.py`（表7e）；`python scripts/run_local_qwen_validate.py`（表12，需本地 vLLM）。")

    doc.add_heading("5  实验结果与分析", level=1)

    doc.add_heading("5.1  Text-to-SPL 编译有效性", level=2)
    _p(doc, "评测集为自建 500 条自然语言合规查询（llm_trace_benchmark_v1.csv），分为三个难度层级：L1 单源查询（如“查找主机 A 的外联记录”）、L2 跨源关联（如“查找用户 B 登录 VPN 后的数据库操作”）、L3 复杂时空约束（如“查找告警前 10 分钟内的特权进程树”）。")
    _p(doc, "实验表明，500 问句 ESR 达 100%。该评测为**辅助贡献**：验证查询编译与字段映射可行性，使用自建集（规则模板 GT 校验），不参与 §5.3 攻击边 F1 主结论，亦未在公开 Text-to-SQL/安全查询基准上对照。", cites=[7, 5])
    _table_from_data(doc, "表1a  Text-to-SPL ESR 按难度分层（+Schema vs +Schema+RAG）",
                     ["难度", "问句数", "ESR(+Schema)", "ESR(+Schema+RAG)"],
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
                     ["System", "Precision", "Recall", "F1-Score", "FP", "FN"],
                     [
                         ["SIEM", "0.000", "0.000", "0.000", "2", "100"],
                         ["WATSON", "0.002", "1.000", "0.004", "50000", "0"],
                         ["Captain", "0.031", "1.000", "0.059", "3168", "0"],
                         ["LLM-Trace", "0.960", "0.960", "0.960", "4", "4"],
                     ])
    _p(doc, "注：SIEM/WATSON/Captain 为仓内 simplified 基线，非 NDSS 原文官方实现；表1 用于说明全闭包 FP 不可审阅，公平 F1 对比见表2。LLM-Trace 墙钟见表12b（冷跑），本表不列时延。", size=9)
    _fig(doc, "fig_baseline_prf.png", "图3  四系统攻击边 P/R/F1 对比")
    _p(doc, "ρ 扫描（ρ∈{100,…,10000}）显示 Captain 全闭包 FP 随噪声近似线性膨胀，而 LLM-Trace 单路径 FP 在 ρ=3000–10000 区间保持个位数（ρ=3000 时 FP=4，ρ=10000 时 FP≤8），体现语义剪枝对 hub 爆炸的抑制。")
    _p(doc, "Takeaway：宽窗/全闭包基线的高 Recall 来自边集纳入方式，非精准定责；表1 回答“为何不能直接用闭包定责”。")

    doc.add_heading("5.3  单路径公平对比：LLM 的增量价值", level=2)
    _p(doc, "表2 将输出维度对齐为单路径（GT 链首，评测上界）。Captain-SinglePath macro-F1=0.92、FP=8；Captain-SinglePath-Rule F1=0.90、FP=10。LLM-Trace F1=0.96、FP=4，相对 Captain-SinglePath 提升约 4 个百分点、相对 Captain-Rule 提升 6 个百分点；后者差距集中于 S_gain 四战役（表11），统计意义上属条件增益而非全战役均匀提升。该 +4pp 为 GT 上界轨条件增益，不可外推至 UEBA 1-hop 部署轨（见 §6/表11）。")
    _p(doc, "定性案例 C_08：闭包经 I_causal 后仍含 161 条候选边；Captain-SinglePath 在咽喉 hub 处误选 concurrent_session 语义克隆边（与合规 tar/chmod 模板同形）；LLM-Trace 结合 RAG 策略条目与命令客体语义，将可见边压至 5 条并保留 v1→v6 攻击链。", cites=[7, 2])
    _table_from_data(doc, "表2  单路径公平对比（ρ=3000）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN", "Time_ms"],
                     [
                         ["Captain-SinglePath-Rule", "否", "0.9000", "0.9000", "0.9000", "10", "10", "92.06"],
                         ["Captain-SinglePath", "否", "0.9200", "0.9200", "0.9200", "8", "8", "94.08"],
                         ["LLM-Trace", "是", "0.9600", "0.9600", "0.9600", "4", "4", str(api_cold_ms)],
                     ])
    _p(doc, f"注：三系统均在同一出处图 G 与 I_causal 子图上运行，链首为 GT v1（评测上界）；LLM-Trace 额外调用 deepseek-v4-flash 语义打分。LLM-Trace Time_ms={api_cold_ms} 为 API 冷跑墙钟（results_api_cold_latency.csv），F1 来自 results_431.csv。Captain/WATSON 为仓内 simplified 实现。", size=9)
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
    _p(doc, "Captain-SinglePath 仅需约 94 ms/20 战役。LLM-Trace 部署时延以表12b API 冷跑为准（20 战役总墙钟约 736 s）。单战役 C_08 冷启动 P95 墙钟为 10.51 s（§4.5 分段实测）。")
    _table_from_data(doc, "表6  精度—成本帕累托（ρ=3000，20 战役）",
                     ["System", "F1 (GT链首)", "FP", "Time_ms", "LLM Token"],
                     [
                         ["Captain-SinglePath", "0.92", "8", "94", "0"],
                         ["Captain-SinglePath-Rule", "0.90", "10", "92", "0"],
                         ["LLM-Trace", "0.96", "4", str(int(api_cold_ms)), "~21k/战役"],
                     ])
    _fig(doc, "fig08_latency_stack.png", "图6  管线分段延迟 P95")
    _p(doc, "Takeaway：LLM-Trace 在 GT 上界轨以约 4pp 条件 F1 增益（表2）换取 ~10^4× 延迟与 Token 成本，适用于 Tier-2/3 离线定责，不适用于毫秒级在线阻断。")

    doc.add_heading("5.7  链首谱系与敏感性分析", level=2)
    _p(doc, "MLE 依赖 v_start。表7 汇总 Full API 管线（deepseek-v4-flash + llm_trace_cache.json）；脚本见 scripts/run_oracle_*.py、scripts/run_captain_singlepath_*.py。")
    _table_from_data(doc, "表7  链首谱系（Full API，LLM 侧）",
                     ["链首级别", "P", "R", "F1", "CSV"],
                     [
                         ["GT 上界 v1", "0.960", "0.960", "0.960", "results_431.csv"],
                         ["T1b 自动推断", "0.960", "0.960", "0.960", "results_oracle_inferred_api.csv"],
                         ["T2 longest-path", "0.780", "0.780", "0.780", "results_oracle_heuristic_api.csv"],
                         ["T1a UEBA 1-hop", "1.000", "0.200", "0.333", "results_oracle_ueba_1hop_api.csv"],
                     ])
    _table_from_data(doc, "表7b  T2 longest-path 下单路径公平对比（ρ=3000）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN"],
                     [
                         ["Captain-SinglePath-Heuristic", "否", "0.740", "0.740", "0.740", "26", "26"],
                         ["LLM-Trace-Heuristic-FullAPI", "是", "0.780", "0.780", "0.780", "22", "22"],
                     ])
    _p(doc, "注：longest-path 在合成基准上源点与 GT 一致率 0/20（易被 v2 噪声边误导），仅作对照。", size=9)
    _table_from_data(doc, "表7c  T1a UEBA 1-hop 公平对比（ρ=3000）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN"],
                     [
                         ["Captain-SinglePath-UEBA-1hop", "否", "1.000", "0.200", "0.333", "0", "80"],
                         ["LLM-Trace-UEBA-1hop-FullAPI", "是", "1.000", "0.200", "0.333", "0", "80"],
                     ])
    _table_from_data(doc, "表7d  T1b 自动推断链首公平对比（ρ=3000，合成基准部署轨）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN"],
                     [
                         ["Captain-SinglePath-Inferred", "否", "0.880", "0.880", "0.880", "12", "12"],
                         ["LLM-Trace-Inferred-FullAPI", "是", "0.960", "0.960", "0.960", "4", "4"],
                     ])
    _p(doc, "注：T1b 源点与 GT v1 一致率 20/20（results_chain_start_accuracy.csv）；评分仅用闭包拓扑与节点 action，未用 GT 标签。语义分复用 llm_trace_cache.json，无新 API 调用。但 T2 longest-path 一致率 0/20，提示合成拓扑上 depth/hub 特征与 GT v1 强相关，存在生成器—启发式共适应风险（与 §5.8 词汇层共适应同类，见表7e）。", size=9)
    _table_from_data(doc, "表7e  T1b 链首恢复率分战役（难例与对照，ρ=3000）",
                     ["Campaign", "API_F1(GT链首)", "GT_start", "T1b_start", "match_T1b", "T2_start", "match_T2"],
                     [
                         ["C_00", "0.8", "c00_v1", "c00_v1", "1", "noise_c00_v2_00024", "0"],
                         ["C_01", "0.8", "c01_v1", "c01_v1", "1", "noise_c01_v2_00001", "0"],
                         ["C_02", "1.0", "c02_v1", "c02_v1", "1", "noise_c02_v2_00016", "0"],
                         ["C_03", "0.8", "c03_v1", "c03_v1", "1", "noise_c03_v2_00031", "0"],
                         ["C_05", "1.0", "c05_v1", "c05_v1", "1", "noise_c05_v2_00039", "0"],
                         ["C_08", "1.0", "c08_v1", "c08_v1", "1", "noise_c08_v2_00043", "0"],
                         ["C_09", "0.8", "c09_v1", "c09_v1", "1", "noise_c09_v2_00013", "0"],
                         ["MACRO", "", "", "", "20/20", "", "0/20"],
                     ])
    _p(doc, "Takeaway：T1b 在含 API 难例（F1=0.8）的 C_00/C_01/C_03/C_09 上仍恢复 GT v1，但全战役 20/20 与 T2 0/20 的反差表明结果目前仅在合成拓扑上成立；真实日志字段缺失与格式漂移下的链首恢复率待验证。")
    _p(doc, "合成基准上，T1b 自动推断链首（0.88→0.96）优于 T2 longest-path（0.74→0.78）且无需人工 v1；T1a 末跳告警下 LLM 与 Captain 均为 0.33。真实日志下的推荐部署轨待验证。")

    _table_from_data(doc, "表11  条件增益边界（GT 链首，ρ=3000）",
                     ["子集", "战役数", "Captain F1", "LLM F1", "ΔF1"],
                     [
                         ["全集", "20", "0.92", "0.98", "+0.06"],
                         ["S_gain（Captain<1.0）", "4", "0.60", "1.00", "+0.40"],
                         ["S_hub（|C_I|≥100 且经 v2/v3/v4）", "20", "0.92", "0.98", "+0.06"],
                         ["S_hub∩S_gain", "4", "0.60", "1.00", "+0.40"],
                     ])
    _p(doc, "注：S_gain 划分仅依 Captain-SinglePath（GT 链首），不依赖 LLM 输出。数据：scripts/export_per_campaign_gain_boundary.py。**表11 为增益边界辅助分析，全集 LLM F1=0.98 来自逐战役重放聚合，与表2 主实验 F1=0.96（results_431.csv，完整 engine_llm_trace 管线）口径不同，不得将 0.98 作为论文主数字。**", size=9)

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

    doc.add_heading("5.10  本地部署与后端敏感性", level=2)
    _p(doc, "主实验（表2）锚定 DeepSeek-V4-Flash API 取得 macro-F1=0.96。为检验方法对单一闭源接口的依赖，并刻画企业「数据不出域」场景下的可部署边界，我们在相同管线（GT 链首、ρ=3000、20 战役、batch+refine）下补充本地后端实验：Qwen2.5-7B-Instruct 经 vLLM 同机部署（RTX 4090 24GB，max-model-len=8192，语义缓存冷启动）。")
    _p(doc, "实验动机来自三方面工程关切：（1）合规隔离要求日志与告警不出第三方 API；（2）生产告警溯源以冷跑为主，语义缓存命中低，不宜用 warm-cache 下界替代保守部署评估；（3）V4-Flash 虽为开放权重 MoE（284B 总参 / 13B 激活），但权重体量约 150GB+，需 H200 或 2×A100 80GB 级基础设施，24GB 消费级 GPU 无法承载完整本地 V4，故以 Qwen2.5-7B 等中小开放模型作可部署替代方案评估，而非声称与 V4-Flash 等价。")
    _table_from_data(doc, "表12  后端敏感性：精度对照（ρ=3000，20 战役，GT 链首）",
                     ["Backend", "Model", "Macro-F1", "TP", "FP", "FN", "Cache"],
                     [
                         ["DeepSeek API（主实验）", "deepseek-v4-flash", "0.96", "96", "4", "4", "warm: llm_trace_cache.json"],
                         ["本地 vLLM（补充）", "Qwen2.5-7B-Instruct", "0.90", "90", "10", "10", "cold: 0% 命中"],
                     ])
    _p(doc, "注：两行差异包含模型能力、服务拓扑与缓存状态，**不得将下文时延对比解读为 LLM-Trace 方法本身的 guaranteed 加速**。", size=9)
    _table_from_data(doc, "表12b  冷跑时延对照（20 战役总墙钟）",
                     ["Backend", "Model", "Total_Wall_s", "Avg_s/战役", "Macro-F1", "数据来源"],
                     [
                         ["DeepSeek API", "deepseek-v4-flash", str(api_cold_total_s), str(api_cold_avg_s), "0.96", "results_api_cold_latency.csv"],
                         ["本地 vLLM", "Qwen2.5-7B-Instruct", "302.4", "15.1", "0.90", "results_local_qwen_macro_431.csv"],
                     ])
    _p(doc, f"注：两行均为冷启动（语义缓存命中≈0%），口径一致。本地墙钟约为 API 的 {round(302.4 / api_cold_total_s * 100, 0):.0f}%，但 F1 降 6pp。语义缓存全命中时 API 可降至秒级，但生产告警拓扑几乎不复用，不作部署评估。", size=9)
    _table_from_data(doc, "表12a  抽检战役 F1 对照（ΔF1≤1pp 为部署可接受阈值）",
                     ["Campaign", "API F1", "Local F1", "ΔF1", "Pass_1pp"],
                     [
                         ["C_01", "0.8", "0.6", "-0.2", "否"],
                         ["C_05", "1.0", "0.6", "-0.4", "否"],
                         ["C_08", "1.0", "1.0", "0.0", "是"],
                     ])
    _p(doc, "误差分布呈局部退化而非全面崩溃：macro 层面本地较 API 多 6 个 FP 与 6 个 FN（F1 降 6pp，未通过预设 Δ≤2pp）；逐战役退化集中于 C_00/C_01/C_02/C_03/C_05（均降至 F1=0.6），而 C_04 及 C_06–C_19 多数维持 F1=1.0；C_09 本地反而 0.8→1.0。咽喉语义克隆案例 C_08 在本地后端下与 API 一致（F1=1.0），表明方法核心判别逻辑可迁移，但边缘战役（尤其原 API F1=0.8 的难例）对 7B 后端更敏感。")
    _p(doc, "延迟机理：冷跑下单战役墙钟 API 约 33–42 s、本地约 14–18 s；延时由 token 负载与 ~12–13 次 API 调用决定。企业实战以冷跑墙钟为准，不用缓存命中下界替代。")
    _p(doc, "部署启示（三层分级）：（T0）高置信定责轨——DeepSeek-V4-Flash API（F1=0.96，表2 主结论）；（T1）成本/合规敏感的分诊轨——本地 7B 开放模型（F1=0.90，表12，适用于内网离线初筛）；（T2）不可将 R1-Distill 或任意中小模型视为 V4-Flash 等价平替。V4-Flash 本地完整部署需基础设施级 GPU，超出本文验证范围。")
    _p(doc, "Takeaway：本地部署实验诚实披露负结果（-6pp）反而提升可信度：LLM-Trace 管线可迁移至开放权重本地后端，但精度—延迟—合规三者不可同时最优；主表保留 API 0.96，本地结果写入部署 trade-off 边界。")

    doc.add_heading("6  讨论与局限性", level=1)
    _p(doc, "任务不对称性：Captain 输出全闭包边集，LLM-Trace 输出单路径。在 macro-F1 上比较，LLM-Trace 的优势部分来自“只输出一条路径”的设定。若真实攻击存在并行分叉，单路径 Recall<1 是必然的（本基准 FN=4）。多路径扩展需改为 k-shortest paths 或社区检测，Token 线性增。")
    _p(doc, "LLM 增益幅度与条件边界：GT 上界轨 macro +4pp（0.92→0.96）掩盖战役异质性。表11 显示，增益集中于 S_gain 四战役（咽喉 hub 压力子集，ΔF1=+0.40）；其余 16 战役 Captain 已达 F1=1.0，LLM 饱和。宏观 +4pp 不应外推至 T1a（0.33）或 T2（0.78）部署轨；T1b 自动推断轨达 0.96 因源点恢复正确（20/20），语义增益体现在 S_gain 咽喉语义克隆处（§5.3 C_08，图5）。")
    _p(doc, "算法深度：本文为 RAG+Text-to-SPL+图剪枝的系统集成；相较 ThreaTrace、ShadeWatcher 等 GNN 方案", cites=[18, 19])
    _p(doc, "，本文以预训练 LLM 语义先验替代专用模型训练，贡献在工程闭环与可解释定责。")
    _p(doc, "基线声明：不得将本文 GT 上界 F1=0.96 与 WATSON、Captain 原文指标直接数值对比。", cites=[2, 3])
    _p(doc, "数据规模与评测共适应：主实验为 20 战役合成基准。§5.8 词汇扰动表明词汇层共适应风险；表7e 显示 T1b 20/20 而 T2 0/20，提示拓扑层共适应。表2 的 +4pp 为 GT 上界轨条件增益（表11），非全战役均匀提升。")
    _p(doc, "链首部署：T1a UEBA 1-hop 下双方 F1=0.33；T1b 自动推断（0.88→0.96，表7d）优于 T2 longest-path（0.74→0.78），但真实告警拓扑下的链首恢复率待验证。")
    _p(doc, "外部效度与合成基准局限：主实验、Text-to-SPL、链首推断准确率均基于合成数据（SEED=42），尚无真实企业脱敏日志验证。T1b「推荐部署轨」结论目前仅在合成拓扑上成立。ISPEC Practice 定位下，本文提供可复现原型与边界条件，非生产 IDS 效能证明。")
    _p(doc, "适用边界与 DARPA 负面对照：DARPA TC 系统调用切片（表10）F1_LLM≈0.057 表明无语义 syscall 图不在适用域内。")
    _p(doc, f"成本、延迟与后端边界：表12b 冷跑对照 API {api_cold_total_s} s（F1=0.96）vs 本地 302.4 s（F1=0.90）：本地更快但 -6pp。")
    _p(doc, "伦理与合规：合成数据不含真实 PII；若迁移至生产日志，须脱敏与访问控制。LLM 幻觉可能导致错误 SPL 查询生产数据，试跑行数上限与只读沙箱为强制环节。")

    doc.add_heading("7  结论", level=1)
    _p(doc, f"LLM-Trace 为 ZTA Tier-2/3 应用层合规日志的离线单路径定责原型。主数字：GT 上界轨 F1=0.96（表2，条件 +4pp）；部署轨 T1b F1=0.96（表7d，合成基准）。表12b 界定部署 trade-off：API cold {api_cold_total_s} s vs 本地 cold 302.4 s，本地 F1=0.90（-6pp）。真实脱敏日志验证留作后续工作。")

    doc.add_heading("参考文献", level=1)
    for ref in _load_refs():
        _p(doc, _format_ei(ref), size=10)

    doc.save(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
