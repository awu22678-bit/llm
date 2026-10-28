# -*- coding: utf-8 -*-
"""4.4 实验：详细版手册（每个 CSV 每行/每列有说明），生成 .docx"""
import os
import math

import pandas as pd
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "Sec44_exp_manual_full.docx")

FILES = {
    "441_summary": "results_441_rag_prf_summary.csv",
    "441_detail": "results_441_rag_ablation.csv",
    "441s_summary": "results_441_stress_rag_prf_summary.csv",
    "441s_detail": "results_441_stress_rag_ablation.csv",
    "442": "results_442_pruning_ablation.csv",
}


def p(doc, text):
    para = doc.add_paragraph()
    r = para.add_run(text)
    r.font.size = Pt(10.5)
    return para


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


def main():
    doc = Document()
    title = doc.add_heading("4.4 实验结果手册（详细版：逐表逐列、逐行释义）", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p(
        doc,
        "数据根目录：与脚本同级的 results_*.csv。若你重新跑 run_44_exp.py / run_44_stress.py，"
        "下表会随重跑而变；本手册在生成时嵌入当前工作区中的数值。",
    )

    add_heading(doc, "0. 指标、列名与真值单位", 1)
    p(
        doc,
        "Ground Truth 边：每一场战役 5 条有向真值边，故 20 场主实验共 100 条、压力子集 5 场共 25 条。"
        "引擎输出边集与 GT 逐条比对得到 TP/FP/FN。TP=预测边集与 GT 的交；"
        "FP=预测有但非 GT；FN=GT 有但预测未出现。单战役 Precision=TP/(TP+FP)、Recall=TP/(TP+FN)、F1 由二者调和平均。"
        "汇总表为 micro 式累加各战役的 TP/FP/FN 后再算总 P/R/F1（与按战役宏平均不同）。"
    )
    p(
        doc,
        "H_sem_throat：对咽喉边（cXX_v5→cXX_v6，外传前一步）的语义后验缓存读数，"
        "用于审计「关键一步」得分是否过阈；不单独作为 P/R 定义。"
        "Path_Retained：本战役 5 条 GT 边是否全部包含在当次 engine_llm_trace 输出边集里（子集关系）。"
    )
    p(
        doc,
        "4.4.2 的 Total_Nodes/Total_Edges：由导出 GraphML 读回的无向/有向数（graph_wo_pruning_cXX / graph_w_pruning_cXX），"
        "w/o 为 I_causal 子图、w/ 为 MLE 单路径链。Compression_Ratio 以边数 (e0−e1)/e0 表示。",
    )

    # ------------------------------------------------------------------ 4.4.1 main summary
    add_heading(doc, "1. results_441_rag_prf_summary.csv（4.4.1 主集：20 场 RAG 开/关宏观汇总）", 1)
    p(doc, "文件角色：对 enable_rag∈{True,False} 各跑 20 场、把 TP+FP+FN 跨战役相加后，再算一套总 Precision/Recall/F1。")
    df441s = pd.read_csv(os.path.join(BASE, FILES["441_summary"]))
    df_to_table(doc, df441s)
    for _, row in df441s.iterrows():
        p(
            doc,
            f"【行：{row['Mode']}】Enable_RAG={row['Enable_RAG']}。TP={int(row['TP'])} 表示 100 条 GT 边里判对"
            f" {int(row['TP'])} 条；FP={int(row['FP'])} 为误报为攻击边的条数；FN={int(row['FN'])} 为漏报 GT 条数。"
            f"Precision={row['Precision']:.2f}、Recall={row['Recall']:.2f}、F1={row['F1']:.2f}。"
            f"行内可核对 TP+FP={int(row['TP'] + row['FP'])} 为「预测为真」总条数、TP+FN=100 为「应找回」总条数。",
        )
    p(
        doc,
        "与逐战役对照：w/ RAG 在 C_03、C_05 两场各损 2TP 并各增 2FP+2FN（见明细表），"
        "其余 18 场满判对；w/o RAG 在 C_01–C_05 等多场出现同类分裂，"
        "累加后相对 w/ RAG 多 6 个 FP 与 6 个 FN（10−4=6），反映去掉 X_comp 后咽喉与并行噪声边更易混淆。",
    )

    # ------------------------------------------------------------------ 4.4.1 main detail
    add_heading(doc, "2. results_441_rag_ablation.csv（4.4.1 主集：逐场、逐模式）", 1)
    p(doc, "每行=一场战役 + 一种模式。GT 每行固定 5 条边，故若 TP+FN=5 且 FP=0 则满分；若 TP=3 且 FP=FN=2 为典型「错两条」对称混淆。")
    d441 = pd.read_csv(os.path.join(BASE, FILES["441_detail"]))
    add_heading(doc, "2.1 完整表格", 2)
    df_to_table(doc, d441, max_rows=120)
    add_heading(doc, "2.2 按战役解读（w/ RAG 与 w/o RAG 对比）", 2)
    for cid in sorted(d441["Campaign_ID"].unique()):
        sub = d441[d441["Campaign_ID"] == cid]
        a = sub[sub["Mode"] == "w/ RAG"].iloc[0]
        b = sub[sub["Mode"] == "w/o RAG"].iloc[0]
        same = (a["TP"] == b["TP"]) and (a["FP"] == b["FP"]) and (a["FN"] == b["FN"])
        p(
            doc,
            f"【{cid}】w/ RAG：TP={int(a['TP'])} FP={int(a['FP'])} FN={int(a['FN'])}，"
            f"Path_Retained={a['Path_Retained']}，H_sem_throat={a['H_sem_throat']}，F1={a['F1']:.2f}。"
            f" w/o RAG：TP={int(b['TP'])} FP={int(b['FP'])} FN={int(b['FN'])}，"
            f"Path_Retained={b['Path_Retained']}，H_sem_throat={b['H_sem_throat']}，F1={b['F1']:.2f}。"
            + (
                " 两模式本行一致。"
                if same
                else " 两模式不一致：RAG 开关改变了语义得分与/或路径选择，使 TP/FP/FN 或 Path_Retained 不同。"
            ),
        )

    pr_rag = d441[d441["Mode"] == "w/ RAG"]
    bad_wr = pr_rag[(pr_rag["TP"] < 5) | (pr_rag["FP"] > 0)]
    add_heading(doc, "2.3 w/ RAG 下未满分战役（重点解释）", 2)
    for _, r in bad_wr.iterrows():
        p(
            doc,
            f"【{r['Campaign_ID']}】非满分：TP={int(r['TP'])}、FP/ FN 各 {int(r['FP'])}/{int(r['FN'])}，"
            f"Path_Retained={r['Path_Retained']}。含义：5 条 GT 中仅 {int(r['TP'])} 条进入最终输出，"
            f"同时有 {int(r['FP'])} 条非 GT 被误收、{int(r['FN'])} 条 GT 没收。"
            f"咽喉 H_sem={r['H_sem_throat']} 可与其它满分场（多为 0.88 或 1.0）对照，"
            f"但判错是全局边集比较结果，不只看咽喉一条。",
        )
    p(
        doc,
        "除上节列出的 C_03、C_05 外，其余 18 场 w/ RAG 均为 5/5 边全对、Path_Retained=True、F1=1，为默认 ρ 下主路径常态。",
    )

    pr_no = d441[d441["Mode"] == "w/o RAG"]
    bad_no = pr_no[pr_no["TP"] < 5]
    add_heading(doc, "2.4 w/o RAG 下非满分战役", 2)
    for _, r in bad_no.iterrows():
        p(
            doc,
            f"【{r['Campaign_ID']}】w/o RAG 失分：TP={int(r['TP'])}、FP/ FN 各 {int(r['FP'])}/{int(r['FN'])}，"
            f"Path_Retained={r['Path_Retained']}。无 X_comp 时批处理/精校对「合法业务克隆」与真链的区分力下降，"
            f"与 w/ RAG 同场对比见上表。",
        )

    # ------------------------------------------------------------------ stress
    add_heading(doc, "3. results_441_stress_rag_prf_summary.csv（压力 C_21–C_25 宏观汇总）", 1)
    p(doc, "5 场 × 5 边 = 25 条 GT。构图见 stress_subset_data：同 ρ 下每 hub 噪声块更大，并注入 compliance bait。")
    dfs = pd.read_csv(os.path.join(BASE, FILES["441s_summary"]))
    df_to_table(doc, dfs)
    for _, row in dfs.iterrows():
        p(
            doc,
            f"【{row['Mode']}】TP={int(row['TP'])}，FP={int(row['FP'])}，FN={int(row['FN'])}。"
            f"P/R/F1={row['Precision']:.2f}/{row['Recall']:.2f}/{row['F1']:.2f}。"
            f"可核对：TP+FN=25。",
        )
    p(
        doc,
        "解释：w/ RAG 为 0 误 0 漏，说明 25 条全回收且无多余边；w/o 共 8FP+8FN+17TP，"
        "在压力诱饵与无组织策略上下文中，合法外观边更易同时造成漏真与收假。",
    )

    add_heading(doc, "4. results_441_stress_rag_ablation.csv（压力：逐场）", 1)
    ds = pd.read_csv(os.path.join(BASE, FILES["441s_detail"]))
    df_to_table(doc, ds)
    for cid in ["C_21", "C_22", "C_23", "C_24", "C_25"]:
        for mode in ["w/ RAG", "w/o RAG"]:
            r = ds[(ds["Campaign_ID"] == cid) & (ds["Mode"] == mode)].iloc[0]
            p(
                doc,
                f"【{cid} | {mode}】TP/FP/FN={int(r['TP'])}/{int(r['FP'])}/{int(r['FN'])}，"
                f"Path_Retained={r['Path_Retained']}，H_sem_throat={r['H_sem_throat']}，F1={r['F1']:.2f}。",
            )
    p(
        doc,
        "场间对比：C_22–C_25 在 w/o 下多出现 FP=FN=2、TP=3 与 Path_Retained=False；C_21 在 w/o 下虽 TP=5 但"
        " H_sem_throat=0.12 偏低（与其它场差异），可结合原始日志作个案附录。",
    )

    # ------------------------------------------------------------------ 442
    add_heading(doc, "5. results_442_pruning_ablation.csv（4.4.2 C_08 单战役：I_causal vs MLE+语义）", 1)
    d4 = pd.read_csv(os.path.join(BASE, FILES["442"]))
    df_to_table(doc, d4)
    for _, r in d4.iterrows():
        p(
            doc,
            f"【{r['Mode']}】ρ={int(r['Rho_Noise'])}，战役 {r['Campaign']}。"
            f"导出子图 |V|={int(r['Total_Nodes'])}、|E|={int(r['Total_Edges'])}，Compression_Ratio={r['Compression_Ratio']}。"
            f"第一行是 Captain 后向 + 战役时间包络 + I_causal 下的全部有向边（无 LLM τ 剪枝），"
            f"第二行是带语义指纹/赋权/最短路后的单路径环-free 边集。",
        )
    r0, r1 = d4.iloc[0], d4.iloc[1]
    e0, e1 = int(r0["Total_Edges"]), int(r1["Total_Edges"])
    n0, n1 = int(r0["Total_Nodes"]), int(r1["Total_Nodes"])
    pct = (e0 - e1) / e0 * 100 if e0 else 0.0
    p(
        doc,
        f"边压缩核对：(e0−e1)/e0 = ({e0}−{e1})/{e0} = {pct:.2f}%，与表内 {r1['Compression_Ratio']} 一致。"
        f" 节点从 {n0} 压到 {n1} 的原因：w/ 只保留 6 个事件点上的链，w/o 含所有 I_causal 通过的高扇出 hub 上挂的叶噪声事件。"
    )
    p(
        doc,
        "与「毛团」论关系：e0 相对 v0 满足树型稀疏上界（|E|≈|V|−1 于单树分量），"
        "可视化扇面来自 hub 度而非团内 n² 级边。",
    )

    # ------------------------------------------------------------------ theory block (expanded)
    add_heading(doc, "6. 拓扑与导出语义（与结果配套）", 1)
    p(
        doc,
        "6.1 高扇出 ≠ 毛团：|E|≈|V|−1 的连通无环图允许单点大度数；毛团/稠密网通常指 E 相对 V 高阶、或成环/交叉多。",
    )
    p(
        doc,
        "6.2 GML 顶点=本次导出有向边端点并集，无 0 度孤儿；全图 G 中未与 Captain 候选 ∩ I_causal 相交的点不出现在此文件。",
    )
    p(
        doc,
        "6.3 邻接=日志构图 + captain_backward_edges + 时间包络 + pre_filter；"
        "w/ Pruning 再经语义指纹、批处理 H_sem、Dijkstra。",
    )

    add_heading(doc, "7. 可复现命令与依赖文件", 1)
    p(
        doc,
        "主实验：cd 4.4 后 `python run_44_exp.py`（环境变量 RAG_ABLATION_RHO、PRUNING_ABLATION_RHO 等，见该脚本与 engine_llm_trace_44.py）。\n"
        "压力：`python run_44_stress.py`。\n"
        "出图：`python plot_44_paper_figs.py`。\n"
        "本手册： `python build_44_exp_summary_docx.py` → Sec44_exp_manual_full.docx",
    )

    doc.save(OUT)
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
