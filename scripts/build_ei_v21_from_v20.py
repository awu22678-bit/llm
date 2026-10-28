# -*- coding: utf-8 -*-
"""v20 → v21: L2-SP protocol fix text; S_gain/failure cases; soften claims."""
from __future__ import annotations

import csv
import shutil
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "LLM_Trace_EI_Conference_Paper_v20.docx"
DST = ROOT / "LLM_Trace_EI_Conference_Paper_v21.docx"
GAIN = ROOT / "4.3" / "results_per_campaign_gain_boundary.csv"


def set_text(p: Paragraph, text: str, size: float | None = None, bold: bool | None = None):
    old_bold = bool(p.runs[0].bold) if p.runs else False
    old_size = p.runs[0].font.size if p.runs and p.runs[0].font.size else Pt(10.5)
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    run.bold = old_bold if bold is None else bold
    run.font.size = old_size if size is None else Pt(size)


def insert_after(paragraph: Paragraph, text: str = "", bold: bool = False, size: float = 10.5) -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if text:
        run = new_para.add_run(text)
        run.font.size = Pt(size)
        run.bold = bold
    return new_para


def add_table_after(doc: Document, after: Paragraph, caption: str, headers: list, rows: list) -> Paragraph:
    cap = insert_after(after, caption, bold=True, size=10.5)
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for j, h in enumerate(headers):
        table.rows[0].cells[j].text = str(h)
    for i, row in enumerate(rows, 1):
        for j, h in enumerate(headers):
            table.rows[i].cells[j].text = str(row.get(h, ""))
    cap._p.addnext(table._tbl)
    return cap


def main():
    shutil.copy2(SRC, DST)
    doc = Document(str(DST))

    for p in doc.paragraphs:
        t = p.text.strip()

        if t.startswith("零信任落地后，Tier-2/3"):
            set_text(
                p,
                "零信任落地后，Tier-2/3 审计常得到过大的出处子图：误报边多、难以审阅。"
                "本文关注从咽喉噪声中抽出可解释的攻击边路径（账号/会话粒度，不含自然人映射），"
                "提出 LLM-Trace：以 RAG 辅助跨源检索，在反向闭包上对候选边语义打分并用 MLE 提取单路径。"
                "主实验在合成应用层基准、公平单路径设定下取得 F1=0.96"
                "（相对仓内简化单路径基线 +4pp；非官方 WATSON/Captain 复现）。"
                "离线语义分反事实中，分数常数化/打乱后 F1 降至 0.90/0.88；"
                "同协议下「I_causal+拓扑单路径」已达约 0.90–0.92，说明语义分提供增量而非替代单路径约束。"
                "链首自动推断在超深良性噪声下可完全失效；系统调用切片划出不适用域；"
                "同层真采试点（n=3）无旁路剪枝 e2e F1 约为 0–0.5，剪枝后升至 1.0，主结论仍锚定合成基准。"
                "定位为 Practice and Experience：交付可复现评测协议与部署敏感性证据，而非 SOTA 宣称。",
            )

        if t.startswith("表5 按三级管线报告"):
            set_text(
                p,
                "表5 先按边集规模展示闭包膨胀：L1/L2 以多边集评测（说明 FP 不可审），"
                "L2 启用 I_causal 后平均 |E| 仍与 L1 相同（163；C_08 均为 161），咽喉同窗噪声无法被硬过滤剔除。"
                "为堵住「L3 跃迁仅因改成单路径」的协议质疑，补充同构单路径对照："
                "L2-SP=I_causal + hub 惩罚最短路（即表3 Captain-SinglePath，F1=0.92）；"
                "L2-SP-const=同 Dijkstra 流程但语义分全常数化（表18 constant，F1=0.90）；"
                "L3=非均匀语义分 MLE（表3，F1=0.96）。"
                "因此相对 L2-SP 的 +4pp、相对 L2-SP-const 的约 +6–8pp，才是语义打分增量；"
                "L1→L3 的 F1 从 0.059 到 0.96 同时包含输出粒度变化，不得单独解读为 LLM 魔法。",
            )

        if t.startswith("注：Avg |E| 为 20 战役"):
            set_text(
                p,
                "注：Avg |E| 为 20 战役宏平均边数；L1/L2 为多边集协议（展示不可审阅性）；"
                "公平因果增量请读 L2-SP（表3，0.92）/ L2-SP-const（表18，0.90）→ L3（表3，0.96）。",
            )

        if t.startswith("事实：仅时空硬过滤"):
            set_text(
                p,
                "事实：时空硬过滤不减少咽喉假阳性边数；在同构单路径协议下，"
                "无 LLM 拓扑单路径约 0.90–0.92，加入非均匀语义分后主表升至 0.96。",
            )

        if t.startswith("事实：相对简化单路径基线的 +4"):
            set_text(
                p,
                "事实：相对仓内简化单路径基线的 +4pp 几乎全部来自启发式未满分的战役子集；"
                "同时存在局部回归（见下）。",
            )

        if t.startswith("结果含义："):
            set_text(
                p,
                "结果含义：价值分三层——（i）单路径约束把闭包压成可审规模；"
                "（ii）非均匀语义分在同构单路径协议上再贡献约 4–8pp；"
                "（iii）增益集中在拓扑基线已失败的子集，并可能在个别战役回归。"
                "仓内 WATSON/Captain/SIEM 仅作范式对照，数值不能解读为相对 NDSS 原文系统的优势。"
                "链首公式在超深良性噪声下可完全失效，须与动作/会话先验或人工确认联用。",
            )

        if t.startswith("基线说明："):
            set_text(
                p,
                "基线说明：SIEM/WATSON/Captain 均为仓内 simplified reimplementation"
                "（见 docs/BASELINE_DECLARATION.md），仅捕获核心图范式以便同图对照，"
                "非官方开源/原文系统复现；表2/表3 数值不得解读为对 NDSS 等原文系统的直接超越，"
                "亦不得改写为「击败 Captain」。相对增益仅在「同出处图、同输出粒度」内成立。",
            )

    # Insert failure-case table after 条件增益 事实 paragraph
    anchor = None
    for p in doc.paragraphs:
        if p.text.startswith("事实：相对仓内简化单路径基线的 +4") or p.text.startswith(
            "事实：相对简化单路径基线的 +4"
        ):
            anchor = p
            break
    if anchor is None:
        for p in doc.paragraphs:
            if p.text.startswith("5.4  三级消融"):
                anchor = p
                break

    if anchor is not None and not any(
        x.text.startswith("表20  逐战役增益与回归") for x in doc.paragraphs
    ):
        rows_all = list(csv.DictReader(GAIN.open(encoding="utf-8-sig")))
        focus = [
            r
            for r in rows_all
            if r["Campaign"] in {"C_00", "C_01", "C_02", "C_03", "C_04", "C_08"}
        ]
        intro = insert_after(
            anchor,
            "逐战役解剖（复现轨，与表3 主数字管线不同）：S_gain={C_00,C_01,C_02,C_04} 上 "
            "Captain F1=0.6→LLM F1=1.0（Δ=+0.4）；C_08 为咽喉 hub 定性成功案例（双方满分）。"
            "同时必须报告回归：C_03 上 Captain F1=1.0 而 LLM F1=0.6（Δ=-0.4），"
            "说明语义剪枝并非处处增益。主表聚合 F1=0.96 已吸收该类误差；"
            "不得用复现轨宏平均 0.98 替换主结论。",
        )
        headers = ["Campaign", "Captain_F1", "LLM_F1", "Delta_F1", "S_gain"]
        tab = add_table_after(
            doc,
            intro,
            "表20  逐战役增益与回归样例（GT 链首复现轨；摘自 results_per_campaign_gain_boundary.csv）",
            headers,
            [{h: r.get(h, "") for h in headers} for r in focus],
        )
        note = insert_after(
            intro,
            "注：表20 用于展示增益集中与局部回归，不构成第二套主结论；对外引用仍以表3 的 0.96 为准。",
        )
        tbl = tab._p.getnext()
        if tbl is not None:
            tbl.addnext(note._p)

    # Soften table2/3 lead sentences that sound like beating Captain
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("表3 在单路径设定下对比三系统"):
            set_text(
                p,
                "表3 在单路径设定下对比三系统（GT 链首，评测上界）。"
                "仓内 Captain-SinglePath F1=0.92、FP=8；Captain-SinglePath-Rule F1=0.90、FP=10；"
                "LLM-Trace F1=0.96、FP=4。"
                "相对同图同粒度的简化单路径基线分别 +4pp / +6pp；"
                "该增量不得外推为对官方 Captain 系统的超越，也不可外推至 UEBA 1-hop 部署轨（§5.7）。",
            )
        if t.startswith("T1b 部署轨上 LLM 较 Captain"):
            set_text(
                p,
                "T1b 部署轨上，相对同设定仓内简化单路径基线，LLM 由 0.88 升至 0.96（+8pp），与表3 同向；"
                "链首 20/20 仅在合成基准成立，真实拓扑待验证（§5.8），且超深良性链可使恢复率降为 0。",
            )

    doc.save(str(DST))
    print("WROTE", DST)


if __name__ == "__main__":
    main()
