# -*- coding: utf-8 -*-
import csv
import json
import os

from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

FIRST_LINE_INDENT = Pt(21)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_EI_Conference_Paper_v17.docx")

REPRO_MAPPING_ROWS = [
    ["表3", "溯源 F1", "4.3/results_431.csv", "4.3/run_43_exp.py", "GT 链首 F1；时延见表15"],
    ["表4", "条件增益边界", "4.3/results_gain_subset_summary.csv", "scripts/export_per_campaign_gain_boundary.py", "辅助；全集 LLM F1=0.98 非主数字"],
    ["表9", "链首部署谱系", "多 CSV", "scripts/run_oracle_*.py 等", "汇总表；明细见表10"],
    ["表10", "部署轨 F1", "4.3/results_oracle_inferred_api.csv", "scripts/run_oracle_inferred_api.py", "T1b 链首；复用 llm_trace_cache.json"],
    ["表11", "词汇扰动", "4.3/results_vocab_perturbation.csv", "scripts/run_vocab_perturbation.py", "简化评分路径；F1=0.94 非主数字"],
    ["表12", "链首盲化", "4.3/results_chain_start_blind_eval.csv", "scripts/run_chain_start_blind_eval.py", "节点ID随机重映射"],
    ["表15", "冷跑时延", "4.3/results_api_cold_latency.csv + results_local_qwen_macro_431.csv", "scripts/run_api_cold_latency.py 等", "仅 cold；企业生产以冷跑为准"],
    ["表A2", "链首恢复率", "4.3/results_chain_start_accuracy.csv", "scripts/eval_chain_start_accuracy.py", "附录；分战役明细"],
    ["表A3", "逐战役 F1", "4.3/results_per_campaign_f1_431.csv", "4.3/run_43_exp.py", "附录"],
    ["表A4", "盲化F1", "4.3/results_chain_start_blind_f1.csv", "scripts/run_chain_start_blind_f1.py", "Captain单路径重放"],
]

PER_CAMPAIGN_F1 = [
    ("C_00", "0.8"), ("C_01", "0.8"), ("C_02", "1.0"), ("C_03", "0.8"), ("C_04", "1.0"),
    ("C_05", "1.0"), ("C_06", "1.0"), ("C_07", "1.0"), ("C_08", "1.0"), ("C_09", "0.8"),
    ("C_10", "1.0"), ("C_11", "1.0"), ("C_12", "1.0"), ("C_13", "1.0"), ("C_14", "1.0"),
    ("C_15", "1.0"), ("C_16", "1.0"), ("C_17", "1.0"), ("C_18", "1.0"), ("C_19", "1.0"),
]


def _appendix_reproducibility(doc):
    doc.add_heading("附录 A  实验口径与可复现映射", level=1)
    _p(doc, "主结论以表3（GT 链首 F1=0.96）与表10（T1b 部署轨 F1=0.96）为准；其余表格为辅助分析或不同实验设定，不得与主数字并列。")
    _table_from_data(doc, "表A1  实验口径对照（表→CSV→脚本）",
                     ["论文表", "指标", "CSV", "脚本", "口径说明"],
                     REPRO_MAPPING_ROWS)
    _p(doc, "复现命令（根目录）：python 4.3/run_43_exp.py（表3）；python scripts/run_oracle_inferred_api.py（表10）；python scripts/eval_chain_start_accuracy.py（表A2）；python scripts/run_local_qwen_validate.py（表14，需本地 vLLM）。")
    _p(doc, "表A2  T1b 链首恢复率分战役（ρ=3000；与正文表9 MACRO 20/20 对应）", bold=True, size=10.5, indent=False)
    _table_from_data(doc, "",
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
    _p(doc, "表A3  逐战役攻击边 F1（GT 链首，ρ=3000；聚合 F1=0.96，FN=4）", bold=True, size=10.5, indent=False)
    _table_from_data(doc, "",
                     ["Campaign", "F1", "Campaign", "F1"],
                     [[PER_CAMPAIGN_F1[i][0], PER_CAMPAIGN_F1[i][1], PER_CAMPAIGN_F1[i+10][0], PER_CAMPAIGN_F1[i+10][1]] for i in range(10)])
    _p(doc, "表A4  盲化后 Captain 单路径 F1（T1b 链首；口径不同于表10）", bold=True, size=10.5, indent=False)
    _table_from_data(doc, "",
                     ["设定", "P", "R", "F1", "FP", "FN"],
                     [
                         ["T1b 后缀 hub（原始 ID）", "0.90", "0.90", "0.90", "10", "10"],
                         ["T1b 纯拓扑 hub（原始 ID）", "0.90", "0.90", "0.90", "10", "10"],
                         ["T1b 纯拓扑 hub（盲化 ID）", "0.94", "0.94", "0.94", "6", "6"],
                     ])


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


def _px(doc, segments, bold=False, size=10.5, align=None, indent=True):
    r = doc.add_paragraph()
    if align:
        r.alignment = align
    elif indent:
        r.paragraph_format.first_line_indent = FIRST_LINE_INDENT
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


def _p(doc, text, bold=False, size=10.5, align=None, cites=None, indent=True):
    if cites:
        _px(doc, [(text, cites)], bold=bold, size=size, align=align, indent=indent)
        return
    r = doc.add_paragraph()
    if align:
        r.alignment = align
    elif indent:
        r.paragraph_format.first_line_indent = FIRST_LINE_INDENT
    run = r.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold

def _fig(doc, name, caption, w=5.4, note=None):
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
    c.paragraph_format.first_line_indent = None
    if c.runs:
        c.runs[0].font.size = Pt(9)
    if note:
        n = doc.add_paragraph(note)
        n.alignment = WD_ALIGN_PARAGRAPH.CENTER
        n.paragraph_format.first_line_indent = None
        if n.runs:
            n.runs[0].font.size = Pt(8)
    doc.add_paragraph()


def _takeaway(doc, text):
    _p(doc, f"Takeaway：{text}")

def _table_from_data(doc, title, headers, rows):
    _p(doc, title, bold=True, size=10.5, indent=False)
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
    _p(doc, "（投稿：ISPEC 2026 — Information Security Practice and Experience）", size=10, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    doc.add_paragraph()

    _p(doc, "摘要", bold=True, indent=False)
    _px(doc, [
        ("零信任架构要求对终端与特权访问实施持续验证与事后审计", [1]),
        ("。Tier-2/3 合规审计主要依赖堡垒机、4A 与数据库等应用层日志。现有出处图方案在此场景下面临显著瓶颈：WATSON 类宽窗行为抽象在咽喉节点易引发误报膨胀", [2]),
        ("，而 Captain 类反向闭包追溯虽具备高召回率，但其输出的庞大候选集在实战中缺乏可审阅性", [3]),
        ("；同时，纯大语言模型（LLM）生成的查询缺乏可执行校验，难以应对复杂的跨源关联", [4]),
        ("。尽管 Text-to-SQL 为自然语言编译提供了基础", [5, 6]),
        ("，但尚未有效覆盖异构合规日志。为此，本文提出 LLM-Trace，一种面向离线单路径定责的审计原型。该系统通过 RAG 注入企业合规约束", [7]),
        ("，将分析师意图编译为可执行 SPL，并在反向闭包子图上进行批处理语义打分，最终提取最大似然（MLE）攻击路径。实验结果表明，在合成应用层基准下，LLM-Trace 在理想链首与自动推断链首设定中均取得 0.96 的 F1 分数，其性能增益精准聚焦于传统启发式算法失效的高混淆度节点。此外，DARPA 负面对照", [10]),
        ("界定了本方法对业务语义的严格依赖；而本地 7B 模型的部署实验（F1=0.90）则量化了数据不出域约束下的精度折损。LLM-Trace 为缓解底层日志关联与高阶合规语义间的鸿沟提供了有效的工程参考。"),
    ])
    _p(doc, "关键词：零信任；合规审计；Text-to-SPL；出处图；大语言模型", size=10, indent=False)

    doc.add_heading("1  引言", level=1)
    _px(doc, [
        ("本文讨论零信任环境下 Tier-2/3 合规审计所依赖的应用层日志，包括堡垒机会话、4A 特权操作与数据库审计；节点含有账户、审批策略、数据分级等业务语义，与 DARPA Transparent Computing", [10]),
        ("等系统调用级溯源不在同一抽象层，§5.9 以 DARPA 切片作语义层次负面对照。"),
    ])
    _px(doc, [
        ("零信任架构（ZTA）要求对终端与身份持续验证", [1]),
        ("。分析师需在堡垒机、4A、库审等异构源间编写 SPL/SQL/DSL，手工成本高。LotL 攻击", [9]),
        ("削弱 Sigma 规则 SIEM 的召回与可解释性", [8]),
        ("；零信任落地后日志规模快速扩大，SOC 工单中单次跨源 join 常需 30–45 分钟。"),
    ])
    _px(doc, [
        ("现有出处图路线仍难同时满足三方面需求：WATSON 类行为抽象", [2]),
        ("在咽喉节点引入大量良性边；Captain 类反向 BFS 全闭包", [3]),
        ("在 ρ=3000 时 FP 可达数千；纯 LLM 生成查询缺少可执行校验", [4, 5]),
        ("。可编译检索、闭包 FP 压缩与攻击边定责尚未在同一框架内贯通。"),
    ])
    _px(doc, [
        ("本文提出 LLM-Trace：以 RAG 注入合规约束", [7]),
        ("，经 Text-to-SPL 编译查询，在 Captain 式反向子图上批处理语义打分并提取 MLE 单路径（chain_start→alert 单链，不覆盖并行分叉）；LLM 仅处理闭包后百边级候选，以控制 Token 与延迟。"),
    ])
    _p(doc, "（1）单路径定责：GT 链首 F1=0.96（表3），+4pp 增益集中于 S_gain（表4）；T1b 部署轨 0.88→0.96（表10）。")
    _p(doc, "（2）链首部署与适用边界：表9 给出 T1a–T2 对照；附录 A2 为分战役链首明细；DARPA 对照见表13。")
    _p(doc, "（3）可复现与部署：表→CSV→脚本映射见附录 A；本地 Qwen2.5-7B F1=0.90（§5.10）与冷跑时延（表15）；Text-to-SPL ESR=100%（§5.1）为辅助验证。")

    doc.add_heading("2  相关工作", level=1)
    _px(doc, [
        ("出处图与攻击检测。CamFlow 将系统调用与文件/网络事件组织为全系统溯源图", [11]),
        ("；HOLMES、POIROT 通过信息流关联与攻击模式对齐检测 APT", [12, 13]),
        ("；Kairos、ProvDetector、MORSE 进一步研究溯源图上的异常检测与告警分诊", [14, 15, 16]),
        ("。上述工作多以内核级因果依赖定义节点与边语义，输出多为可疑子图或异常评分，通常不对应分析师的自然语言查询意图，也难以压缩为单条可审阅的攻击定责链。本文处理的应用层合规日志（堡垒机会话、4A 特权操作、数据库审计等）与之不在同一抽象层：节点带有账户、审批策略、数据分级等业务属性，误报更多来自与合规条目同形的高相似操作，而非 syscall 依赖膨胀。WATSON 以会话级抽象降噪", [2]),
        ("，StreamSpot 在流式异构图上检测系统级异常", [17]),
        ("，二者仍属系统或会话粒度，评价目标均非攻击边定责。§5.9 将结合 DARPA syscall 切片说明无语义图上的适用边界。"),
    ])
    _px(doc, [
        ("实时检测与事后追溯。Captain 将梯度规则与溯源图 GNN 结合实现自适应检测", [3]),
        ("；ThreaTrace、ShadeWatcher 分别基于 GNN 与推荐模型开展威胁追踪", [18, 19]),
        ("；NoDoze、RapSheet 聚焦溯源告警分诊与关联挖掘", [20, 21]),
        ("。本文不复用其专用模型训练路线，而是沿用 Captain 反向 BFS 闭包生成候选边集作 FP 对照，以 LLM 零样本语义软评分替代 GNN 训练，在闭包后百边量级候选集上完成咽喉处攻击边判别。SIEM 规则引擎作为 LotL 场景的规则下界基线", [8]),
        ("。"),
    ])
    _px(doc, [
        ("LLM 与安全分析。综述工作归纳了 LLM 在网络安全中的主要应用方向", [4]),
        ("；LogGPT 及提示式日志解析研究检验了 LLM 理解日志语义的可行性", [22, 23]),
        ("。ISPEC 近年亦有将 GPT 用于异常检测与入侵检测的实践工作", [28, 30]),
        ("，复杂攻击流量检测同样强调可解释定责", [29]),
        ("。Text-to-SQL 为自然语言查询编译提供基础", [5, 6]),
        ("，SAQL 面向流式安全分析查询", [24]),
        ("。本文以 RAG 注入合规字段映射，使跨源 join 可执行", [7]),
        ("；Text-to-SPL 生成并经 ESR 校验的 SPL 完成检索，剪枝阶段仅对闭包内候选边批处理打分，与全图生成式查询及端到端闭包输出相区分。"),
    ])

    doc.add_heading("3  方法", level=1)
    _fig(doc, "fig_architecture.png", "图1  LLM-Trace 总体架构与四段流水线（意图捕获与 RAG → Text-to-SPL → Captain 闭包 → MLE 单路径剪枝）")

    doc.add_heading("3.1  威胁模型与问题定义", level=2)
    _px(doc, [
        ("攻击者能力：可在已授权终端执行 LotL 操作，经堡垒机横向移动并访问敏感数据库。", [9]),
    ])
    _px(doc, [
        ("防御者能力：具备异构日志采集与集中存储及 UEBA/DLP 告警", [25]),
        ("，但无统一查询语言；分析师可提供自然语言审计意图。"),
    ])
    _p(doc, "目标：日志编译后得到实体集 V 与事件序列，构成出处图 G=(V,E)，|V|≈10^3/战役。告警节点 a∈V 由规则或 UEBA 触发。给定 a，在 G 上恢复攻击边子集 E_attack ⊆ E，使 v_start→a 路径可解释且 FP 最小。")
    _p(doc, "链首 v_start 部署谱系（实验对照见 §5.7）：(T1a) UEBA 告警 1-hop——取闭包内 a 的直接前驱；(T1b) 自动推断——在闭包诱导子图源点集 S 上打分 argmax_s[0.5·norm_depth(s)+0.3·norm_hub(s)+0.2·rule_prior(s)]，depth 为 s→a 最短路跳数，hub 惩罚基于入度 hub_raw=1/(1+indeg(s))（§5.8 盲化检验：去除 _v2/_v3/_v4 后缀硬编码后链首恢复率不变），rule_prior 含 ssh_login/proxy_connect/permission_change 三项弱先验；α=0.5,β=0.3,γ=0.2 固定；(T2) longest-path——S 中 depth 最大源点；(T3) 分析师手工指定。评测上界为 GT 链首 v1。")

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
    _p(doc, "战役设计：主集 C_00–C_19 为合成零信任战役，覆盖办公网、特权运维与数据库渗出；每战役 5 条 GT 攻击边，chain_start 为初始失陷主机上的首次恶意执行。压力子集 C_21–C_25 构造与合规条目同形、但落在时间窗外的克隆行为。SEED=42。")
    _p(doc, "ρ 扫描：ρ 控制背景良性密度，取值 {100,500,1000,3000,5000,10000}；主实验 ρ=3000，约 3268 条日志/战役。")
    _p(doc, "基线设置：各方法在同一出处图 G 上运行。")
    _p(doc, " - SIEM-2Rule：2 条 LotL 规则，300s 时窗。", cites=[8, 9])
    _p(doc, " - WATSON-simplified：600s 实体窗行为聚类，检验咽喉处时空相关性。", cites=[2])
    _p(doc, " - Captain-simplified：反向全闭包边集，作 FP 对照。", cites=[3])
    _p(doc, " - Captain-SinglePath：I_causal 子图 hub 惩罚最短路，无 LLM。")
    _p(doc, " - Captain-SinglePath-Rule：I_causal 子图事件先验加权最短路，无 LLM。")
    _p(doc, " - LLM-Trace（本文）：MLE 单路径。")
    _p(doc, "对比分两档：表2 示全闭包 FP 膨胀（非公平 F1）；表3 在单路径设定下比 F1。")
    _p(doc, "评价指标：攻击边 P/R/F1（20 战役 TP/FP/FN 聚合）；另报 FP/FN、单战役墙钟、Token 与图压缩率。")

    doc.add_heading("4.1  LLM 与复现配置", level=2)
    _p(doc, "LLM 后端（主实验）：DeepSeek API，模型 deepseek-v4-flash（非思考模式，temperature=0.0 贪婪解码）。deepseek-chat 为兼容别名，路由至 V4-Flash。剪枝语义阈值 τ=0.85；批处理 batch≤20；I_causal 时间窗 Δt≤3600 s。主实验语义分写入 4.3/llm_trace_cache.json（真实 API 调用）；DRY_RUN=false 为论文数字来源；DRY_RUN=true 仅用于断网调试。")
    _p(doc, "本地部署补充实验（§5.10）：相同管线与 20 战役设置下，以 Qwen2.5-7B-Instruct（vLLM，RTX 4090 24GB）作开放权重替代后端；结果仅用于部署边界分析，不替代表3。", size=10.5)
    _p(doc, "Text-to-SPL 评测集：自建合规查询集 llm_trace_benchmark_v1.csv（500 问句，SEED=42，由 4.2/generate_benchmark.py 生成）；GT 可执行性由规则模板校验，非公开 Text-to-SQL 基准。")
    _p(doc, "基线说明：SIEM/WATSON/Captain 均为仓内 simplified reimplementation（见 docs/BASELINE_DECLARATION.md），捕获核心图范式，非官方开源复现；表3 数值不得解读为对 NDSS 原文系统的直接超越。")

    doc.add_heading("4.2  实验口径", level=2)
    _p(doc, "为避免多套 engine 路径与 cache 策略导致数字混读，主结论以表3（GT 链首 F1=0.96）与表10（T1b 部署轨 F1=0.96）为准；其余为辅助分析。完整映射见附录 A。")

    doc.add_heading("5  实验结果与分析", level=1)

    doc.add_heading("5.1  Text-to-SPL 编译有效性", level=2)
    _p(doc, "评测集 llm_trace_benchmark_v1.csv 含 500 条自建合规问句，分三级：L1 单源（如查主机 A 外联）、L2 跨源 join（如用户 B 登 VPN 后的库操作）、L3 含时空约束（如告警前 10 分钟特权进程树）。")
    _p(doc, "对比两档 Text-to-SPL 编译上下文：+Schema（仅注入 M_schema 字段表）与 +Schema+RAG（在 M_schema 之上追加 K_rag 合规字段映射/跨源 join 键）。该组实验度量 ESR，验证 RAG 对编译成功率的影响，不涉及 §5.3 出处图剪枝。", cites=[7, 5])
    _p(doc, "500 问句 macro ESR 为 100%（+Schema+RAG 档）。GT 由规则模板校验；属辅助验证，未对照公开 Text-to-SQL 或安全查询基准。")
    _table_from_data(doc, "表1  Text-to-SPL ESR 按难度分层（+Schema vs +Schema+RAG）",
                     ["难度", "问句数", "ESR(+Schema)", "ESR(+Schema+RAG)"],
                     [
                         ["easy (L1)", "150", "88.0%", "100%"],
                         ["medium (L2)", "200", "93.5%", "100%"],
                         ["hard (L3)", "150", "52.0%", "100%"],
                     ])
    _fig(
        doc,
        "Fig_4_1_ESR_Comparison.png",
        "图2  Text-to-SPL 各难度层级执行成功率 ESR（+Schema vs +Schema+RAG，500 问句自建合规查询基准）",
        note="注：ESR 衡量可执行 SPL 编译成功率，非溯源 F1，亦非 Spider/BIRD 等公开 Text-to-SQL 基准。",
    )
    _takeaway(doc, "RAG 模块将 L3 级跨源查询的编译成功率从 52% 提升至 100%，证明了单纯的大语言模型难以直接跨越异构日志的结构差异。外部合规知识的注入是确保复杂审计意图转化为可执行检索指令的关键前提。")

    doc.add_heading("5.2  端到端对比：FP 压缩与定责", level=2)
    _px(doc, [
        ("如表2所示，SIEM 针对 LotL 攻击 F1=0", [8, 9]),
        ("。WATSON 的 FP 触顶 50000", [2]),
        ("。Captain-simplified 全闭包 FP 高达 3168", [3]),
        ("。"),
    ])
    _p(doc, "LLM-Trace 输出单条 MLE 路径，FN=4（未覆盖并行攻击分支），FP 由 3168 降至 4，F1 为 0.96。")
    _table_from_data(doc, "表2  全闭包 FP 爆炸对照（ρ=3000，20战役聚合；非公平 F1 对比）",
                     ["System", "Precision", "Recall", "F1-Score", "FP", "FN"],
                     [
                         ["SIEM", "0.000", "0.000", "0.000", "2", "100"],
                         ["WATSON", "0.002", "1.000", "0.004", "50000", "0"],
                         ["Captain", "0.031", "1.000", "0.059", "3168", "0"],
                         ["LLM-Trace", "0.960", "0.960", "0.960", "4", "4"],
                     ])
    _p(doc, "注：SIEM/WATSON/Captain 为仓内 simplified 重实现，非原文官方系统；本表说明全闭包 FP 不可审阅，公平 F1 对比见表3。", size=9)
    _fig(doc, "fig_baseline_prf.png", "图3  四系统攻击边 Precision/Recall/F1 对比（GT 链首，ρ=3000，20 战役聚合；对应表2）")
    _p(doc, "ρ 扫描（ρ∈{100,…,10000}）显示 Captain 全闭包 FP 随噪声近似线性膨胀；LLM-Trace 单路径 FP 在 ρ=3000–10000 区间保持个位数（ρ=3000 时 FP=4，ρ=10000 时 FP≤8）。")
    _takeaway(doc, "传统全闭包追溯在应用层日志中引发了严重的误报膨胀（FP 高达 3168），其高召回率在实战中缺乏可审阅性。LLM-Trace 将误报压缩至个位数，证明了在离线审计场景下，单路径提取相较于子图候选具有更高的工程可用性。")

    doc.add_heading("5.3  单路径公平对比与条件增益", level=2)
    _p(doc, "表3 在单路径设定下对比三系统（GT 链首，评测上界）。Captain-SinglePath F1=0.92、FP=8；Captain-SinglePath-Rule F1=0.90、FP=10；LLM-Trace F1=0.96、FP=4。相对 Captain-SinglePath 提升 4 个百分点，相对 Captain-Rule 提升 6 个百分点。")
    _p(doc, "表4 按 Captain 表现划分子集：S_gain 为 Captain F1<1.0 的四场战役。宏观 +4pp 主要来自 S_gain（ΔF1=+0.40）；其余 16 场 Captain 已为 F1=1.0，LLM 无增量。该增益不可外推至 UEBA 1-hop 部署轨（§5.7）。")
    _p(doc, "案例 C_08：I_causal 后仍含 161 条候选边；Captain-SinglePath 在 hub 处误选 concurrent_session 克隆边；LLM-Trace 结合 RAG 策略与命令客体语义，输出 5 条边并保留 v1→v6 攻击链。", cites=[7, 2])
    _table_from_data(doc, "表3  单路径公平对比（ρ=3000）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN"],
                     [
                         ["Captain-SinglePath-Rule", "否", "0.9000", "0.9000", "0.9000", "10", "10"],
                         ["Captain-SinglePath", "否", "0.9200", "0.9200", "0.9200", "8", "8"],
                         ["LLM-Trace", "是", "0.9600", "0.9600", "0.9600", "4", "4"],
                     ])
    _p(doc, "注：三系统在同一出处图 G 与 I_causal 子图上运行，链首为 GT v1。Captain 为仓内 simplified 实现；时延见表8/表15。", size=9)
    _table_from_data(doc, "表4  条件增益边界（GT 链首，ρ=3000）",
                     ["子集", "战役数", "Captain F1", "LLM F1", "ΔF1"],
                     [
                         ["全集", "20", "0.92", "0.98", "+0.06"],
                         ["S_gain（Captain<1.0）", "4", "0.60", "1.00", "+0.40"],
                         ["S_hub（|C_I|≥100 且经 v2/v3/v4）", "20", "0.92", "0.98", "+0.06"],
                         ["S_hub∩S_gain", "4", "0.60", "1.00", "+0.40"],
                     ])
    _p(doc, "注：S_gain 仅依 Captain-SinglePath（GT 链首）划分。全集 LLM F1=0.98 来自逐战役重放，与表3 主数字 0.96 管线不同，不得混读。", size=9)
    _takeaway(doc, "LLM 的性能增益并非全局均匀分布，而是高度集中于传统启发式算法失效的咽喉节点子集（S_gain）。这表明大模型的核心价值在于突破纯拓扑特征的理论瓶颈，解决高混淆度节点处的语义定责难题。")

    doc.add_heading("5.4  三级消融与拓扑剪枝", level=2)
    _p(doc, "表5 按三级管线报告 F1 与 FP。L1/L2 以多边集输出评测，L3 以 MLE 单路径评测。L2 已启用 I_causal（Δt≤3600 s、实体弱交集），但 20 战役平均 |E| 与 L1 相同（163；C_08 均为 161，I剪枝=0%），故 F1/FP 不变——咽喉噪声边同窗且同实体，未被该硬过滤剔除。L3 将平均 |E| 压至 5（C_08：161→5），F1 升至 0.96。")
    _table_from_data(doc, "表5  三级消融结果",
                     ["Level", "Description", "Avg |E|", "F1", "FP"],
                     [
                         ["L1", "Captain 全闭包（多边集）", "163", "0.059", "3168"],
                         ["L2", "+ I_causal 时空过滤（多边集）", "163", "0.059", "3168"],
                         ["L3", "+ LLM MLE 单路径", "5", "0.960", "4"],
                     ])
    _p(doc, "注：Avg |E| 为 20 战役宏平均边数；L1/L2 评测协议相同，L3 为单路径输出。", size=9)
    _fig(doc, "fig_three_level_ablation.png", "图4  三级消融 F1 与 FP 对比（ρ=3000）；FP 为对数坐标（log scale）")
    _takeaway(doc, "I_causal 在本基准上不削减咽喉 FP；FP 压缩来自 L3 语义 MLE 单路径。")

    doc.add_heading("5.5  RAG 消融与语义克隆压力测试", level=2)
    _p(doc, "在主集上，RAG 开/关 F1 约为 0.94/0.92，增益边际。主集 0.94 vs 0.92 差距小，因主集合规线索已编码在事件类型中。")
    _px(doc, [
        ("但在压力子集 C_21–C_25 上，无 RAG 时 F1=0.6，开 RAG 后 F1=1.0", [7]),
        ("。这表明 RAG 的核心价值在于应对与合规操作在字面上高度相似的克隆攻击。"),
    ])
    _table_from_data(doc, "表6  压力子集 RAG 消融",
                     ["Mode", "Enable_RAG", "FP", "FN", "TP", "Precision", "Recall", "F1"],
                     [
                         ["LLM-Trace (w/ RAG)", "True", "0", "0", "25", "1.0", "1.0", "1.0"],
                         ["w/o RAG", "False", "10", "10", "15", "0.6", "0.6", "0.6"]
                     ])
    _takeaway(doc, "RAG 在主集上的增益虽呈边际效应，但在合规克隆压力子集上实现了 F1 从 0.6 至 1.0 的关键恢复。这表明外部合规知识的注入是应对高相似度 LotL 攻击的必要机制，弥补了模型仅依赖字面语义进行判别的局限性。")

    doc.add_heading("5.6  成本与延迟权衡", level=2)
    _p(doc, "Captain-SinglePath 仅需约 94 ms/20 战役。LLM-Trace 部署时延以表15 API 冷跑为准（20 战役总墙钟约 736 s）。单战役 C_08 冷启动 P95 墙钟为 10.51 s（§4.5 分段实测）。")
    _table_from_data(doc, "表7  精度—成本帕累托（ρ=3000，20 战役）",
                     ["System", "F1 (GT链首)", "FP", "Time_ms", "LLM Token"],
                     [
                         ["Captain-SinglePath", "0.92", "8", "94", "0"],
                         ["Captain-SinglePath-Rule", "0.90", "10", "92", "0"],
                         ["LLM-Trace", "0.96", "4", str(int(api_cold_ms)), "~21k/战役"],
                     ])
    _fig(doc, "fig08_latency_stack.png", "图5  管线分段延迟 P95（API 冷启动执行，语义缓存命中≈0%）")
    _table_from_data(doc, "表8  实践成本对照（单战役量级）",
                     ["方式", "典型耗时", "自动化", "适用场景"],
                     [
                         ["分析师手工跨源 join", "30–45 min", "否", "SOC 工单现状（引言引用）"],
                         ["LLM-Trace API 冷跑", "~37 s/战役", "是", "表15，空 cache，20 战役均值"],
                         ["LLM-Trace C_08 冷跑 P95", "~10.5 s", "是", "§5.6 分段实测"],
                         ["Captain-SinglePath", "~5 ms/战役", "是", "无 LLM，F1≤0.92"],
                     ])
    _takeaway(doc, "尽管 LLM-Trace 的单战役延迟（约 37 s）高于传统启发式算法，但相较于真实 SOC 中耗时 30–45 分钟的人工审查，仍大幅提升了分析效率。这一以计算延迟换取误报缩减的工程折中，符合 Tier-2/3 离线定责的实战需求。")

    doc.add_heading("5.7  链首部署谱系", level=2)
    _p(doc, "表3 以 GT 链首 v1（每战役标注的初始失陷节点，oracle）为评测上界；生产须从告警与闭包拓扑推断 v_start（公式见 §3.1）。表9 在 ρ=3000、20 战役上对四设定复跑同一单路径管线：GT 上界（=表3）；T1b 部署（源点集 S 上 depth/hub/弱先验 argmax，推荐轨）；T2 对照（S 中 longest-path）；T1a 下界（UEBA 告警 1-hop 前驱，Recall 上限约 0.2）。")
    _table_from_data(doc, "表9  链首部署谱系汇总（ρ=3000，20 战役）",
                     ["链首设定", "链首来源", "Captain F1", "LLM F1", "链首命中"],
                     [
                         ["GT 上界", "标注 v1（oracle）", "0.92", "0.96", "oracle"],
                         ["T1b 部署", "§3.1 自动推断", "0.88", "0.96", "20/20"],
                         ["T2 对照", "longest-path", "0.74", "0.78", "0/20"],
                         ["T1a 下界", "UEBA 1-hop", "0.33", "0.33", "—"],
                     ])
    _p(doc, "T1b 链首 20/20（附录 A2）故 LLM 仍为 0.96；Captain 0.88 系推断管线与表3 的 I_causal 实现差异。T2 链首 0/20，T1a 下 LLM 与 Captain 同为 0.33（链首过近，语义剪枝无效）。")
    _p(doc, "注：Captain 来自 results_captain_singlepath*.csv，LLM 来自 results_oracle_*_api.csv；T1b 打分不用 attack 标签，语义分复用 llm_trace_cache.json。", size=9)
    _p(doc, "表10 在 T1b 链首下复现表3 的公平对比。命名上，Inferred 表示链首由 §3.1 公式自动推断，不再使用 GT v1；FullAPI 表示 LLM 侧走完整 engine_llm_trace 流程（含 path refine，DRY_RUN=false），语义分以主实验 cache 为主、未命中时仍可调用 API。表3 的 LLM-Trace 即同管线的 GT 链首版；表11 则为省略 path refine 的简化评分路径，不宜与表10 混读。Captain-SinglePath-Inferred 与 LLM-Trace-Inferred-FullAPI 分别对应表3 两系统，剪枝与打分逻辑不变，仅链首来源不同。")
    _table_from_data(doc, "表10  T1b 自动推断链首公平对比（合成基准部署轨）",
                     ["System", "LLM", "P", "R", "F1", "FP", "FN"],
                     [
                         ["Captain-SinglePath-Inferred", "否", "0.880", "0.880", "0.880", "12", "12"],
                         ["LLM-Trace-Inferred-FullAPI", "是", "0.960", "0.960", "0.960", "4", "4"],
                     ])
    _p(doc, "T1b 部署轨上 LLM 较 Captain +8pp（0.88→0.96），与表3 +4pp 同向；链首 20/20 仅在合成基准成立，真实拓扑待验证（§5.8）。")
    _takeaway(doc, "合成基准上，T1b 自动推断链首在不依赖 oracle 时仍可维持 F1=0.96，宜作为推荐部署设定；T2 与 T1a 分别对应启发式链首失效与末跳告警锚定的精度下界，真实告警拓扑下的结论有待进一步验证。")

    doc.add_heading("5.8  共适应检验", level=2)
    _p(doc, "词汇层：将 3 类 action 改名（file_archive→data_bundle 等），不改 LLM 提示硬编码。Captain-Rule 先验仍引用旧词，F1 维持 0.90；LLM 经 RAG 别名桥接维持 0.94，无桥接降至 0.88（表11）。拓扑/ID 层：对 T1b 链首推断做节点 ID 盲化与去除后缀 hub 惩罚（表12）；链首恢复率均为 20/20，表明结果不依赖节点命名后缀，但 depth 与合成拓扑仍耦合。")
    _table_from_data(doc, "表11  词汇表扰动（GT 链首，ρ=3000）",
                     ["Setting", "P", "R", "F1"],
                     [
                         ["Baseline（原始词汇，LLM+cache）", "0.940", "0.940", "0.940"],
                         ["改名图 + Captain-Rule（未更新先验）", "0.900", "0.900", "0.900"],
                         ["改名图 + LLM + RAG 别名桥接", "0.940", "0.940", "0.940"],
                         ["改名图 + LLM（无 RAG 桥接）", "0.880", "0.880", "0.880"],
                     ])
    _p(doc, "注：表11 为简化评分路径（无 path refine），baseline F1=0.94；表3 主实验 F1=0.96 为完整管线。口径见附录 A。", size=9)
    _table_from_data(doc, "表12  链首恢复率盲化检验（ρ=3000，20 战役）",
                     ["设定", "链首恢复率", "说明"],
                     [
                         ["T1b 原始（含后缀 hub 惩罚）", "20/20", "与附录 A2 一致"],
                         ["T1b 纯拓扑 hub（无后缀）", "20/20", "use_suffix_hub=False"],
                         ["T1b 盲化 ID + 纯拓扑 hub", "20/20", "随机 UUID 节点名，SEED=20260707"],
                         ["T2 longest-path（对照）", "0/20", "原始/盲化均为 0/20"],
                     ])
    _p(doc, "注：盲化后 Captain 单路径 F1 见附录 A4；与表10 口径不同。", size=9)
    _takeaway(doc, "本节通过词汇与拓扑双重检验验证鲁棒性：词汇层，RAG 别名映射使系统在 action 改名后仍维持 F1=0.94；拓扑层，ID 盲化下链首恢复率仍为 20/20，表明定责依赖图深度与 hub 结构，而非合成节点命名或过拟合。")

    doc.add_heading("5.9  外部效度：DARPA 层次对照", level=2)
    _px(doc, [
        ("DARPA TC 系统调用级切片（ρ=1000）上 LLM-Trace F1_LLM≈0.057", [10]),
        ("：该结果界定方法不适用无语义 syscall 图，而非目标域内失效。主结论仅适用于具备账户/策略/命令客体等业务语义的应用层合规日志。"),
    ])
    _table_from_data(doc, "表13  DARPA schema 切片",
                     ["dataset", "scenario", "|V|", "|E|", "P_LLM", "R_LLM", "F1_LLM", "F1_Captain"],
                     [
                         ["ZTA_slice", "c00_alert", "1096", "1086", "0.6", "0.03", "0.0571", "0.1689"]
                     ])
    _takeaway(doc, "DARPA syscall 切片 F1≈0.057，表明 LLM-Trace 在无语义底层图上无法 zero-shot 泛化；该结果并非目标域失效，而是说明主实验增益来自对账户/策略/客体等业务语义的处理。适用域因而限定为 Tier-2/3 应用层合规审计，与底层 syscall 溯源形成层次互补。")

    doc.add_heading("5.10  本地部署与后端敏感性", level=2)
    _p(doc, "主实验（表3）使用 DeepSeek-V4-Flash API，F1=0.96。为评估数据不出域约束下的可部署边界，在相同管线（GT 链首、ρ=3000、20 战役）下补充本地 Qwen2.5-7B-Instruct（vLLM，RTX 4090 24GB，语义缓存冷启动）。")
    _p(doc, "动机包括：（1）合规隔离要求日志不出第三方 API；（2）生产溯源以冷跑为主，不宜用 warm-cache 下界；（3）V4-Flash 本地部署需 H200 或 2×A100 80GB 级硬件，24GB GPU 以 7B 模型作替代评估，非等价平替。")
    _table_from_data(doc, "表14  后端敏感性：精度对照（ρ=3000，20 战役，GT 链首）",
                     ["Backend", "Model", "F1", "TP", "FP", "FN", "Cache"],
                     [
                         ["DeepSeek API（主实验）", "deepseek-v4-flash", "0.96", "96", "4", "4", "warm: llm_trace_cache.json"],
                         ["本地 vLLM（补充）", "Qwen2.5-7B-Instruct", "0.90", "90", "10", "10", "cold: 0% 命中"],
                     ])
    _p(doc, "注：两行差异含模型能力、服务拓扑与缓存状态；时延对比不得解读为方法本身的固定加速比。", size=9)
    _table_from_data(doc, "表15  冷跑时延对照（20 战役总墙钟）",
                     ["Backend", "Model", "Total_Wall_s", "Avg_s/战役", "F1", "数据来源"],
                     [
                         ["DeepSeek API", "deepseek-v4-flash", str(api_cold_total_s), str(api_cold_avg_s), "0.96", "results_api_cold_latency.csv"],
                         ["本地 vLLM", "Qwen2.5-7B-Instruct", "302.4", "15.1", "0.90", "results_local_qwen_macro_431.csv"],
                     ])
    _p(doc, f"注：两行均为冷启动（语义缓存命中≈0%）。本地墙钟约为 API 的 {round(302.4 / api_cold_total_s * 100, 0):.0f}%，但 F1 降 6pp。", size=9)
    _table_from_data(doc, "表16  抽检战役 F1 对照（ΔF1≤1pp 为部署可接受阈值）",
                     ["Campaign", "API F1", "Local F1", "ΔF1", "Pass_1pp"],
                     [
                         ["C_01", "0.8", "0.6", "-0.2", "否"],
                         ["C_05", "1.0", "0.6", "-0.4", "否"],
                         ["C_08", "1.0", "1.0", "0.0", "是"],
                     ])
    _p(doc, "本地较 API 多 6 个 FP 与 6 个 FN（F1 降 6pp）；退化集中于 C_00–C_03/C_05，C_08 与 API 一致（F1=1.0）。冷跑单战役墙钟 API 约 33–42 s、本地约 14–18 s。")
    _p(doc, "部署分级：（T0）API 定责轨 F1=0.96；（T1）本地 7B 初筛轨 F1=0.90；（T2）中小模型不可视为 V4-Flash 等价替代。")
    _takeaway(doc, "本地 7B 实验确立了系统在“数据不出域”约束下的部署下界。以 6 个百分点的精度折损换取数据本地化，量化了合规、延迟与定责精度间的工程权衡（trade-off），为企业提供“本地初筛”与“云端定责”的分级架构参考。")

    doc.add_heading("6  讨论与局限性", level=1)
    _p(doc, "方法论边界与性能权衡：LLM-Trace 定位于 RAG、Text-to-SPL 与图剪枝的系统集成。相较于依赖大规模训练的 GNN 方案，本方法引入预训练大模型，以增加推理延迟为代价（API 冷跑约 736 s，本地 7B 模型约 302 s，但仍低于人工审查的 30–45 分钟），换取离线定责阶段的高可解释性与工程闭环能力。此外，本文设定了单路径提取目标，在宏观 F1 对比中与输出全闭包的 Captain 存在任务不对称性；当真实攻击存在并行分叉时，单路径策略的 Recall 小于 1 是不可避免的系统设计折中。", cites=[18, 19])
    _p(doc, "实验效度与合成基准依赖：本文主干实验（表3 基线对比及 +4pp 增益）基于合成的应用层基准，且增益集中于包含咽喉节点的 S_gain 子集。尽管词汇扰动与 ID 盲化实验（§5.8）排除了部分共适应风险，但深度特征（depth）与合成图拓扑结构的耦合风险依然存在。此外，DARPA syscall 切片上的零样本失效（F1≈0.057）划定了本方法的严格外部适用域，即必须依赖携带业务语义的应用层合规日志，无法直接泛化至底层系统调用分析。注：本文复现的 WATSON 与 Captain 均为简化适配版本，指标不宜与原文直接跨域对标。", cites=[2, 3])
    _p(doc, "实战部署前提与伦理约束：在脱离理想环境的部署轨中，LLM-Trace 的效能对链首推断（v_start）具有强依赖。虽然在合成拓扑下，T1b 自动推断取得了与 GT 等同的 0.96，但该结果不可简单外推至 T1a（UEBA 1-hop，F1=0.33）或 T2 场景。未来向企业真实告警拓扑迁移时，真实链首恢复率仍待确证。最后，作为生成式 AI 的安全应用，其实际落地必须配备严格的数据脱敏机制以保护 PII，并强制在只读沙箱内对 LLM 生成的 SPL 进行试跑限流，以物理隔离幻觉带来的操作风险。")

    doc.add_heading("7  结论", level=1)
    _p(doc, "面向零信任架构下 Tier-2/3 审计的语义缺失与误报膨胀问题，本文提出离线单路径定责原型 LLM-Trace。该系统将大语言模型的语义推理与出处图剪枝相结合，通过 RAG 注入合规约束并采用 MLE 提取攻击链。在合成应用层基准上，LLM-Trace 在理想链首（GT）与自动推断链首（T1b）设定下均取得 0.96 的 F1 分数，有效抑制了咽喉节点处的误报。立足于工程实践，本文量化了系统落地的性能边界：云端 API 模式适用于高精度定责；而在数据不出域的合规约束下，本地 7B 模型方案以 6 个百分点的精度折损换取了数据本地化，为企业 SOC 提供了“本地初筛”与“云端定责”的分级部署参考。未来工作将致力于在真实企业脱敏日志中验证该方法的鲁棒性，并探索多路径攻击场景下的召回策略。")

    _appendix_reproducibility(doc)

    doc.add_heading("参考文献", level=1)
    for ref in _load_refs():
        _p(doc, _format_ei(ref), size=10, indent=False)

    doc.save(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
