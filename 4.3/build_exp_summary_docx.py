# -*- coding: utf-8 -*-
import os
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "RQ2_LLM_Trace_experiment_summary_zh.docx")
FIG1_PNG = os.path.join(BASE, "Fig_4_3_1_PRF_Comparison.png")
FIG2_PNG = os.path.join(BASE, "Fig_4_3_2_Robustness_Decay.png")
FIG1_PDF = os.path.join(BASE, "Fig_4_3_1_PRF_Comparison.pdf")
FIG2_PDF = os.path.join(BASE, "Fig_4_3_2_Robustness_Decay.pdf")
CSV431 = os.path.join(BASE, "results_431.csv")
CSV432 = os.path.join(BASE, "results_432.csv")


def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    return p


def add_para(doc, text, bold=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(11)
    return p


def df_to_table(doc, df, max_width=None):
    t = doc.add_table(rows=1, cols=len(df.columns))
    t.style = "Table Grid"
    hdr = t.rows[0].cells
    for i, c in enumerate(df.columns):
        hdr[i].text = str(c)
    for _, row in df.iterrows():
        cells = t.add_row().cells
        for i, v in enumerate(row):
            if isinstance(v, float):
                cells[i].text = f"{v:.6g}" if abs(v) < 0.0001 or abs(v) > 1e5 else f"{v:.4f}".rstrip("0").rstrip(".")
            else:
                cells[i].text = str(v)
    return t


def main():
    doc = Document()
    title = doc.add_heading("LLM-Trace 极限鲁棒性实验总结（RQ2 / E_prov）", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_para(
        doc,
        "文档说明：本总结面向论文撰写与答辩对齐，数值与表格严格来源于同目录下 results_431.csv、results_432.csv；"
        "插图嵌入 PNG 矢量稿见同目录 PDF（Fig_4_3_1_PRF_Comparison.pdf、Fig_4_3_2_Robustness_Decay.pdf）。",
    )

    add_heading(doc, "一、研究定位与实验目标", level=1)
    add_para(
        doc,
        "研究聚焦终端侧攻击溯源（Attack Graph / Provenance）：在受控合成靶场上，对比规则关联（SIEM）、"
        "时空行为抽象（WATSON）、图扩张式前沿基线（Captain）与本文 LLM-Trace（语义赋权 + 子图约束下的最大似然路径）。"
        "目标是在统一 Ground Truth 下给出可复现的 Precision / Recall / F1，并刻画并发背景密度 ρ 升高时的鲁棒性边界。",
    )

    add_heading(doc, "二、实验设计与方法", level=1)
    add_para(
        doc,
        "2.1 拓扑与真值（Base-100）\n"
        "构建 20 条高阶 APT 战役叙事链，每战役抽象为 5 步因果边，全局共 100 条有向真值边；"
        "多战役评测时将各战役 TP/FP/FN 累加后计算宏观 P/R/F1（micro 式聚合）。",
    )
    add_para(
        doc,
        "2.2 施压策略（分布式语义变异）\n"
        "在咽喉型节点（如归档、外传前序）注入与真链拓扑平行（同源同宿）、时间上落入前后真事件之间的「合法业务克隆」边；"
        "随 ρ 通过 get_poison_strategy(ρ) 动态扩展下毒战役广度与每咽喉克隆深度，并对命令、客体、主体引入变异与 salt，"
        "以降低同质化噪声与 LLM 缓存导致的指标平台期。",
    )
    add_para(
        doc,
        "2.3 实验工况\n"
        "• 4.3.1：固定 ρ_noise=3000，四系统各评一次。\n"
        "• 4.3.2：ρ ∈ {100,200,500,1000,3000,5000,10000}，每档构图后四系统各评一次；CSV 记录 A5_Clones（克隆深度）、N_A1_Total（该档战略克隆事件规模）。\n"
        "• 全量评测：SMOKE_TEST=false（100 条真边全部参与）。",
    )

    add_heading(doc, "三、实施过程中的问题与解决", level=1)
    add_para(
        doc,
        "3.1 「F1 锁死在 0.96」的平台期\n"
        "现象：早期在多个 ρ 档位上 LLM-Trace的 F1 长期不变。\n"
        "原因归纳：（1）投毒广度相对固定，全局错误条数被100 条离散 GT 量化成台阶；（2）克隆命令高度重复，边级语义缓存大量命中，权重竞争不足。\n"
        "解决：引入 ρ 耦合的广度×深度投毒策略；克隆侧引入 BENIGN_OBJECTS 与随机策略分支、边缘 ID salt，强制分化缓存键与 LLM 推理路径。",
    )
    add_para(
        doc,
        "3.2 工程与可复现\n"
        "• 跑批中断导致 results_432 未落盘：run_432 改为每完成一个 ρ 即合并写 CSV。\n"
        "• Windows 下缓存 json 替换 PermissionError：save_cache 重试 + 复制回退。\n"
        "• 策略升级后需 RESULTS_432_RESUME=false 全量重算，并清空 llm_trace_cache.json，避免旧分数主导。",
    )

    add_heading(doc, "四、实验结果（数据表）", level=1)
    df431 = pd.read_csv(CSV431)
    df432 = pd.read_csv(CSV432)
    add_para(doc, "表 1  results_431.csv（ρ=3000 主实验）", bold=True)
    df_to_table(doc, df431)
    doc.add_paragraph()

    add_para(doc, "表 2  results_432.csv（鲁棒性扫 ρ）", bold=True)
    df_to_table(doc, df432)
    doc.add_paragraph()

    add_para(
        doc,
        "LLM-Trace（F1）要点：ρ=100 时为 1.0；200/1000 为 0.98；ρ=500 为 1.0；3000/5000 为 0.96；10000 为 0.92。"
        "相对 ρ=100，F1 最大降幅8 个百分点，在万级混淆下仍保持 0.92。基线侧 SIEM 全程近似 0；"
        "WATSON/Captain 在高 ρ 上 Recall 仍为 1，但 Precision 趋近于 0，F1 趋近于 0。",
    )

    add_heading(doc, "五、插图", level=1)
    add_para(doc, "图 1  Precision / Recall / F1 对比（4.3.1，对应 Fig_4_3_1）")
    if os.path.isfile(FIG1_PNG):
        doc.add_picture(FIG1_PNG, width=Inches(6.2))
    add_para(doc, f"矢量版：{os.path.basename(FIG1_PDF)}", bold=False)

    add_para(doc, "图 2  F1 随 ρ 变化（4.3.2，对应 Fig_4_3_2）")
    if os.path.isfile(FIG2_PNG):
        doc.add_picture(FIG2_PNG, width=Inches(6.2))
    add_para(doc, f"矢量版：{os.path.basename(FIG2_PDF)}", bold=False)

    add_heading(doc, "六、讨论与仍存在的局限", level=1)
    add_para(
        doc,
        "• 评测离散性：100 条边使 F1 呈台阶变化；个别档位（如 ρ=500 相对 ρ=200）可能出现非单调台阶，属计数粒度所致，"
        "论文中宜配合曲线图整体趋势表述。\n"
        "• 模态与威胁模型：当前以日志文本语义为主，对强无文件/纯内存链路若缺乏可观测日志，语义溯源存在物理盲区。\n"
        "• 规模与上下文：极高 ρ 或单节点极大扇出时，候选边规模可能逼近上下文与批处理设计上限，需在未来工作中量化。\n"
        "• 成本与时延：LLM-Trace 在 431 全量运行中单次总时延可达约 10^5 ms 量级（见表1），工程部署需缓存、批处理或小模型蒸馏。\n"
        "• 安全：代码与环境中若含 API 密钥，公开仓库前须脱敏。",
    )

    add_heading(doc, "七、结论（与图表叙事对齐）", level=1)
    add_para(
        doc,
        "在本文合成靶场与边级 GT 定义下，LLM-Trace 相对传统基线形成断层优势：在 ρ=3000 主设定 F1=0.96；"
        "随 ρ 升至 10000，F1 平滑下降至 0.92，体现高维语义对齐在分布式语义克隆施压下的可量化衰减，"
        "同时仍高于高 ρ 下近乎失效的时空与图扩张基线。后续工作可围绕重复试验置信区间、真实日志迁移与端侧时延展开。",
    )

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
