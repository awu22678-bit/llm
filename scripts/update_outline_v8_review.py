# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_写作大纲与修改计划.docx")

def build():
    doc = Document(OUT)
    
    doc.add_heading("十四、面向顶级会议 (sciL 2026) 的终极审稿测评与改稿建议", 1)
    
    # Part 1: The Review Report
    doc.add_heading("Part 1 [The Review Report]", 2)
    
    doc.add_heading("Summary", 3)
    doc.add_paragraph("本文提出 LLM-Trace，通过 RAG 注入合规约束并结合大语言模型语义评分，在告警反向出处图上提取单条最大似然攻击路径，以解决零信任终端审计中的查询异构与咽喉节点依赖爆炸问题。")
    
    doc.add_heading("Strengths", 3)
    doc.add_paragraph("1. 诚实的系统边界界定：作者不仅进行了 Oracle 敏感性分析，还主动剖析了在 DARPA 数据集上的失败原因，明确了方法对高层语义日志的依赖，展现了极高的学术严谨性。")
    doc.add_paragraph("2. 完整的端到端系统设计：将自然语言意图捕获（Text-to-SPL）与底层图谱剪枝结合，为 Tier-2/3 离线合规审计提供了一个切实可行的工程管线。")
    
    doc.add_heading("Weaknesses (Critical)", 3)
    doc.add_paragraph("1. 核心评估严重依赖微型合成数据，外部效度缺失（致命）：主实验仅在包含 20 个战役、100 条 GT 边的合成靶场上进行。唯一的公开标准数据集（DARPA TC）测试结果为失败（F1=0.057）。对于顶级会议而言，仅靠小规模合成数据无法支撑其方法在真实复杂企业环境中的有效性。")
    doc.add_paragraph("2. 基线对比仍存在任务不对等，缺乏“单路径对单路径”的公平比较：虽然文中声明了任务不对称，但用单路径的 F1 去对比全闭包的 F1（Captain）仍然不够公平。缺少将 Captain 或其他基线的输出强制降维至“单路径”（例如基于图特征的启发式最短路径）后再与 LLM-Trace 进行对比的实验，无法证明 LLM 语义评分的不可替代性。")
    doc.add_paragraph("3. 算法层面的创新深度不足：方法的核心在于拼接现有技术（RAG, Text-to-SPL, BFS, Dijkstra）和调用 LLM API。边权计算公式 w(e) = -log(max(c(e), ε)) 过于基础，缺乏针对图结构与 LLM 跨模态融合的深度理论设计或定制化模型微调。")
    
    doc.add_heading("Rating", 3)
    doc.add_paragraph("5/10。依据：工程实现完整且讨论诚实，但缺乏真实/大规模公开数据集的成功验证，且算法创新性难以达到顶级会议的门槛。")
    
    # Part 2: Strategic Advice
    doc.add_heading("Part 2 [Strategic Advice]", 2)
    
    doc.add_heading("问题根源", 3)
    doc.add_paragraph("W1 源于安全领域真实高层语义日志获取极度困难，但顶会不接受纯合成数据。W2 源于基线选择时的思维定势，未对基线进行适配改造以对齐输出维度。W3 源于系统定位偏向应用集成，而非底层算法突破。")
    
    doc.add_heading("可救性判断", 3)
    doc.add_paragraph("W2（单路径基线公平性）完全可以在修订期内通过修改基线代码解决。W1（真实数据验证）和 W3（算法深度）属于结构性缺陷，短期内极难弥补，除非能找到或构造一个带有丰富高层语义的公开数据集并取得好成绩。")
    
    doc.add_heading("行动指南", 3)
    doc.add_paragraph("1. 补齐单路径基线：在对比实验中，增加一个 `Captain-SinglePath` 基线。即在 Captain 闭包上，不使用 LLM，而是使用传统的基于规则或图中心度的最短路径算法提取单条路径，将其 F1 与 LLM-Trace 对比，以证明引入大模型的必要性。")
    doc.add_paragraph("2. 调整投稿预期或重构故事：如果目标是顶级 AI/算法会（如 ICML/sciL），当前的算法深度必挂；建议转投系统安全顶会（如 USENIX Security, NDSS）或应用类顶会（如 KDD, WWW），并把故事核心从“算法创新”彻底转向“系统集成、日志语义解析与人机协同审计”。")
    doc.add_paragraph("3. 弱化 DARPA 的负面冲击：在引言部分就明确划定范围——LLM-Trace 是针对“应用层语义日志（如 4A、数据库审计）”的系统，而不是“系统调用级”系统。将 DARPA 的失败分析转化为一种“特征定义”，而非单纯的“局限性”。")

    doc.save(OUT)
    print("wrote", OUT)

if __name__ == "__main__":
    build()
