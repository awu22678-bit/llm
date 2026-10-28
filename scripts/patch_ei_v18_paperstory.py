# -*- coding: utf-8 -*-
"""v18 paperstory 三刀+讨论结论：清晰且专业。"""
from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "LLM_Trace_EI_Conference_Paper_v18.docx"
DST = ROOT / "LLM_Trace_EI_Conference_Paper_v18.docx"
BAK = ROOT / "LLM_Trace_EI_Conference_Paper_v18_pre_story.docx"


def set_text(paragraph: Paragraph, text: str, size: float = 10.5, bold: bool | None = None):
    old_bold = False
    old_size = Pt(size)
    if paragraph.runs:
        old_bold = bool(paragraph.runs[0].bold)
        if paragraph.runs[0].font.size:
            old_size = paragraph.runs[0].font.size
    for r in list(paragraph.runs):
        r._element.getparent().remove(r._element)
    run = paragraph.add_run(text)
    run.font.size = old_size if bold is None else Pt(size)
    if bold is None:
        run.bold = old_bold
    else:
        run.bold = bold
        run.font.size = Pt(size)


def insert_after(paragraph: Paragraph, text: str, size: float = 10.5) -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    run = new_para.add_run(text)
    run.font.size = Pt(size)
    return new_para


def main():
    shutil.copy2(SRC, BAK)
    doc = Document(str(SRC))

    # ---- Round-1 → edits: abstract (五问+贡献收口) ----
    abs_text = (
        "零信任落地后，Tier-2/3 审计师面对堡垒机、4A 与库审等应用层日志，往往得到一张过大的出处子图："
        "误报边多、难以审阅，手工跨源关联动辄数十分钟。"
        "问题不在于再扩大检测召回，而在于从咽喉噪声中抽出一条可解释的攻击边路径（账号/会话粒度，而非自然人身份）。"
        "本文提出 LLM-Trace：以 RAG 注入合规约束，将自然语言编译为可执行 SPL，在 Captain 式反向闭包上对候选边语义打分，"
        "并用最大似然（MLE）提取单条攻击路径。"
        "在合成应用层基准上，理想链首与自动推断链首的攻击边 F1 均为 0.96，且增益主要出现在纯拓扑启发式失效的子集；"
        "系统调用级 DARPA 切片上 F1≈0.057，说明方法依赖业务语义、不能跨抽象层零样本套用；"
        "同层真采靶场试点（n=3）表明管线可迁移，主结论仍以合成基准为准；本地 7B 模型 F1=0.90，给出数据不出域时的精度下界。"
        "贡献在于：把「可审阅单路径」做成可复现的边级评测，并给出链首部署设定与适用边界。"
    )
    set_text(doc.paragraphs[4], abs_text)

    # ---- 引言漏斗：补回瓶颈段 + 人话贡献 ----
    # para8 = background; ensure bottleneck before gap
    set_text(
        doc.paragraphs[8],
        "零信任架构（ZTA）要求对终端与身份持续验证[1]。分析师需在堡垒机、4A、库审等异构源间编写 SPL/SQL/DSL，手工成本高。"
        "Living-off-the-Land（LotL）攻击[9]削弱规则型 SIEM 的召回与可解释性[8]；日志规模扩大后，单次跨源关联在 SOC 工单中常需 30–45 分钟。",
    )
    # para9 currently starts with 可编译检索 — rewrite as bottleneck+gap
    set_text(
        doc.paragraphs[9],
        "现有出处图路线仍难同时满足三点：WATSON 类宽窗抽象[2]在咽喉节点引入大量良性边；"
        "Captain 类反向闭包[3]在高背景密度下假阳性可达数千，召回高但不可审；"
        "纯 LLM 生成查询缺少可执行校验[4][5]。"
        "可编译检索、假阳性压缩与攻击边路径归因尚未贯通。"
        "本文评价粒度为账号/会话/命令事件上的攻击边，不包含工号/姓名等自然人映射（属企业 4A/IdP 下游）。",
    )
    set_text(
        doc.paragraphs[10],
        "因此，本文提出 LLM-Trace：以 RAG 注入合规约束[7]，经 Text-to-SPL 编译查询，"
        "在反向子图上批处理语义打分并提取 MLE 单路径（链首→告警；不覆盖并行分叉）。"
        "大模型只处理闭包后约百边级候选，以控制开销。",
    )
    set_text(
        doc.paragraphs[11],
        "（1）机制贡献：在公平单路径设定下，用语义评分压缩咽喉处误连边；"
        "相对仓内简化单路径基线，攻击边 F1 从 0.92 提升到 0.96，且提升集中在启发式已失败的战役子集。",
    )
    set_text(
        doc.paragraphs[12],
        "（2）部署贡献：给出告警驱动的链首设定谱系（末跳锚定 / 自动推断 / 最长路对照），"
        "说明「没有标注链首时」精度如何变化，避免把评测上界误当成生产默认。",
    )
    set_text(
        doc.paragraphs[13],
        "（3）边界贡献：用系统调用级数据标出不适用域，用同层真采小规模试点支持可迁移性；"
        "并提供表—数据—脚本对照以便复现。本地小模型结果仅作部署下界，不替代主结论。",
    )

    # ---- §5 导语 ----
    for p in doc.paragraphs:
        if p.text.startswith("本节按四条问题"):
            set_text(
                p,
                "本节按四个问题陈列证据："
                "（A）全闭包是否可审阅（§5.2）；"
                "（B）公平单路径是否带来条件增益（§5.3–5.5）；"
                "（C）没有标注链首时如何部署（§5.7–5.8）；"
                "（D）离开合成图会怎样——系统调用对照（§5.9）、同层真采试点（§5.10）、本地模型（§5.11）。"
                "主结论数字以合成基准的公平单路径结果为准。",
            )
            break

    # ---- 5.2 标题 ----
    for p in doc.paragraphs:
        if p.text.strip().startswith("5.2  端到端对比"):
            set_text(p, "5.2  端到端对比：假阳性压缩与路径可审阅性", size=12, bold=True)
            try:
                p.style = doc.styles["Heading 2"]
            except Exception:
                pass
            break

    # ---- Takeaways：一句事实，少评价 ----
    take_map = {
        "Takeaway：RAG 模块将 L3": "事实：加入合规知识后，最难的跨源查询编译成功率由 52% 升至 100%（自建问句集）。",
        "Takeaway：传统全闭包": "事实：全闭包假阳性达 3168；单路径输出将假阳性压到个位数（非公平 F1 对照，见表注）。",
        "Takeaway：LLM 的性能增益": "事实：相对简化单路径基线的 +4 个百分点，几乎全部来自启发式未满分的战役子集。",
        "Takeaway：I_causal": "事实：仅时空硬过滤不减少咽喉假阳性；边数下降与 F1 上升出现在语义单路径阶段。",
        "Takeaway：RAG 在主集": "事实：主集上合规知识增益很小；在字面相似的克隆压力子集上，F1 由 0.6 恢复到 1.0。",
        "Takeaway：尽管 LLM-Trace 的单战役": "事实：单战役冷启动约数十秒，高于无 LLM 基线，但仍低于常见人工跨源排查的 30–45 分钟量级。",
        "Takeaway：合成基准上，T1b": "事实：自动推断链首时 F1 仍为 0.96；末跳锚定链首时 F1 降至 0.33（与基线相同量级）。",
        "Takeaway：本节通过词汇": "事实：动作改名后，有别名映射时 F1=0.94；节点 ID 盲化后链首恢复率仍为 20/20。",
        "Takeaway：DARPA syscall": "事实：系统调用切片上 F1≈0.057；说明方法不适用于无业务语义的底层图。",
        "Takeaway：在同层真采": "事实：同层真采试点（n=3）上，边级 F1 相对简化基线仍高一个数量级；评测含声明性旁路边剪枝，见该表注。",
        "Takeaway：本地 7B": "事实：同管线换本地 7B 后 F1=0.90（较 API 主结果降 6 个百分点），冷跑总时长更短。",
    }
    for p in doc.paragraphs:
        t = p.text.strip()
        for pref, new in take_map.items():
            if t.startswith(pref):
                set_text(p, new)
                break

    # ---- 讨论：加机制句 + 任务不对齐 ----
    for p in doc.paragraphs:
        if p.text.startswith("方法论边界与性能权衡："):
            set_text(
                p,
                "结果含义：LLM-Trace 的价值不在「处处更高」，而在拓扑特征分不清的边上提供语义判别；"
                "当简化单路径基线已满分时，大模型几乎不再加分。"
                "与已有工作的关系：本文沿用反向闭包作候选生成，但不训练 GNN；"
                "仓内 WATSON/Captain 为范式级简化实现，任务对齐到单路径边 F1，"
                "数值不能解读为超越 NDSS 原文系统。[2][3][18][19]"
                "代价是推理延迟（API 冷跑约 736 s/20 战役，本地 7B 约 302 s），仍低于人工排查的 30–45 分钟量级。"
                "单路径设定在存在并行分叉时必然牺牲部分召回，这是可审阅性与覆盖率之间的设计折中。",
            )
        elif p.text.startswith("实验效度与合成基准依赖："):
            set_text(
                p,
                "局限：主结果来自合成应用层基准；深度特征可能与合成拓扑耦合。"
                "系统调用对照给出不适用域；同层真采试点支持可迁移，但规模为 n=3，"
                "且端到端评测含声明性旁路边剪枝，不能当作企业 SOC 无约束验证。"
                "独特贡献：在同一候选闭包上把「可审阅单路径」落到可复现边级指标，并配套链首设定与适用边界。",
            )
        elif p.text.startswith("实战部署前提与伦理约束："):
            set_text(
                p,
                "部署前提：精度强烈依赖链首是否合理；末跳锚定会把召回锁死在短路径上。"
                "输出停留在账号/会话级攻击边链；共享账号拆分与自然人映射需企业身份体系承接，本文不做、也不暗示已钉到具体员工。"
                "落地应脱敏个人数据，并在只读环境校验模型生成的查询，降低幻觉操作风险。",
            )

    # ---- 结论：最后一击，非摘要复制 ----
    for p in doc.paragraphs:
        if p.text.startswith("面向零信任架构下"):
            set_text(
                p,
                "核心发现：在应用层合规日志上，语义单路径可以把「不可审的大闭包」收成「可审的攻击边链」，"
                "并且好处主要出现在纯拓扑方法已经出错的地方。"
                "它改变的是审计产出形态——从子图浏览转为账号/会话上的路径归因；它不声称完成自然人追责。"
                "下一步是在更大规模企业脱敏日志上检验链首推断与旁路边处理，并研究多路径攻击的召回策略；"
                "身份到人的映射应交给 4A/IdP 等下游系统。",
            )
            break

    # ---- 附录口径一句白话 ----
    for p in doc.paragraphs:
        if p.text.startswith("主结论以表3"):
            set_text(
                p,
                "主结论以合成基准的公平单路径结果为准（理想链首与自动推断链首）；"
                "同层真采试点表为辅助证据；其它表对应不同设定，勿与主数字混读。",
            )
            break

    doc.save(str(DST))
    print("BAK", BAK)
    print("WROTE", DST)


if __name__ == "__main__":
    main()
