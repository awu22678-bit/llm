# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_写作大纲与修改计划.docx")

def build():
    doc = Document(OUT)
    
    doc.add_heading("十一、专业审稿人视角的 V4 重构与图表精简方案", 1)
    
    p = doc.add_paragraph()
    p.add_run("基于前述审稿诊断（图表堆砌、缺乏深度分析、CSV直贴），V4 版本的核心修改策略如下：").bold = True
    
    doc.add_paragraph(
        "1. 图表大瘦身（从 10图7表 精简至 5图3表）：\n"
        "   - 保留核心逻辑图：架构图（图1），用于说明 Text-to-SPL 与剪枝管线。\n"
        "   - 保留核心证据图：端到端PRF（图2）、三级消融（图3）、C_08拓扑剪枝可视化（图4）、精度延迟权衡（图5）。\n"
        "   - 坚决删除冗余图表：删除 Token/墙钟双轴图、multiseed 热力图、FP随ρ变化图（这些图的信息密度低，直接在正文中用一句话概括即可，如“ρ=10000时FP仍保持个位数”）。\n"
        "   - 升级表格格式：严禁直接粘贴 CSV。将 results_431 等数据重构为标准学术表格，剔除无用列，仅保留 System, P, R, F1, FP, FN 关键指标。"
    )
    
    doc.add_paragraph(
        "2. 论证逻辑重构（从“报数字”到“讲故事”）：\n"
        "   - 补足机制解释：为什么 WATSON-simplified 的 FP 会触顶 50k？因为 600s 宽窗在咽喉节点会无差别吸纳良性边。为什么 Captain-simplified 能 Recall=1.0 但 FP 爆炸？因为反向 BFS 无法区分并发的良性管理行为。\n"
        "   - 强化 Takeaway：每节末尾增加一段明确的 Takeaway，将实验现象绑定到论文的核心 Contribution 上，而非让读者自己猜。"
    )
    
    doc.add_paragraph(
        "3. 诚实的局限性讨论（降低被拒稿的攻击面）：\n"
        "   - 明确承认“单路径输出”（LLM-Trace）与“全闭包输出”（Captain）的任务不对称性。高 F1 的本质是“分析师可见边的极度压缩”。\n"
        "   - 明确承认 DARPA 外部切片 F1 仅为 0.057，坦诚跨 schema 字段对齐仍是痛点，将主结论严格限定在合成 ZTA 靶场，避免过度宣称（Overclaim）。"
    )
    
    p = doc.add_paragraph()
    p.add_run("执行结果：已生成 LLM_Trace_EI_Conference_Paper_v4.docx，并彻底删除了 v2、v3、15p 等冗余过程稿。").bold = True

    doc.save(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
