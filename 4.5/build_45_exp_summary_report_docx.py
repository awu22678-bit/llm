# -*- coding: utf-8 -*-
"""4.4–4.5 联动实验总结报告 → .docx（嵌入图与 CSV 表）。设 EXP45_BUILD_ASCII_ONLY=1 仅写 exp45_summary_report_build.docx，失败则 exp45_summary_report_run.docx。"""
import math
import os

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

_ROOT = os.path.dirname(os.path.abspath(__file__))
_BASE44 = os.path.join(_ROOT, "..", "4.4")
OUT = os.path.join(_ROOT, "实验总结报告_4_4与4_5联动.docx")
OUT_ALT = os.path.join(_ROOT, "实验总结报告_4_4与4_5联动_新开保存.docx")
OUT_ASCII = os.path.join(_ROOT, "exp45_summary_report_build.docx")
OUT_ASCII_RUN = os.path.join(_ROOT, "exp45_summary_report_run.docx")


def p(doc, text):
    para = doc.add_paragraph()
    r = para.add_run(text)
    r.font.size = Pt(10.5)


def add_heading(doc, text, level=1):
    return doc.add_heading(text, level=level)


def df_to_table(doc, df, max_rows=200):
    df = df.copy()
    if len(df) > max_rows:
        df = df.head(max_rows)
    t = doc.add_table(rows=1, cols=len(df.columns))
    t.style = "Table Grid"
    for i, c in enumerate(df.columns):
        t.rows[0].cells[i].text = str(c)
    for _, row in df.iterrows():
        cells = t.add_row().cells
        for i, v in enumerate(row):
            if isinstance(v, bool):
                cells[i].text = "True" if v else "False"
            elif isinstance(v, float) and (not math.isfinite(v) if v == v else False):
                cells[i].text = "nan"
            elif isinstance(v, float):
                cells[i].text = f"{v:.6g}" if abs(v) < 0.0001 or abs(v) > 1e5 else f"{v:.4f}".rstrip("0").rstrip(".")
            else:
                cells[i].text = str(v) if v is not None else ""


def add_fig(doc, path, caption, width_in=5.8):
    if os.path.isfile(path):
        p(doc, caption)
        doc.add_picture(path, width=Inches(width_in))
    else:
        p(doc, f"（缺图文件：{path}）")


def main():
    doc = Document()
    t0 = doc.add_heading("实验总结报告：4.4 语义评估与 4.5 拓扑度量联动", 0)
    t0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p(
        doc,
        "本报告依据仓库内当前脚本逻辑、CSV 与图像归纳；对审稿风险的讨论基于常见评审经验推演。"
        "不附虚构文献列表。数据目录：4.5 与 4.4/results_*；若重跑 run_44_exp.py / run_451 / run_exp1，请以最新文件为准。",
    )

    add_heading(doc, "1. 实验在论文中的落点", 1)
    p(
        doc,
        "语义保真度（4.4，法官）：预测攻击链与 Ground Truth 的对齐，RAG 与语义裁剪对 TP/FP/FN 的影响。"
        "拓扑与工程可部署性（4.5，测绘）：剪枝前后导出 GML 快照上无向 BFS 探索波前宽度，从胖图到链图；不显式依赖 GT 对错。"
        "4.5 不能替代 4.4 证明抓对，只证明在固定管线下可分析子图结构被压到单路径形态。",
    )

    add_heading(doc, "2. 重点与要点", 1)
    add_heading(doc, "2.1 重点", 2)
    p(
        doc,
        "（1）MLE 路径导出物为路径图：在无向 BFS 下层宽为 1 主要来自图结构，表述宜为构造性结论，避免过强「鲁棒性」措辞。"
        "（2）Baseline 须区分有向与无向 BFS：无向层宽才能体现 Hub 处组合分支；主文叙事与 metrics 需一致。"
        "（3）C_08 与 C_05 在剪枝后侧序列同为全 1，主图仅保留代表战役（默认 C_08），C_05 以表格支撑正文「语义难例 + 拓扑仍坍缩」。",
    )
    add_heading(doc, "2.2 要点（与当前数据对齐，ρ=3000）", 2)
    p442 = os.path.join(_BASE44, "results_442_pruning_ablation.csv")
    if os.path.isfile(p442):
        df442 = pd.read_csv(p442)
        p(doc, "results_442_pruning_ablation.csv 剪枝边压缩：")
        df_to_table(doc, df442)
    p451u = os.path.join(_ROOT, "results_451_bfs_frontier.csv")
    if os.path.isfile(p451u):
        du = pd.read_csv(p451u)
        du = du[du["BFS_mode"] == "Undirected_Physical_Tree"].copy()
        p(doc, "无向 BFS 波前（results_451_bfs_frontier.csv，Undirected_Physical_Tree）：")
        df_to_table(doc, du[["campaign", "graph", "n_nodes", "n_edges", "layer_count_json"]])
    players = os.path.join(_ROOT, "results_451_frontier_layers.csv")
    if os.path.isfile(players):
        p(doc, "逐层汇总（results_451_frontier_layers.csv）：")
        df_to_table(doc, pd.read_csv(players))
    p441 = os.path.join(_BASE44, "results_441_rag_ablation.csv")
    if os.path.isfile(p441):
        d41 = pd.read_csv(p441)
        sub = d41[d41["Campaign_ID"].isin(["C_05", "C_08"])].copy()
        p(doc, "4.4.1 单场对照摘录（C_05 / C_08）：")
        df_to_table(doc, sub)
    p441s = os.path.join(_BASE44, "results_441_rag_prf_summary.csv")
    if os.path.isfile(p441s):
        p(doc, "4.4.1 二十场汇总（results_441_rag_prf_summary.csv）：")
        df_to_table(doc, pd.read_csv(p441s))
    p452 = os.path.join(_ROOT, "results_452_pipeline_p95_ms.csv")
    if os.path.isfile(p452):
        p(
            doc,
            "4.5.2 主表 results_452_pipeline_p95_ms.csv（勿用未声明的 bench 覆盖）。"
            "n=1 时 note 为 measured;single_shot（单轨迹点估计）；n>1 时为 measured;p95（分段 P95）。"
            "实测默认 results_452_pipeline_p95_ms_measured.csv（PIPELINE_452_OUT）；api_mock/dry_run 为模拟；Human 示意行不参与计时。"
            "T_retrieval 为合成 build_provenance_graph(ρ)，引用 NoDoze 等真实日志工作时须说明不等同生产 SIEM I/O。"
            "多 ρ 见 results_452_pipeline_rho_comparison.csv；DRY_RUN=true 须 PIPELINE_452_ALLOW_DRY=1。",
        )
        df_to_table(doc, pd.read_csv(p452))

    add_heading(doc, "3. 插图（论文引用）", 1)
    add_fig(
        doc,
        os.path.join(_ROOT, "fig_451_frontier_bars.png"),
        "图 1  Fig.4-5-1  无向 BFS 波前宽度（默认 C_08）：I_causal 子图 vs MLE 路径导出。",
    )
    add_fig(
        doc,
        os.path.join(_ROOT, "fig_452_pipeline_latency.png"),
        "图 2  Fig.4-5-2  管线延迟堆叠条（CSV note=measured 时为 P95 实测堆叠）。",
    )

    add_heading(doc, "4. 问题与解决", 1)
    rows = [
        ("4.4/4.5 指标混读", "误以为 C_05 语义差则 4.5 必差", "4.5 不读 GT；MLE 仍输出单路径 GML，无向 BFS 层宽可全 1。"),
        ("叙事数字与实测不符", "手册示例波前列与 CSV 不一致", "以 results_451_bfs_frontier.csv 为准，拒绝改数凑故事。"),
        ("术语风险", "仅靠时间戳、随意 O(k^d)", "改为 I_causal（时序+实体弱锚定）、波前宽度/组合分支；MLE 写最小负对数似然路径。"),
        ("图表冗余", "C_08/C_05 双子图几乎相同", "主图仅一场；C_05 保留 CSV；环境变量 FIG_451_PAPER_CAMPAIGN 可换主图战役。"),
        ("LLM 复现", "日志 API=0", "缓存命中；全新调用需换 LLM_CACHE_FILE 或清空缓存。"),
        (
            "452",
            "mock 与正文混淆",
            "以 note 中 api_http/api_mock 为准；实测默认 results_452_pipeline_p95_ms_measured.csv；主表示意勿动。",
        ),
    ]
    tbl = doc.add_table(rows=1, cols=3)
    tbl.style = "Table Grid"
    hdr = ["问题", "表现", "处理"]
    for i, h in enumerate(hdr):
        tbl.rows[0].cells[i].text = h
    for a, b, c in rows:
        cells = tbl.add_row().cells
        cells[0].text = a
        cells[1].text = b
        cells[2].text = c

    add_heading(doc, "5. 深度讨论", 1)
    p(
        doc,
        "构造性结论：剪枝后层宽为 1 与路径子图导出一致，不宜夸大为与 GT 无关的魔法鲁棒。"
        "单场与汇总：C_05 在明细中暴露诱饵问题，汇总 F1 仍高，须在正文交代避免 cherry-picking 印象。"
        "有向 vs 无向：与 SOC 双向排查叙事挂钩时再强调无向 BFS，避免度量与故事错位。"
        "后续可增强多 ρ 波前曲线、加大 PIPELINE_452_N 稳 P95、种子与模型版本敏感性。",
    )

    add_heading(doc, "6. 复现命令", 1)
    p(
        doc,
        "cd 4.5 → python run_451_bfs_frontier.py → python run_exp1_complexity_validation.py；"
        "452：run_452_pipeline_bench / run_452_rho_compare_bench 默认写 results_452_pipeline_p95_ms_measured.csv；"
        "示意主表 results_452_pipeline_p95_ms.csv 仅 run_exp1 或未测场景。PIPELINE_452_RHO_LIST、SNAPSHOT_RHO、DRY_RUN=false。"
        "GML 缺失时在 4.4 运行 run_44_exp.py。主图默认 C_08。"
        "极端 ρ 单战役：4.5/rho100k_c05_standalone/run_rho100k_c05.py。",
    )

    add_heading(doc, "7. 论文章节分工（第4章 / 第5章）", 1)
    p(
        doc,
        "第4章（含4.5）正文：仅保留与主结论强相关的 ρ、代表战役与 Fig.4-5-1/4-5-2 主设定；不必将「极端 ρ 压测」写成核心性能主张。"
        "第5章「局限与讨论」：集中写成本—精度—工程边界——高 ρ 下 Captain 候选边增多时，语义指纹等价类降低 LLM 侧评估单元数，"
        "但远程调用仍为按批顺序的同步阻塞 HTTP，耗时随批次数与 RTT 增长；默认使用云端 API 时，剪枝耗时对 RTT/排队敏感，本地部署推理可望明显缩短墙钟；指纹归并是粗粒度，同质边共享 H_sem 存在上下文错绑风险；"
        "若极端 ρ 仅用于压力或机制说明，须写明不作为全文主表或主结论所依赖的设定。",
    )
    p(
        doc,
        "第5章宜定性为主；具体压测格点（某战役极高 ρ 下边数、指纹类数、秒级耗时）可弱化进正文，改附录或 Rebuttal，避免审稿人认为 4.5「主打」极噪。",
    )

    add_heading(doc, "8. 第5章局限草案：可扩展性与工程约束（语义指纹与 LLM 调用）", 1)
    p(
        doc,
        "本工作在 LLM-Trace 管线中对 Captain 反向可达的大量候选边进行语义赋权。若采用逐边独立远程评估，HTTP 往返次数随候选边规模近似线性增长，执行期与 API 预算将难以承受。"
        "实现上未依赖客户端侧大规模异步并发 I/O，而是在算法层对候选边构造语义指纹：对边两端节点事件描述做规范化（如对命令串中数字类噪声泛化、抽取客体路径因子等），"
        "并与全局合规上下文 X_comp 的哈希拼接后做摘要，将多条物理边归并为同一语义等价类；同类在粗评估阶段共享联合提示评估，再经 MLE 路径与路径上边权细化。"
        "该设计将评估对象从「边」收缩为「指纹类」，在同步阻塞的分批 HTTP 客户端结构下，仍能在高背景噪声场景中维持可运行管线。",
    )
    p(
        doc,
        "指纹归并引入表达能力上界：模板相近的边可能共享得分、存在错绑；极高候选规模下批次数仍随未缓存指纹类数与批大小 B 增长，尾延迟与 API 配额仍是瓶颈。"
        "当前实验栈以云端 API（如 DeepSeek 兼容接口）为准：T_LLM_prune 受公网 RTT、排队与速率上限影响；在相同批处理与指纹逻辑下，若改为本地部署推理（无远端往返、可批推），语义剪枝墙钟通常可显著缩短，属部署差异而非算法语义改变。"
        "主实验若以中等 ρ 与代表战役为主，极端噪声配置仅用于说明机制与权衡，不作为核心可扩展性数值主张。",
    )
    p(
        doc,
        "脚注级说明：Pack(·) 与 engine_llm_trace_44.semantic_fingerprint_key 一致；粗评估 HTTP 批次数尺度约 ⌈|FP|/B⌉ 另加路径上若干次单边细化；"
        "相对逐边 Θ(|E|) 次独立请求的朴素上界，当 |FP|≪|E| 时更紧。",
    )
    p(
        doc,
        "语义指纹示意（与实现对齐）：FPK = SHA256( Pack(e_u) ‖ Pack(e_v) ‖ Hash(X_comp) )，其中 ‖ 表示字符串拼接。",
    )

    add_heading(doc, "9. 技术校准备忘（附录 / Rebuttal）", 1)
    add_heading(doc, "9.1 忌用表述", 2)
    p(
        doc,
        "勿称客户端多批请求为「异步并发」若实现为循环内同步 HTTP（与 engine_llm_trace_44 一致）。勿称 T_LLM 或整体为 O(1)/常量级压制。",
    )
    add_heading(doc, "9.2 复杂度表述建议", 2)
    p(
        doc,
        "相对逐边独立 HTTP：远程批次数由 Θ(|E|) 量级的朴素边次，收缩为与 |FP|、批大小 B、路径长度相关；粗评估 Θ(⌈|FP|/B⌉)，另加 refine。"
        "ρ 为离散强度参数，正文宜写「ρ 增大」「高 ρ」，避免「ρ 指数级攀升」等易被数学挑剔的措辞。"
        "计时若基于远端 API，T_LLM_prune 含 RTT/排队；改为本地部署同批逻辑时，墙钟通常可明显缩短（部署形态差异）。",
    )
    add_heading(doc, "9.3 附录级一次压测备忘（非正文必须）", 2)
    p(
        doc,
        "仓库单次实测：4.5/rho100k_c05_standalone/，C_05，ρ=1e5，Captain 物理边约 5258，语义指纹类 |FP| 约 3587（独立打分单元较边数约少 31.7%），"
        "engine_llm_trace 墙钟约 2.99e5 ms（不含整图构建）。P/R/F1=1 指最终 MLE 路径边集与 GT 攻击边一致，非对全部 Captain 边逐项分类全对。",
    )

    last_err = None
    saved = None
    if os.getenv("EXP45_BUILD_ASCII_ONLY", "").lower() in ("1", "true", "yes"):
        save_paths = (OUT_ASCII, OUT_ASCII_RUN)
    else:
        save_paths = (OUT, OUT_ALT, OUT_ASCII, OUT_ASCII_RUN)
    for path in save_paths:
        try:
            doc.save(path)
            saved = path
            break
        except OSError as e:
            last_err = e
    if saved is None:
        raise last_err
    print("[OK]", saved, flush=True)


if __name__ == "__main__":
    main()
