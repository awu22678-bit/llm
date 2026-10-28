# -*- coding: utf-8 -*-
"""v17 → v18: 叙事四戏 + Mini-Range + 定责粒度边界。"""
from __future__ import annotations

import csv
import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "LLM_Trace_EI_Conference_Paper_v17.docx"
DST = ROOT / "LLM_Trace_EI_Conference_Paper_v18.docx"
PILOT_CSV = ROOT / "4.6 reality data" / "pilot" / "results" / "results_pilot.csv"


def insert_after(paragraph: Paragraph, text: str = "", style=None, bold: bool = False) -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if text:
        run = new_para.add_run(text)
        run.font.size = Pt(10.5)
        run.bold = bold
    if style is not None:
        new_para.style = style
    return new_para


def set_runs(paragraph: Paragraph, text: str, size: float = 10.5, bold: bool = False):
    for r in list(paragraph.runs):
        r._element.getparent().remove(r._element)
    run = paragraph.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold


def find_para(doc: Document, prefix: str) -> Paragraph | None:
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


def find_exact(doc: Document, text: str) -> Paragraph | None:
    for p in doc.paragraphs:
        if p.text.strip() == text:
            return p
    return None


def replace_contains(doc: Document, needle: str, new_text: str) -> bool:
    for p in doc.paragraphs:
        if needle in p.text:
            set_runs(p, new_text)
            return True
    return False


def add_pilot_table(doc: Document, after: Paragraph) -> Paragraph:
    rows = list(csv.DictReader(PILOT_CSV.open(encoding="utf-8-sig")))
    cols = [
        "Pilot", "|V|", "|E|", "hub_max_deg",
        "F1_Watson", "F1_Captain", "F1_LLM", "F1_LLM_waypoint", "Note",
    ]
    caption = insert_after(
        after,
        "表17  Mini-Range Engineering Pilot（n=3；主列 F1_LLM=e2e；见 results_pilot.csv）",
        bold=True,
    )
    table = doc.add_table(rows=1 + len(rows), cols=len(cols))
    table.style = "Table Grid"
    for j, h in enumerate(cols):
        table.rows[0].cells[j].text = h
    for i, row in enumerate(rows, 1):
        for j, h in enumerate(cols):
            table.rows[i].cells[j].text = str(row.get(h, ""))
    # move table XML right after caption
    caption._p.addnext(table._tbl)
    # add note after table
    note = insert_after(
        caption,
        "注：e2e 评测对非 checklist proxy 边做 hub 短路剪枝（Note=hub_pruned_e2e），"
        "非无约束 SOC 声明；主结论仍锚定合成表3/表10。CSV："
        "4.6 reality data/pilot/results/results_pilot.csv。",
    )
    # table was inserted after caption; note is also after caption — reorder: caption, table, note
    # currently: caption -> note -> table (because note used insert_after caption, then table addnext caption)
    # Fix: move note after table
    table._tbl.addnext(note._p)
    return note


def main():
    if not SRC.is_file():
        raise SystemExit(f"missing {SRC}")
    shutil.copy2(SRC, DST)
    doc = Document(str(DST))

    # --- 副标题 ---
    for p in doc.paragraphs[:5]:
        if "链首谱系" in p.text:
            set_runs(p, "——链首部署、同层真采试点与账号/会话级路径归因", size=12, bold=False)
            break

    # --- 摘要 ---
    abs_h = find_exact(doc, "摘要")
    if abs_h is not None:
        # next non-empty is abstract body
        body = None
        hit = False
        for p in doc.paragraphs:
            if p is abs_h:
                hit = True
                continue
            if hit and p.text.strip():
                body = p
                break
        if body is not None:
            set_runs(
                body,
                "零信任架构要求对终端与特权访问实施持续验证与事后审计[1]。Tier-2/3 合规审计主要依赖堡垒机、4A 与数据库等应用层日志。"
                "现有出处图方案在此场景下面临显著瓶颈：WATSON 类宽窗行为抽象在咽喉节点易引发误报膨胀[2]，而 Captain 类反向闭包虽具高召回，"
                "其候选集在实战中缺乏可审阅性[3]；纯 LLM 生成查询又缺少可执行校验[4]。尽管 Text-to-SQL 为自然语言编译提供基础[5][6]，"
                "尚未有效覆盖异构合规日志。为此，本文提出 LLM-Trace：以 RAG 注入合规约束[7]，将分析师意图编译为可执行 SPL，"
                "在反向闭包子图上批处理语义打分并提取最大似然（MLE）攻击路径。"
                "本文所称「定责」均指账号/会话实体上的攻击边路径归因，不包含 4A/IdP 自然人映射。"
                "在合成应用层基准上，理想链首与 T1b 自动推断链首设定下攻击边 F1 均为 0.96，增益集中于启发式失效的高混淆子集；"
                "DARPA 系统调用切片（F1≈0.057）给出语义层次负面边界；另在自建 Mini-Range Engineering Pilot（n=3，共享咽喉与会话级硬因果）"
                "上验证同层真采管线可迁移，主结论仍锚定合成基准。本地 7B 部署实验（F1=0.90）量化数据不出域下的精度折损。"
                "LLM-Trace 为缓解底层日志关联与高阶合规语义间的鸿沟提供可复现工程参考。",
                size=10.5,
            )

    # --- 引言：补定责粒度 + 改贡献 ---
    replace_contains(
        doc,
        "可编译检索、闭包 FP 压缩与攻击边定责尚未在同一框架内贯通。",
        "可编译检索、闭包 FP 压缩与攻击边路径归因尚未在同一框架内贯通。"
        "本文评价粒度为账号/会话/命令事件上的攻击边，而非 HR 工号或自然人身份；后者依赖企业 4A/IdP，超出本文范围。",
    )
    replace_contains(
        doc,
        "（1）单路径定责：GT 链首 F1=0.96（表3），+4pp 增益集中于 S_gain（表4）；T1b 部署轨 0.88→0.96（表10）。",
        "（1）机制：单路径边级归因——GT 链首 F1=0.96（表3），+4pp 增益集中于 S_gain（表4）；T1b 部署轨 0.88→0.96（表10）。",
    )
    replace_contains(
        doc,
        "（2）链首部署与适用边界：表9 给出 T1a–T2 对照；附录 A2 为分战役链首明细；DARPA 对照见表13。",
        "（2）部署与边界：表9 给出链首谱系 T1a–T2；DARPA 负面对照见表13；Mini-Range 同层真采 Pilot 见表17。",
    )
    replace_contains(
        doc,
        "（3）可复现与部署：表→CSV→脚本映射见附录 A；本地 Qwen2.5-7B F1=0.90（§5.10）与冷跑时延（表15）；Text-to-SPL ESR=100%（§5.1）为辅助验证。",
        "（3）外效度三角与可复现：合成主表 / DARPA 负边界 / Mini-Range 正迁移；表→CSV→脚本见附录 A；"
        "本地 Qwen2.5-7B F1=0.90（§5.11）与冷跑时延（表15）；Text-to-SPL ESR=100%（§5.1）为辅助验证。",
    )

    # --- 威胁模型目标句 ---
    replace_contains(
        doc,
        "目标：日志编译后得到实体集 V 与事件序列，构成出处图 G=(V,E)，|V|≈10^3/战役。告警节点 a∈V 由规则或 UEBA 触发。给定 a，在 G 上恢复攻击边子集 E_attack ⊆ E，使 v_start→a 路径可解释且 FP 最小。",
        "目标：日志编译后得到实体集 V 与事件序列，构成出处图 G=(V,E)，|V|≈10^3/战役。"
        "实体为账号、主机、会话与命令事件；不建模工号/姓名等自然人身份。"
        "告警节点 a∈V 由规则或 UEBA 触发。给定 a，在 G 上恢复攻击边子集 E_attack ⊆ E，使 v_start→a 路径可解释且 FP 最小。",
    )

    # --- §5 四戏导语 ---
    h5 = find_para(doc, "5  实验结果与分析")
    if h5 is not None:
        insert_after(
            h5,
            "本节按四条问题组织证据，避免表号堆砌："
            "（A）全闭包是否可审阅——§5.2；"
            "（B）公平单路径是否有条件增益——§5.3–5.5；"
            "（C）无 GT 链首时如何部署——§5.7–5.8；"
            "（D）离开合成图会怎样——§5.9 DARPA 负边界、§5.10 Mini-Range 同层真采、§5.11 本地部署。"
            "主结论数字仍以表3与表10为准。",
        )

    # --- 重命名原 5.10 → 5.11 ---
    p510 = find_para(doc, "5.10  本地部署与后端敏感性")
    if p510 is not None:
        set_runs(p510, "5.11  本地部署与后端敏感性", size=12, bold=True)
        try:
            p510.style = doc.styles["Heading 2"]
        except Exception:
            pass
    replace_contains(
        doc,
        "本地部署补充实验（§5.10）：相同管线与 20 战役设置下，以 Qwen2.5-7B-Instruct（vLLM，RTX 4090 24GB）作开放权重替代后端；结果仅用于部署边界分析，不替代表3。",
        "本地部署补充实验（§5.11）：相同管线与 20 战役设置下，以 Qwen2.5-7B-Instruct（vLLM，RTX 4090 24GB）作开放权重替代后端；结果仅用于部署边界分析，不替代表3。",
    )

    # --- 在 5.9 Takeaway 后插入 5.10 Mini-Range ---
    anchor = None
    for p in doc.paragraphs:
        if p.text.strip().startswith("Takeaway：DARPA syscall"):
            anchor = p
            break
    if anchor is None:
        # fallback: before 5.11
        anchor = find_para(doc, "5.11  本地部署")
        if anchor is not None:
            # insert before by inserting after previous - use 5.9 heading's last takeaway
            pass

    if anchor is not None and anchor.text.strip().startswith("Takeaway：DARPA"):
        h = insert_after(anchor, "5.10  外部效度：同层真采靶场试点（n=3）", style="Heading 2")
        set_runs(h, "5.10  外部效度：同层真采靶场试点（n=3）", size=12, bold=True)
        try:
            h.style = doc.styles["Heading 2"]
        except Exception:
            pass
        p1 = insert_after(
            h,
            "外效度三角中，§5.9 给出语义层次负面对照；本节给出同抽象层的真采正迁移。"
            "Mini-Range 在 docker-compose 靶场（bastion→appgw→db/web）上采集真实会话与命令日志，"
            "共享宿主时钟，采用会话/端口对齐的 L1 硬边；软边仅在 DETACH_TRIGGER 之后启用。"
            "战役含共享咽喉并发、近路径投毒（P2）与机制级外传 stage_to_public_web（P3）。"
            "定位为 Engineering Pilot（n=3），验证「同一套边级评测协议是否可迁移」，"
            "不替代合成主表，亦不宣称企业脱敏 SOC 或零样本泛化。",
        )
        p2 = insert_after(
            p1,
            "评测协议与合成主实验对齐：主报 start→alert 的 e2e 攻击边 F1（CSV 列 F1_LLM / F1_LLM_e2e），"
            "路点分段 F1 作补充（F1_LLM_waypoint）。"
            "为抑制堡垒→错误 proxy 的 hub 旁路，e2e 评测对非 checklist proxy 边施加声明性剪枝；"
            "该设定写入表注，禁止解读为无约束生产 e2e。"
            "身份粒度仍为账号与会话（如 ext_contractor），不接 4A 自然人映射。",
        )
        note = add_pilot_table(doc, p2)
        insert_after(
            note,
            "Takeaway：在同层真采与共享咽喉设定下，LLM-Trace 边级 F1 相对 Watson/Captain 简化基线保持数量级优势，"
            "表明管线可迁移；主结论数字仍以合成表3/表10为准，Mini-Range 不抢摘要头条。",
        )

    # --- §6 讨论：补身份边界 + Mini-Range ---
    disc = find_para(doc, "实验效度与合成基准依赖：")
    if disc is not None:
        set_runs(
            disc,
            "实验效度与合成基准依赖：本文主干实验（表3 基线对比及 +4pp 增益）基于合成应用层基准，且增益集中于 S_gain。"
            "尽管词汇扰动与 ID 盲化（§5.8）排除部分共适应风险，depth 与合成拓扑仍可能耦合。"
            "DARPA syscall 切片（F1≈0.057）划定负面适用域；Mini-Range（表17）在同层真采上给出正迁移，但 n=3 且 e2e 含声明性 hub 剪枝，"
            "不得外推为企业 SOC 效能。注：WATSON/Captain 为仓内简化适配，不宜与 NDSS 原文系统跨域对标。[2][3]",
            size=10.5,
        )
    eth = find_para(doc, "实战部署前提与伦理约束：")
    if eth is not None:
        set_runs(
            eth,
            "实战部署前提与伦理约束：LLM-Trace 效能对链首推断（v_start）强依赖；合成拓扑上 T1b 达 0.96，不可简单外推至 T1a（F1=0.33）或任意真实告警拓扑。"
            "本文输出为账号/会话级攻击边链；共享账号拆分、审批单与 4A/IdP 自然人映射属于企业身份与审计治理下游，本文未实现，亦不得暗示「已定责到具体员工」。"
            "落地须配备 PII 脱敏，并在只读沙箱内对 LLM 生成的 SPL 试跑限流，以隔离幻觉操作风险。",
            size=10.5,
        )

    # --- §7 结论 ---
    conc = find_para(doc, "面向零信任架构下 Tier-2/3")
    if conc is not None:
        set_runs(
            conc,
            "面向零信任架构下 Tier-2/3 审计的语义缺失与误报膨胀问题，本文提出离线单路径边级归因原型 LLM-Trace："
            "将大语言模型语义推理与出处图剪枝结合，经 RAG 与 MLE 提取可审阅攻击链（账号/会话粒度，非自然人定责）。"
            "合成基准上，GT 与 T1b 链首设定下攻击边 F1 均为 0.96，有效抑制咽喉误报；"
            "DARPA 负面对照与 Mini-Range 同层真采 Pilot 共同构成外效度三角，主结论仍锚定合成表。"
            "云端 API 适高精度归因，本地 7B 以约 6 个百分点折损换数据不出域。"
            "未来工作将在企业脱敏日志上验证鲁棒性、探索多路径召回，并将自然人映射留给 4A/IdP 下游系统。",
            size=10.5,
        )

    # --- 附录口径补充 ---
    app = find_para(doc, "主结论以表3（GT 链首 F1=0.96）与表10")
    if app is not None:
        set_runs(
            app,
            "主结论以表3（GT 链首 F1=0.96）与表10（T1b 部署轨 F1=0.96）为准；"
            "表17 Mini-Range 为同层真采辅助证据；其余表格为辅助分析或不同设定，不得与主数字并列。",
            size=10.5,
        )

    doc.save(str(DST))
    print("WROTE", DST)


if __name__ == "__main__":
    main()
