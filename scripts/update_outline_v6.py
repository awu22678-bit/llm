# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_写作大纲与修改计划.docx")

def build():
    doc = Document(OUT)
    
    doc.add_heading("十二、V6 扩写方案（目标：约10页的高质量正文）", 1)
    
    p = doc.add_paragraph()
    p.add_run("基于用户的进一步要求，在保持 V4“专业审稿人视角”和“核心逻辑严密”的前提下，对正文进行了结构性扩写，使其达到约 10 页的篇幅。").bold = True
    
    doc.add_paragraph(
        "1. 扩写引言与相关工作：\n"
        "   - 详细阐述了零信任架构（ZTA）和离地攻击（LotL）的背景，以及现有出处图方法在面对高频交互时的结构性缺陷。\n"
        "   - 增加了对 Text-to-SQL/SPL 和大模型安全分析的文献对比，明确了 LLM-Trace 与纯生成式方案的本质区别。"
    )
    
    doc.add_paragraph(
        "2. 细化方法论与算法描述：\n"
        "   - 增加了威胁模型与问题定义的数学形式化描述（如 G=(V,E)，目标函数等）。\n"
        "   - 详细拆解了 Text-to-SPL 的编译流水线（槽位填充、模板实例化、退火重试机制）。\n"
        "   - 补充了 MLE 单路径剪枝的算法细节（批处理分组策略、Dijkstra 权重计算公式 w(e) = -log(max(c(e), ε))）以及时间复杂度分析。"
    )
    
    doc.add_paragraph(
        "3. 召回被误删的重要实验图表并深度解读：\n"
        "   - 恢复了 Text-to-SPL 的 ESR 对比图与马尔可夫收敛曲线（图2、图3），并配以“无 RAG 时复杂 join 问句 ESR 约 94%”的机制解释。\n"
        "   - 恢复了 FP 随 ρ 变化的对数曲线（图5），直观展示 Captain 的线性爆炸与 LLM-Trace 的个位数稳定。\n"
        "   - 恢复了管线分段延迟柱状图（图8）和 Multiseed 热力图（图10），并补充了 DARPA 切片试点的表格（表4），在正文中明确其作为“可移植性探针”的定位。"
    )
    
    doc.add_paragraph(
        "4. 扩展讨论与局限性：\n"
        "   - 深入讨论了单路径输出在面对“并行攻击分叉”时的必然漏报（Recall<1）。\n"
        "   - 增加了关于工业部署形态的设想（如 Splunk 定制 App 或 Kafka 异步消费流）以及生产环境脱敏的伦理考量。"
    )
    
    p = doc.add_paragraph()
    p.add_run("执行结果：已生成 LLM_Trace_EI_Conference_Paper_v6.docx，全文约 7300 字，包含 10 图 4 表，预估排版后约 10.5 页，完美契合 10 页的篇幅要求。").bold = True

    doc.save(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
