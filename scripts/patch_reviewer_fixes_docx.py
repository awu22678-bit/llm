# -*- coding: utf-8 -*-
from docx import Document

OUT = r"f:\llm_trace_exp\LLM_Trace_Revised_Draft_reviewed.docx"
SRC = r"f:\llm_trace_exp\LLM_Trace_Revised_Draft.docx"

OLD_41 = (
    "为客观验证 LLM-Trace 的降维贡献，本研究专门构建了一个高逼真的零信任异构对抗沙箱与定制化数据集。"
    "该数据集深度集成了核心数据库与堡垒机集群，并在海量真实的合法并发流量中隐蔽注入了基于 LotL 的越权链路。"
)

NEW_41 = (
    "为客观验证 LLM-Trace 的降维贡献，本研究构建了一个可复现的合成零信任异构对抗基准（SEED=42）："
    "20 场独立战役、100 条 GT 攻击边；背景噪声密度由参数 ρ 控制（ρ 为 60 个咽喉节点上的并发会话目标数，"
    "非企业级全量日志条数）。主实验 ρ=3000 时全图约 3268 条原始日志、3270 条边；ρ=10000 时约 10644 条；"
    "ρ=10⁵ 压力试验约 10.5 万条（单战役工程上界，n=1，未纳入正文主结论）。"
    "该规模用于可控地触发咽喉节点依赖爆炸，不能等同于企业 SOC 日活 10⁵–10⁷ 级遥测体量。"
)

OLD_BL = "**对比基线 (Baselines)：**"
NEW_BL = (
    "**对比基线 (Baselines)：** 表 4-4-1 中 SIEM、WATSON、Captain 均为仓内简化重实现，"
    "在同一合成图上复现各论文的核心建图范式，非官方代码复现，不得与原文献报告指标直接数值对比。"
)

SEC54 = (
    "5.4 数据规模、基线效度与外部效度\n"
    "本评估在作者可控的合成图上进行：20 战役 / 100 GT 边，主结论 ρ≤10⁴。"
    "SIEM/WATSON/Captain 为范式级简化实现，与 NDSS'21/25 原文任务、数据集、指标均不对齐；"
    "LLM-Trace 相对弱基线的 F1 增益应拆读为 Captain 闭包上的语义剪枝消融与同一合成图上的端到端对比，"
    "不能表述为超越 WATSON 93% 或 CAPTAIN 全检出。"
)


def main():
    doc = Document(SRC)
    for para in doc.paragraphs:
        t = para.text
        if OLD_41 in t:
            para.text = t.replace(OLD_41, NEW_41)
        if t.strip().startswith("**对比基线 (Baselines)：**") and "仓内简化" not in t:
            para.text = NEW_BL + "\n* **SIEM（最小规则下界）**：2 条静态正则 + 300 s 共现链；LotL 攻击刻意避开规则 → Recall=0 为场景设计，非商业 SIEM 能力。\n* **WATSON（简化）**：600 s 窗 + 实体交集；省略 NDSS'21 行为聚类。原文 F1≈92.8% 为会话级行为抽象，非本仓库攻击边重构。\n* **Captain（简化）**：告警根反向 BFS；省略 NDSS'25 tag propagation。原文 DARPA 上全检出 + 误报 0.021% 为实时检测，非边集重构。\n* **LLM-Trace**：F1=0.96 @ ρ=3000；Time_ms≈928 s，相对 Captain 简化基线约 4×10⁵ 倍慢。"

    texts = [p.text for p in doc.paragraphs]
    if not any("5.4 数据规模" in x for x in texts):
        idx = next(i for i, x in enumerate(texts) if x.startswith("6. 结论"))
        p = doc.paragraphs[idx]._element
        for block in SEC54.split("\n\n"):
            np = doc.add_paragraph(block)
            p.addprevious(np._element)

    doc.save(OUT)
    print("patched", OUT)


if __name__ == "__main__":
    main()
