# -*- coding: utf-8 -*-
import os
import re
import shutil
import ast
import math
import pandas as pd
import docx
from docx.shared import Pt
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(ROOT, "experiment_reports_separate", "publish")
os.makedirs(OUT_DIR, exist_ok=True)

_BUNDLE_DOCX = re.compile(r"^4\.[2345]_.+\.docx$")
_SKIP_SYNC_DIRS = frozenset(
    {
        "experiment_reports_separate",
        "4.2",
        "4.3",
        "4.4",
        "4.5",
        "references",
        ".cursor",
        ".idea",
        ".codebuddy",
        "__pycache__",
    }
)


def discover_bundle_report_dir(root):
    best_p = None
    best_n = 0
    for name in os.listdir(root):
        if name.startswith(".") or name in _SKIP_SYNC_DIRS:
            continue
        p = os.path.join(root, name)
        if not os.path.isdir(p):
            continue
        try:
            docxs = [f for f in os.listdir(p) if f.endswith(".docx")]
        except OSError:
            continue
        n = sum(1 for f in docxs if _BUNDLE_DOCX.match(f))
        if n > best_n:
            best_n = n
            best_p = p
    return best_p if best_n >= 4 else None


def sync_reports_to_bundle_dir(root):
    bundle = discover_bundle_report_dir(root)
    if not bundle:
        return
    mapping = (
        ("4.2_", "section_4_2_experiment_report.docx"),
        ("4.3_", "section_4_3_experiment_report.docx"),
        ("4.4_", "section_4_4_experiment_report.docx"),
        ("4.5_", "section_4_5_experiment_report.docx"),
    )
    for prefix, src_name in mapping:
        src = os.path.join(OUT_DIR, src_name)
        if not os.path.isfile(src):
            continue
        for f in os.listdir(bundle):
            if not f.endswith(".docx") or not f.startswith(prefix):
                continue
            dst = os.path.join(bundle, f)
            shutil.copy2(src, dst)


def mirror_publish_to_legacy_folder():
    legacy = os.path.dirname(OUT_DIR)
    if legacy == OUT_DIR or not os.path.isdir(legacy):
        return
    for f in os.listdir(OUT_DIR):
        if not f.endswith(".docx"):
            continue
        src = os.path.join(OUT_DIR, f)
        dst = os.path.join(legacy, f)
        try:
            shutil.copy2(src, dst)
        except PermissionError:
            pass

def new_doc(title):
    doc = docx.Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal.font.size = Pt(10.5)
    h = doc.add_heading(title, level=0)
    h.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    return doc


def p(doc, text):
    doc.add_paragraph(str(text))


def h1(doc, text):
    doc.add_heading(text, level=1)


def h2(doc, text):
    doc.add_heading(text, level=2)


def table(doc, rows, headers):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    for i, x in enumerate(headers):
        t.rows[0].cells[i].text = str(x)
    for r in rows:
        cells = t.add_row().cells
        for i, x in enumerate(r):
            cells[i].text = str(x)
    return t


def pct(x):
    return f"{float(x) * 100:.2f}%"


def safe_read(path):
    return pd.read_csv(path, encoding="utf-8-sig")


def sample_rows(df, n=6):
    cols = [c for c in ["query_id", "query_idx", "target_db", "nl_intent", "intent", "difficulty", "ground_truth_logic"] if c in df.columns]
    return df[cols].head(n).fillna("").values.tolist(), cols


def build_42():
    doc = new_doc("4.2 跨模态编译准度实验总结报告")
    res = safe_read(os.path.join(ROOT, "4.2", "experiment_results_v2.csv"))
    stress = safe_read(os.path.join(ROOT, "4.2", "experiment_results_stress.csv"))
    bench = safe_read(os.path.join(ROOT, "4.2", "llm_trace_benchmark_v1.csv"))
    stress_bench = safe_read(os.path.join(ROOT, "4.2", "llm_trace_stress_v1.csv"))

    h1(doc, "一、实验定位")
    p(doc, "4.2 实验回答的是一个很基础但绕不开的问题：分析师用自然语言描述防守意图后，LLM-Trace 能不能稳定生成可执行、语义正确、符合安全合规约束的 SPL 或 SQL 查询。这个实验不是在证明模型会“写代码”，而是在证明它能不能把 SOC 场景里的业务语义、数据库结构和合规红线一起编进查询语句里。")

    h1(doc, "二、实验输入与输入来源")
    p(doc, "输入由两部分组成：第一部分是自然语言防守意图，例如“统计上个月各来源 IP 的敏感文件读取频率”或“分析所有部门中正常账号的占比”；第二部分是目标执行环境，包括 Splunk 的 bastion_log 索引、SQLite 中模拟的 auth_4a_log 表，以及 RAG 注入的合规基线。")
    p(doc, "这些输入不是人工随便写几句样例，而是由 generate_benchmark.py 按模板池生成，并用 seed=42 固定。主基准集 llm_trace_benchmark_v1.csv 共 500 条，Splunk 与 SQL 各 250 条，难度比例为 Easy 30%、Medium 40%、Hard 30%。压力测试集 llm_trace_stress_v1.csv 共 75 条，全部为 hard+，用于检查复杂关联、审批白名单、状态变更链路等场景。")
    p(doc, "数据生成后即冻结为 CSV，后续实验只读 CSV，不重新采样。这样做的好处是每次跑出来的结果都对应同一批输入，避免因为样本变化造成指标漂移。")

    h2(doc, "主基准集规模")
    dist = bench.groupby(["target_db", "difficulty"]).size().reset_index(name="count")
    table(doc, dist.values.tolist(), dist.columns.tolist())

    h2(doc, "输入数据样例")
    rows, cols = sample_rows(bench, 8)
    table(doc, rows, cols)

    h1(doc, "三、实验过程")
    p(doc, "实验比较三种编译配置：Vanilla 只给自然语言意图；+Schema 在提示词中增加字段和表结构；Full LLM-Trace 同时注入 C_instruct、M_schema 和 K_rag。每个样本都会分别经过代码生成、代码抽取、物理沙箱执行、语义校验和 Ground Truth 规则校验。SQL 样本还会进一步进入带种子数据的 SQLite Oracle，检查结果是否真的命中应有状态和部门。")
    p(doc, "马尔可夫自反思闭环最多迭代 3 轮。若某一轮生成结果无法执行，系统会把底层错误 Δerror 注入下一轮；若语法通过但语义缺少 JOIN 等关键结构，也会触发下一轮修正。这个设计对应论文里 C^(t+1)=LLM(intent, C^(t), Δerror) 的闭环。")

    h1(doc, "四、实验结果")
    rows = []
    for bl, g in res.groupby(["baseline", "baseline_name"], sort=True):
        syntax = g["syntax_valid"].mean()
        sem = g["semantic_valid"].mean()
        overall = g["overall_valid"].mean()
        gt = g["gt_valid"].dropna().mean()
        avg_iter = g["markov_iters"].mean()
        avg_ms = g["total_time_ms"].mean()
        rows.append([bl[1], len(g), pct(syntax), pct(sem), pct(overall), pct(gt), f"{avg_iter:.2f}", f"{avg_ms:.0f}"])
    table(doc, rows, ["配置", "样本数", "语法通过率", "语义通过率", "整体通过率", "GT通过率", "平均迭代", "平均耗时(ms)"])

    h2(doc, "按难度观察")
    rows = []
    for (name, diff), g in res.groupby(["baseline_name", "difficulty"]):
        rows.append([name, diff, len(g), pct(g["overall_valid"].mean()), pct(g["semantic_valid"].mean())])
    table(doc, rows, ["配置", "难度", "样本数", "整体通过率", "语义通过率"])

    h2(doc, "压力测试")
    rows = []
    for bl, g in stress.groupby(["baseline", "baseline_name"], sort=True):
        rows.append([bl[1], len(g), pct(g["syntax_valid"].mean()), pct(g["semantic_valid"].mean()), pct(g["overall_valid"].mean()), f"{g['markov_iters'].mean():.2f}"])
    table(doc, rows, ["配置", "hard+样本数", "语法通过率", "语义通过率", "整体通过率", "平均迭代"])
    p(doc, "压力集的作用不是追求漂亮数字，而是把模型推到最容易出错的位置：跨表关联、审批链、状态变更、白名单过滤、复杂聚合。这里能看到 Full LLM-Trace 的优势主要来自两点：一是 Schema 让模型不再乱造字段，二是 RAG 让模型知道哪些业务约束不能丢。")

    h1(doc, "五、实验论证")
    p(doc, "4.2 证明了 LLM-Trace 的第一层价值：它可以把“人的防守意图”稳定翻译成“机器可执行查询”。更关键的是，它不是简单把中文翻译成 SQL 或 SPL，而是把字段约束、合规红线、聚合语义和错误反馈同时纳入编译。")
    p(doc, "Vanilla 失败通常不是因为语法不会写，而是因为它不知道安全审计字段该怎么落地。例如它可能把“敏感文件读取”翻成普通 read，而不是绑定 action=file_read 或 command=*sensitive*。+Schema 能减少字段幻觉，但仍可能漏掉业务红线。Full LLM-Trace 则通过 K_rag 把这些红线前置给模型。")

    h1(doc, "六、在论文中解决的问题")
    p(doc, "这个实验支撑论文中 Text-to-SPL / Text-to-SQL 语义编译器的有效性。没有 4.2，后续 4.3 至 4.5 的溯源实验会缺少入口：系统无法可靠地把分析师意图变成可执行查询，也就无法进入图构建、边级语义打分和路径搜索。")

    h1(doc, "七、仍存在的问题")
    p(doc, "4.2 的局限在于基准集虽然覆盖了大量典型 SOC 查询，但仍是模板控制生成。真实企业日志字段命名、状态枚举、权限模型会更加混乱。对于超长意图、多约束嵌套和跨多张业务表的深层推理，模型仍可能生成语法正确但业务偏差的查询，需要在生产系统中继续保留沙箱验证和人工确认。")

    doc.save(os.path.join(OUT_DIR, "section_4_2_experiment_report.docx"))


def build_43():
    doc = new_doc("4.3 端到端轻量级溯源效能实验总结报告")
    r431 = safe_read(os.path.join(ROOT, "4.3", "results_431.csv"))
    r432 = safe_read(os.path.join(ROOT, "4.3", "results_432.csv"))
    raw = os.path.join(ROOT, "4.3", "provenance_raw_logs_nr3000.jsonl")

    h1(doc, "一、实验定位")
    p(doc, "4.3 实验回答的是 LLM-Trace 的核心问题：当攻击链被淹没在大量正常运维日志中时，系统能否从出处图里恢复真实攻击边，而不是像传统图溯源那样把整片依赖森林都拖出来。")

    h1(doc, "二、实验输入与输入来源")
    p(doc, "输入来自 generate_dataset.py 合成的多战役出处图。系统固定 seed=42，构造 20 场 APT 战役，每场战役包含 6 个攻击事件、5 条真实攻击边，因此全局 Ground Truth 为 100 条攻击边。每个事件包含 eid、timestamp、user、action、command、src、dst、is_attack 等字段。")
    p(doc, "背景噪声由三类组成：一是普通并发会话，例如堡垒机登录、4A 代理访问、数据库查询；二是语义克隆噪声，例如打包日志目录、合法备份、审计外传；三是战略投毒边，即故意插入与真实攻击步骤时间接近、命令相似但语义无关的候选操作。噪声密度由 ρ 控制，实验覆盖 ρ=100 到 ρ=10000。")

    h2(doc, "数据样例")
    p(doc, "真实攻击链中的典型事件包括：ssh 登录堡垒机、connect 到 4A 代理、查询核心数据库、chmod 777 临时目录、tar 打包 /var/lib/mysql、scp 或 curl 外传到公网地址。")
    p(doc, "正常噪声则非常接近真实攻击表象，例如 tar -czvf /var/log/nginx/access.tar.gz /var/log/nginx/、scp /backup/logs.tar.gz auditor@198.51.100.x:/intake/。这些操作在字符串层面也有 tar、scp、mysql 等关键词，但业务语义完全不同。")

    h1(doc, "三、实验过程")
    p(doc, "实验对比四类系统：SIEM、WATSON、Captain 和 LLM-Trace。SIEM 使用静态规则，只匹配数据库目录打包和公网外传等强特征；WATSON 使用时空窗口和实体交集，倾向于把同一窗口里的事件全部连起来；Captain 使用反向 BFS 从告警节点回溯依赖；LLM-Trace 则先用 I_causal 做物理候选过滤，再对候选边构造语义指纹，批量调用 LLM 计算 H_sem，最后用 -log(H_sem) 作为边权求最大似然路径。")

    h1(doc, "四、实验结果")
    h2(doc, "4.3.1 固定 ρ=3000 的主实验")
    table(doc, r431.round(4).values.tolist(), r431.columns.tolist())
    p(doc, "结果很清楚：SIEM 的 Recall 为 0，因为攻击使用合法工具并刻意避开强规则；WATSON Recall 为 1.0，但 FP 被截断到 50000，Precision 只有 0.001996；Captain 同样 Recall 为 1.0，但因为反向 BFS 穿过 4A 和堡垒机咽喉节点，FP 达到 3168，F1 只有 0.0594。LLM-Trace 在同一图上取得 Precision=0.96、Recall=0.96、F1=0.96，只漏掉 4 条边并引入 4 条误报。")

    h2(doc, "4.3.2 噪声鲁棒性扫描")
    table(doc, r432.round(4).values.tolist(), r432.columns.tolist())
    p(doc, "当 ρ 从 100 增加到 10000，WATSON 和 Captain 的 F1 快速衰减。Captain 从 0.7634 降到 0.0185，WATSON 从 0.5479 降到 0.0040。LLM-Trace 在 ρ=100、500 时达到 1.0，在 ρ=3000 和 5000 时保持 0.96，在极限底噪 ρ=10000 下仍有 0.92。这个数字比单纯说“抗噪声”更有说服力，因为它是在战略投毒边、语义克隆和多战役并发同时存在的场景下取得的。")

    h1(doc, "五、实验论证")
    p(doc, "4.3 证明了 LLM-Trace 不是靠扩大规则库取胜，而是靠把图搜索问题改写为语义加权路径选择。传统方法的问题在于它们看见的是拓扑相邻或时间相邻，LLM-Trace 看见的是“这条边是否在当前攻击叙事中真的构成因果前驱”。")
    p(doc, "这也解释了为什么 WATSON 和 Captain 的 Recall 很高但没有实际 SOC 价值。它们确实把真边抓进来了，但同时带来成千上万条无关边，分析师仍要在噪声里人工筛。LLM-Trace 的价值在于把攻击链压缩成可以阅读、可以定责、可以复核的少量边。")

    h1(doc, "六、在论文中解决的问题")
    p(doc, "该实验对应论文 RQ2，直接回答“在海量噪声和 4A/堡垒机咽喉节点下，LLM-Trace 是否仍能恢复攻击链”。它支撑 §3.1 中关于 O(k^d) 依赖爆炸的威胁模型，也支撑 §3.5 中 H_sem、语义指纹、MLE 路径搜索的系统设计。")

    h1(doc, "七、仍存在的问题")
    p(doc, "4.3 的弱点在于真实 API 调用代价较高。results_431.csv 中 LLM-Trace 的全量运行时间约 928 秒，这是多战役、冷缓存、大量指纹评估叠加后的批量实验耗时，不能和 4.5.2 的单场冷启动 15–18 秒混用。生产落地时必须依赖缓存、批处理、本地模型或边缘推理降低远程调用成本。")
    p(doc, "此外，若攻击者主动制造大量独立语义指纹，让每条候选边都无法复用缓存，LLM-Trace 的成本优势会被削弱。这一风险应在 §5.1 作为语义操纵和缓存穿透风险讨论。")

    doc.save(os.path.join(OUT_DIR, "section_4_3_experiment_report.docx"))


def build_44():
    doc = new_doc("4.4 核心机制消融实验总结报告")
    rag = safe_read(os.path.join(ROOT, "4.4", "results_441_rag_prf_summary.csv"))
    pruning = safe_read(os.path.join(ROOT, "4.4", "results_442_pruning_ablation.csv"))
    detail = safe_read(os.path.join(ROOT, "4.4", "results_441_rag_ablation.csv"))
    stress_rag = safe_read(os.path.join(ROOT, "4.4", "results_441_stress_rag_prf_summary.csv"))
    stress_detail = safe_read(os.path.join(ROOT, "4.4", "results_441_stress_rag_ablation.csv"))

    h1(doc, "一、实验定位")
    p(doc, "4.4 不再证明整个系统是否有效，而是拆开系统内部机制，检查哪些模块真正起作用。它主要回答两个问题：RAG 合规知识是否真的影响边级语义判断；语义裁剪是否真的把候选图压小，而不是只在论文里说得好听。")

    h1(doc, "二、实验输入与输入来源")
    p(doc, "实验输入仍来自 4.3 的出处图，但聚焦到单场战役和模块开关。RAG 消融使用 ρ=3000 的 20 场战役全量数据，对比 w/ RAG 与 w/o RAG。语义裁剪消融选取 C_08 和 C_05，将同一 Captain 回溯子图分别导出为未裁剪图和裁剪后图。")
    p(doc, "这种设计的好处是控制变量干净：图、告警节点、攻击链 Ground Truth 不变，只改变 RAG 和 pruning 这两个开关。")

    h2(doc, "数据样例")
    p(doc, "典型攻击边是 cXX_v5 -> cXX_v6，即打包数据库目录后外传。RAG 开启时，模型知道 /var/lib/mysql* 打包属于高危数据窃取准备，且外传至未备案公网 IP 是强违规；RAG 关闭时，模型只能凭通用 Linux 命令常识判断，容易把 tar/scp 与正常备份、审计归档混在一起。")

    h1(doc, "三、实验过程")
    p(doc, "4.4.1 对同一批候选边分别运行 enable_rag=True 和 enable_rag=False，记录 TP、FP、FN、Precision、Recall 和 F1，并特别观测咽喉外传边的 H_sem。4.4.2 则分别导出 w/o Pruning 和 w/ Pruning 的 graphml，统计节点数、边数和压缩率。")

    h1(doc, "四、实验结果")
    h2(doc, "4.4.1 RAG 消融结果")
    table(doc, rag.round(4).values.tolist(), rag.columns.tolist())
    p(doc, "常规对抗集覆盖 20 场战役。当前结果显示，w/ RAG 与 w/o RAG 的聚合指标相同，均为 TP=94、FP=6、FN=6、Precision=0.94、Recall=0.94、F1=0.94。因此这里不能写成“常规集上 RAG 将 F1 从 0.90 提升到 0.96”，那与当前 CSV 不一致。更准确的解释是：在常规场景中，通用大模型已经具备较强的基础安全常识，能够识别大多数 ssh、chmod、tar、scp 等常见攻击链路；RAG 在这组样本上没有改变最终 PRF 聚合值，但保留了领域知识锚定和解释约束。")

    h2(doc, "RAG 明细样例")
    show = detail[["Campaign_ID", "Mode", "TP", "FP", "FN", "H_sem_throat", "Path_Retained", "F1"]].head(12)
    table(doc, show.round(4).values.tolist(), show.columns.tolist())

    h2(doc, "高压合规测试集结果")
    table(doc, stress_rag.round(4).values.tolist(), stress_rag.columns.tolist())
    p(doc, "RAG 的实质性贡献主要暴露在高压合规测试集 C_21-C_25。该子集只有 5 场战役、25 条真边，但故意加入了更接近真实生产环境的合规混淆：合法高危运维、审批语义、与攻击命令高度同构的语义克隆。在这一设置下，w/o RAG 从常规集的稳定表现跌至 Precision=0.68、Recall=0.68、F1=0.68，产生 FP=8、FN=8；开启 RAG 后恢复到 Precision=1.00、Recall=1.00、F1=1.00，TP=25、FP=0、FN=0。")

    h2(doc, "高压合规测试集明细")
    show_stress = stress_detail[["Campaign_ID", "Mode", "TP", "FP", "FN", "H_sem_throat", "Path_Retained", "Precision", "Recall", "F1"]]
    table(doc, show_stress.round(4).values.tolist(), show_stress.columns.tolist())
    p(doc, "明细结果可以把失效拆得更清楚：C_21 在关闭 RAG 时虽然咽喉边 H_sem_throat 只有 0.12，但最终 Path_Retained=True，没有形成路径断裂，因此不能把 C_21 归入失败案例。真正断裂的是 C_22、C_23、C_24、C_25，四场均为 TP=3、FP=2、FN=2、F1=0.60。")
    p(doc, "第一类失效是合规语义盲区，主要出现在 C_23 与 C_25。关闭 RAG 后，咽喉边 H_sem_throat 分别为 0.00 和 0.12，Path_Retained=False。也就是说，模型没有企业私有红线和审批约束，无法稳定区分“看起来像备份/运维”的 LotL 操作是否越权，导致真实攻击边在路径搜索中被静默丢弃。")
    p(doc, "第二类失效是启发式注意力劫持，主要出现在 C_22 与 C_24。两场的 H_sem_throat 均为 1.00，但 Path_Retained=False，并出现 FP=2、FN=2。这说明模型并非没有识别到攻击咽喉，而是在候选图中把高仿真的诱饵边也赋予了过高权重，使 Dijkstra 在概率空间中偏离 Ground Truth。RAG 的作用不是简单提高所有危险边得分，而是同时提供红线与白名单，把攻击边抬高，把合规诱饵压低。")

    h2(doc, "4.4.2 语义裁剪结果")
    table(doc, pruning.values.tolist(), pruning.columns.tolist())
    p(doc, "语义裁剪的效果非常直观。C_08 在仅有 I_causal 的候选图中有 162 个节点、161 条边；开启 LLM-Trace pruning 后只剩 6 个节点、5 条边，压缩率为 96.89%。C_05 从 166 个节点、169 条边压缩到 6 个节点、5 条边，压缩率为 97.04%。这不是轻微优化，而是把一片候选依赖森林压回到一条可读的攻击链。")

    h1(doc, "五、实验论证")
    p(doc, "4.4 最重要的结论是：系统性能不是由单个大模型“硬想”出来的，而是由 RAG、I_causal、语义指纹和 pruning 共同完成。尤其是 4.4.2 证明了图坍缩确实发生在数据结构层面，而不是只发生在自然语言叙述里。")
    p(doc, "对 RAG 的论证应分层表述：常规集上，RAG 没有改变当前聚合 PRF，说明通用模型对常见攻击链具备一定开箱即用能力；压力集上，RAG 将 F1 从 0.68 拉回 1.00，说明一旦进入企业私有审批、白名单和合规高危运维混杂的场景，仅靠通用安全先验会发生明显失效。")
    p(doc, "因此，RAG 在 LLM-Trace 中不是普通的上下文补充，而是双向概率锚定：一方面用违规红线兜住隐蔽越权，降低 Type I 漏报；另一方面用合规白名单压制诱饵边，降低 Type II 误报。它把模型从模糊的常识判断收敛到企业场景里的领域判定。")

    h1(doc, "六、在论文中解决的问题")
    p(doc, "该实验对应系统可解释性和模块必要性。4.3 证明系统有效，4.4 则解释为什么有效。特别是 pruning 消融证明了 LLM-Trace 能把 Captain 回溯出的宽图压缩成单链，支撑 4.5.1 和 4.5.2 关于状态空间物理坍缩和运行时可接受性的论证。")

    h1(doc, "七、仍存在的问题")
    p(doc, "4.4 写作时最需要避免的是把常规集和压力集混在一起。常规集当前结果是 0.94 vs 0.94，不支持“常规集显著提升”的说法；压力集才是 RAG 断层收益的主要证据。论文中应分别报告两条轨道，而不是把旧表中的 0.90/0.96 与当前 CSV 混写。")
    p(doc, "另一个问题是 pruning 依赖固定时间窗与实体交集，面对低频、长周期、跨账号接力式 APT，第一层裁剪可能误删真边。这个风险应和 §5.1 的残留风险保持一致。")

    doc.save(os.path.join(OUT_DIR, "section_4_4_experiment_report.docx"))


def build_45():
    doc = new_doc("4.5 系统响应时延与非对称算力置换实验总结报告")
    pipe = safe_read(os.path.join(ROOT, "4.5", "results_452_pipeline_p95_ms.csv"))
    bfs = safe_read(os.path.join(ROOT, "4.5", "results_451_bfs_frontier.csv"))

    h1(doc, "一、实验定位")
    p(doc, "4.5 是工程可用性实验。前面的实验已经证明系统能找准攻击链，但 SOC 真正关心的还有一句话：这套东西跑得够不够快，能不能在实战中用。4.5.1 从图拓扑层面看状态空间是否坍缩，4.5.2 从运行时墙钟角度看端到端时延是否能接受。")

    h1(doc, "二、实验输入与输入来源")
    p(doc, "4.5 沿用 4.3 和 4.4 的出处图，不再重新设计攻击样本。4.5.1 使用 4.4 导出的 graphml 文件，对 C_05 和 C_08 的裁剪前后子图做 BFS 层宽统计。4.5.2 使用 ρ=3000 的工业背景噪声设定，对 C_01、C_05、C_08 三个战役做单次冷启动管线剖析。")
    p(doc, "4.5.2 的协议非常严格：N=1，执行前清空磁盘语义指纹缓存，DRY_RUN=false，真实触发远端 HTTP API 调用。也就是说，这不是热缓存的漂亮数字，而是单场单次冷启动下的保守墙钟估计。")

    h2(doc, "输入数据样例")
    p(doc, "输入不是原始日志文本，而是已经构造好的候选图和战役切片。C_01、C_05、C_08 都包含从初始登录、代理连接、数据库查询、权限变更、数据打包到外传告警的 6 步攻击链。系统需要在背景噪声、语义克隆和咽喉节点依赖中恢复这条链，并记录每个阶段耗时。")

    h1(doc, "三、4.5.1 图拓扑坍缩结果")
    table(doc, bfs.values.tolist(), bfs.columns.tolist())
    p(doc, "BFS 层宽结果说明，未裁剪图在无向物理树视角下会突然膨胀。C_08 的层宽为 [1, 1, 53, 53, 53, 1]，C_05 的层宽为 [1, 1, 53, 53, 57, 1]。这正是传统图溯源在堡垒机、4A 平台和代理节点上遇到的依赖爆炸。")
    p(doc, "裁剪后，两场战役的层宽都恢复为 [1, 1, 1, 1, 1, 1]。这意味着系统没有把分析师带进一张宽图，而是把候选空间压成线性链。4.5.1 的价值在于，它从图结构本身证明了“坍缩”真实发生。")

    h1(doc, "四、4.5.2 端到端管线时延结果")
    table(doc, pipe.values.tolist(), pipe.columns.tolist())
    p(doc, "表中的 C_01、C_05、C_08 是单次冷启动结果：C_01 总时延 17.84 秒，C_05 为 18.34 秒，C_08 为 15.05 秒。Human_Tier3_MTTR_s=2700 秒只是人工基线示意，不与自动化管线采用同一测量协议，论文中应明确写作“人工参考基线”，不能把它当成同实验条件下的直接跑分。")

    h2(doc, "1）本地空间构造与溯源边界切片的低开销")
    p(doc, "T_compile_ms 实际是单场 GT 切片与 Captain 反向边界截取的时间。三个战役均在 0.11–0.12 ms，基本处于内存寻址级别。T_retrieval_ms 是 build_provenance_graph(ρ) 的墙钟时间，约为 66.61–78.48 ms。这里需要特别注意：表中是 66–78 ms，不是 0.66–0.78 ms。")
    p(doc, "这说明管线前端不是瓶颈。无论是图构建还是边界切片，在当前合成图与内存环境下都非常轻。换句话说，系统把慢点隔离到了后面的语义剪枝阶段，而不是卡在传统图处理流程里。")

    h2(doc, "2）语义指纹归并主导的次线性剪枝响应")
    p(doc, "T_LLM_prune_ms 占据总时延的绝对主导，C_01 为 17776.11 ms，C_05 为 18257.32 ms，C_08 为 14967.96 ms，占比均超过 99%。这符合冷启动远端 API 调用的物理现实：即使批处理已经减少调用次数，公网 HTTP 往返、模型排队和自回归解码仍会累积。")
    p(doc, "关键在于，LLM-Trace 没有让耗时随着物理候选边数线性爆炸。系统先把候选边按语义指纹归并，把大量同质命令折叠为少量等价类，再按 batch 发送给模型。这样远端评分对象从物理边数 |E| 降到独立指纹数 |F|，且 |F| 远小于 |E|。这就是 18 秒量级可以成立的原因。")
    p(doc, "如果没有语义指纹归并，咽喉节点附近每条候选边都要走一次模型推断，公网 RTT 会随边数线性堆叠，系统会退化为不可交互的离线分析。")

    h2(doc, "3）非对称算力置换")
    p(doc, "4.5.2 最核心的解释是“非对称算力置换”：系统主动支付十几秒确定性的远端模型推断与网络通信成本，换来对指数级图依赖爆炸的提前截断。这个置换在 SOC 场景里是合理的，因为真正昂贵的不是十几秒 API 调用，而是人被几千条依赖边拖进人工试错。")
    p(doc, "与 2700 秒的人类 Tier-3 参考 MTTR 相比，LLM-Trace 的最差冷启动 18.34 秒不是简单的速度优势，而是把任务形态从“人读宽图”改成“系统给出窄链”。这也是为什么本实验要和 4.5.1 放在一起看：4.5.1 证明宽图被压窄，4.5.2 证明压窄过程在工程时间内完成。")

    h1(doc, "五、实验论证")
    p(doc, "4.5 证明 LLM-Trace 的工程代价是可接受的。虽然引入大模型会带来网络 I/O 与自回归解码延迟，但通过边界切片、语义指纹、批处理和缓存，系统把这部分代价限制在单场冷启动 15–18 秒量级。")
    p(doc, "这也解释了为什么不能只看 LLM 本身的慢。真正的比较对象不是“调用一次 LLM 是否比一次正则慢”，而是“支付少量模型推断成本后，是否避免了整张图的指数级展开”。从这个角度看，4.5 的数据为论文的工程落地提供了核心支撑。")

    h1(doc, "六、在论文中解决的问题")
    p(doc, "4.5 解决的是“能不能用”的问题。4.3 证明找得准，4.4 解释为什么压得住，4.5 则说明它在墙钟时间上没有失控。尤其 4.5.2 将总时延拆成 T_compile、T_retrieval、T_LLM_prune 三段，清楚暴露系统瓶颈，也给后续优化指明方向。")

    h1(doc, "七、仍存在的问题")
    p(doc, "第一，4.5.2 是 N=1 的单轨迹点估计，不是严格 P95。文件名中虽然有 p95_ms，但 note 明确写着 measured;single_shot;n=1。论文中应写成“单次冷启动剖析”或“单轨迹点估计”，不要误写为统计意义上的 P95。")
    p(doc, "第二，当前瓶颈集中在 T_LLM_prune_ms。如果未来遇到 ρ 远高于 3000、且独立语义指纹数量大幅增加的场景，公网远端模型会成为主要限制。进一步降低时延的方向是本地部署小模型、异步批调度、缓存预热和更强的指纹归并。")
    p(doc, "第三，当前图构建是合成数据内存级构建，不能等同于生产数据湖或 SIEM 后端的真实物理 I/O。落地时需要单独评估日志索引、权限查询、跨系统 API 拉取和数据清洗的额外开销。")

    doc.save(os.path.join(OUT_DIR, "section_4_5_experiment_report.docx"))


if __name__ == "__main__":
    build_42()
    build_43()
    build_44()
    build_45()
    mirror_publish_to_legacy_folder()
    sync_reports_to_bundle_dir(ROOT)
    print(OUT_DIR)
