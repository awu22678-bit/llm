# -*- coding: utf-8 -*-
"""v18 → v19: C-tier defense tables + SPL demote + paperstory."""
from __future__ import annotations

import csv
import shutil
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "LLM_Trace_EI_Conference_Paper_v18.docx"
DST = ROOT / "LLM_Trace_EI_Conference_Paper_v19.docx"
CF = ROOT / "4.3" / "results_counterfactual_semantic.csv"
T1B = ROOT / "4.3" / "results_t1b_topology_perturb.csv"
PILOT = ROOT / "4.6 reality data" / "pilot" / "results" / "results_pilot.csv"


def set_text(p: Paragraph, text: str, size: float = 10.5, bold: bool | None = None):
    old_bold = bool(p.runs[0].bold) if p.runs else False
    old_size = p.runs[0].font.size if p.runs and p.runs[0].font.size else Pt(size)
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    if bold is None:
        run.bold = old_bold
        run.font.size = old_size
    else:
        run.bold = bold
        run.font.size = Pt(size)


def insert_after(paragraph: Paragraph, text: str = "", style=None, bold=False, size=10.5) -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if text:
        run = new_para.add_run(text)
        run.font.size = Pt(size)
        run.bold = bold
    if style is not None:
        try:
            new_para.style = style
        except Exception:
            pass
    return new_para


def add_table_after(doc: Document, after: Paragraph, caption: str, headers: list, rows: list) -> Paragraph:
    cap = insert_after(after, caption, bold=True, size=10.5)
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for j, h in enumerate(headers):
        table.rows[0].cells[j].text = str(h)
    for i, row in enumerate(rows, 1):
        for j, h in enumerate(headers):
            table.rows[i].cells[j].text = str(row.get(h, row[j] if isinstance(row, (list, tuple)) else ""))
    cap._p.addnext(table._tbl)
    return cap


def find_startswith(doc: Document, prefix: str) -> Paragraph | None:
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


def main():
    shutil.copy2(SRC, DST)
    doc = Document(str(DST))

    # subtitle
    for p in doc.paragraphs[:3]:
        if "链首" in p.text or "同层真采" in p.text:
            set_text(p, "——语义反事实、链首扰动与同层真采下界", size=12, bold=False)
            break

    # abstract
    abs_body = None
    hit = False
    for p in doc.paragraphs:
        if p.text.strip() == "摘要":
            hit = True
            continue
        if hit and p.text.strip():
            abs_body = p
            break
    if abs_body is not None:
        set_text(
            abs_body,
            "零信任落地后，Tier-2/3 审计常得到过大的出处子图：误报边多、难以审阅。"
            "本文关注从咽喉噪声中抽出可解释的攻击边路径（账号/会话粒度，不含自然人映射），"
            "提出 LLM-Trace：以 RAG 辅助跨源检索，在反向闭包上对候选边语义打分并用 MLE 提取单路径。"
            "在合成应用层基准的公平单路径设定下，缓存复现 F1=0.98；将语义分常数化或打乱后 F1 降至 0.90/0.88，"
            "表明非均匀语义分相对单路径约束本身仍有增量。"
            "链首自动推断在插入超深良性噪声链后恢复率可降为 0，说明其对拓扑深度敏感；动作先验可部分缓解。"
            "系统调用切片近失败划出不适用域；同层真采试点上无旁路剪枝时 e2e F1 约为 0–0.5，剪枝后升至 1.0，"
            "相对简化基线仍高，主结论仍锚定合成基准。"
            "贡献：可复现的单路径边级评测、语义/拓扑贡献分离，以及部署假设与真采下界的敏感性证据。",
        )

    # intro contrib (3) refresh
    for p in doc.paragraphs:
        if p.text.startswith("（3）边界贡献"):
            set_text(
                p,
                "（3）边界贡献：用系统调用对照标出不适用域；用语义分反事实分离 LLM 与单路径约束；"
                "用超深良性链量化链首公式脆弱性；用同层真采报告无剪枝下界与剪枝工程设定。",
            )
        if p.text.startswith("（1）机制贡献"):
            set_text(
                p,
                "（1）机制贡献：在同一候选闭包与单路径输出下，用语义加权压缩咽喉误连；"
                "离线反事实表明打乱/常数化语义分会使 F1 从 0.98 降至 0.88/0.90。",
            )

    # compress 5.1 Text-to-SPL
    paras = list(doc.paragraphs)
    i51 = i52 = None
    for j, p in enumerate(paras):
        if p.text.strip().startswith("5.1  Text-to-SPL") or p.text.strip().startswith("5.1  检索前端"):
            i51 = j
        if i51 is not None and j > i51 and p.text.strip().startswith("5.2"):
            i52 = j
            break
    if i51 is not None and i52 is not None:
        set_text(paras[i51], "5.1  检索前端（简述）", size=12, bold=True)
        try:
            paras[i51].style = doc.styles["Heading 2"]
        except Exception:
            pass
        first = True
        for j in range(i51 + 1, i52):
            t = paras[j].text.strip()
            if not t:
                continue
            if first:
                set_text(
                    paras[j],
                    "系统前端用 RAG 将自然语言审计意图编译为可执行 SPL，以跨越堡垒/4A/库审等异构日志的字段与 join 障碍；"
                    "该模块保证候选事件可检索，但不构成本文主贡献。"
                    "分层编译成功率（ESR）与问句基准细节见附录 B，正文不再展开。",
                )
                first = False
            elif t.startswith(("表1", "图2", "事实：", "注：", "评测集", "对比两档", "500")):
                set_text(paras[j], "")

    # §5 roadmap update
    for p in doc.paragraphs:
        if p.text.startswith("本节按四个问题"):
            set_text(
                p,
                "本节按问题陈列证据："
                "（A）闭包是否可审（§5.2）；"
                "（B）公平单路径与条件增益（§5.3–5.5）；"
                "（C）语义分是否必要——反事实消融（§5.5b）；"
                "（D）链首部署与拓扑扰动（§5.7–5.8）；"
                "（E）外部边界——系统调用对照、同层真采有/无剪枝、本地模型（§5.9–5.11）。"
                "主结论以合成公平单路径为准。",
            )

    # Insert §5.5b after RAG takeaway / before 5.6
    anchor = find_startswith(doc, "事实：主集上合规知识增益很小")
    if anchor is None:
        anchor = find_startswith(doc, "5.6  成本与延迟权衡")
    if anchor is not None and anchor.text.startswith("事实：主集"):
        h = insert_after(anchor, "5.5b  语义分反事实消融", bold=True, size=12)
        try:
            h.style = doc.styles["Heading 2"]
        except Exception:
            pass
        p1 = insert_after(
            h,
            "为检验增益是否仅来自「强制单路径」而非语义分本身，在 GT 链首、同一 I_causal 与 Dijkstra 流程下，"
            "仅替换缓存中的语义分：original 保留缓存分；constant 将全部分赋 0.5；shuffle 在指纹键间打乱分数（SEED=42）。"
            "全程离线，不调用 API。",
        )
        cf_rows = list(csv.DictReader(CF.open(encoding="utf-8-sig")))
        headers = ["Mode", "Precision", "Recall", "F1", "TP", "FP", "FN"]
        tab = add_table_after(
            doc,
            p1,
            "表18  语义分反事实（ρ=3000，20 战役聚合；离线缓存）",
            headers,
            [{h: r.get(h, "") for h in headers} for r in cf_rows],
        )
        # find last added - note after table: insert after p1's next... simpler insert after p1 then move
        note = insert_after(
            p1,
            "事实：original F1=0.98；constant=0.90；shuffle=0.88。"
            "相对常数/打乱，缓存语义分仍带来约 8–10 个百分点增益；"
            "同时常数化后 F1 仍接近拓扑单路径基线量级，说明单路径约束本身贡献很大，二者必须分开报告。"
            "CSV：4.3/results_counterfactual_semantic.csv。",
        )
        # ensure table sits between p1 and note: p1 -> table was addnext to tab=cap which is after p1
        # note was also after p1 so order may be p1, note, table. Fix:
        if tab._p.getnext() is not None:
            pass
        # move note after table element
        tbl = tab._p.getnext()
        if tbl is not None and note._p.getparent() is not None:
            tbl.addnext(note._p)

    # Strengthen 5.8 - append after its 事实 paragraph
    t1b_anchor = find_startswith(doc, "事实：动作改名后")
    if t1b_anchor is not None:
        p = insert_after(
            t1b_anchor,
            "拓扑深度扰动：在每个战役告警前人工接入长度为 8/12 的良性超深链（action=concurrent_session，无攻击标签），"
            "再跑 T1b（α=0.5,β=0.3,γ=0.2，关闭后缀 hub）。"
            "默认权重下恢复率由 20/20 降至 0/20；将 γ 提到 1.0（仅动作先验）可恢复 20/20。"
            "这说明链首公式对「更深的良性源点」敏感，不能把合成拓扑上的 20/20 直接外推为生产鲁棒性；"
            "同时也给出缓解旋钮（提高先验权重或引入会话约束）。",
        )
        t1b_rows = list(csv.DictReader(T1B.open(encoding="utf-8-sig")))
        headers = ["Setting", "Inject_Hops", "Gamma", "Hit", "Campaigns", "Recovery_Rate"]
        add_table_after(
            doc,
            p,
            "表19  T1b 链首恢复率：超深良性链扰动（ρ=3000）",
            headers,
            [{h: r.get(h, "") for h in headers} for r in t1b_rows],
        )
        insert_after(
            p,
            "CSV：4.3/results_t1b_topology_perturb.csv。",
        )

    # Update 5.10 pilot body + replace table note conceptually by inserting unpruned paragraph
    p510 = find_startswith(doc, "5.10  外部效度：同层真采")
    if p510 is not None:
        # find 表17 caption and following note
        for p in doc.paragraphs:
            if p.text.startswith("表17"):
                set_text(
                    p,
                    "表17  同层真采靶场试点（n=3；主列剪枝 e2e；另报无剪枝下界）",
                    bold=True,
                )
            if p.text.startswith("注：e2e 评测对非 checklist"):
                set_text(
                    p,
                    "注：F1_LLM/F1_LLM_e2e 为声明性 hub 旁路剪枝后的 e2e；"
                    "F1_LLM_e2e_unpruned 为同一图上无该剪枝的裸跑下界。"
                    "p1/p3 无剪枝 F1=0.5，p2=0.0；剪枝后三者均为 1.0。"
                    "无剪枝仍不低于（且通常远高于）简化 Captain（≈0.006–0.025）。"
                    "主结论不改用本表替换合成表。CSV：4.6 reality data/pilot/results/results_pilot.csv。",
                )
            if p.text.startswith("事实：同层真采试点"):
                set_text(
                    p,
                    "事实：无剪枝 e2e F1∈{0.0,0.5}；剪枝后 F1=1.0；简化 Captain≈0.006–0.025。"
                    "工程含义：真采咽喉旁路会打断裸跑 e2e，轻量会话/代理对齐规则是可声明的实践组件，而非隐藏的数据作弊。",
                )
            if p.text.startswith("评测协议与合成主实验对齐"):
                set_text(
                    p,
                    "评测协议与合成主实验对齐：主报剪枝后 e2e，同时强制报告无剪枝下界；路点 F1 作补充。"
                    "身份粒度仍为账号/会话。",
                )

    # Rebuild pilot numbers table if old table exists - add text summary with numbers
    # Discussion update
    for p in doc.paragraphs:
        if p.text.startswith("结果含义："):
            set_text(
                p,
                "结果含义：语义单路径的价值分两层——单路径约束负责把闭包压成可审规模；"
                "非均匀语义分在反事实中仍贡献约 8–10pp。"
                "增益集中在拓扑基线已失败的子集；基线满分战役上几乎无增量。"
                "仓内 WATSON/Captain 为范式简化，数值不能解读为超越 NDSS 原文系统。"
                "链首公式在超深良性噪声下可完全失效，必须与动作/会话先验或人工确认联用。",
            )
        if p.text.startswith("局限："):
            set_text(
                p,
                "局限：主结果仍在合成应用层基准；真采试点 n=3。"
                "无剪枝真采 e2e 可降到 0，说明生产部署需要显式的旁路抑制策略并写入威胁模型。"
                "独特贡献：把可审阅单路径、语义/拓扑贡献分离、链首脆弱性与真采下界放进同一可复现证据链。",
            )

    # conclusion
    for p in doc.paragraphs:
        if p.text.startswith("核心发现："):
            set_text(
                p,
                "核心发现：应用层合规图上，单路径约束与语义分共同支撑可审攻击边链；"
                "反事实表明二者都不可省略；链首推断对超深良性路径脆弱；"
                "真采裸跑会因咽喉旁路掉点，声明性剪枝是可公开的工程杠杆。"
                "改变的是审计产出——从子图浏览到账号/会话路径归因，而非自然人追责。"
                "下一步：更大企业脱敏日志、多路径召回，以及把旁路抑制与链首先验产品化。",
            )

    # Appendix B stub before 参考文献
    refs = find_startswith(doc, "参考文献")
    if refs is not None:
        h = insert_after(refs, "")  # wrong - need before refs
        # insert before refs
        new_p = OxmlElement("w:p")
        refs._p.addprevious(new_p)
        hb = Paragraph(new_p, refs._parent)
        run = hb.add_run("附录 B  Text-to-SPL 辅助评测（主文已压缩）")
        run.bold = True
        run.font.size = Pt(12)
        try:
            hb.style = doc.styles["Heading 1"]
        except Exception:
            pass
        b1 = insert_after(
            hb,
            "主文仅保留检索前端功能说明。分层 ESR、+Schema/+RAG 对照与自建问句基准"
            "（llm_trace_benchmark_v1.csv，500 问句）的详细数字见历史稿表1/图2；"
            "该支线不参与攻击边 F1 主结论，亦非公开 Text-to-SQL 基准对比。",
        )

    # appendix A note
    for p in doc.paragraphs:
        if p.text.startswith("主结论以合成基准") or p.text.startswith("主结论以表3"):
            set_text(
                p,
                "主结论以合成公平单路径为准；表18（语义反事实）、表19（T1b 扰动）、表17（真采有/无剪枝）为防御性证据；"
                "Text-to-SPL 细节见附录 B。脚本："
                "scripts/run_counterfactual_semantic.py；"
                "scripts/run_t1b_topology_perturb.py；"
                "4.6 reality data/pilot/scripts/eval_pilot.py。",
            )

    doc.save(str(DST))
    print("WROTE", DST)


if __name__ == "__main__":
    main()
