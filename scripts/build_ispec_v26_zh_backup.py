# -*- coding: utf-8 -*-
"""ISPEC v26 同内容中文备份（与 EN 主张/数字对齐；非正式投稿稿）。"""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "LLM_Trace_ISPEC2026_Paper_v26_ZH_backup.docx"
REFS = json.loads((ROOT / "references" / "ei_references_curated.json").read_text(encoding="utf-8"))
KIND = {"C": "[C]", "J": "[J]", "S": "[S]", "R": "[R]", "EB": "[EB]"}


def fmt(ref: dict) -> str:
    auth = ", ".join(ref["authors"])
    tag = KIND.get(ref.get("kind", "C"), "[C]")
    body = f"[{ref['id']}] {auth}. {ref['title']}{tag}. {ref['venue']}, {ref['year']}."
    if ref.get("doi"):
        body += f" DOI:{ref['doi']}"
    elif ref.get("url"):
        body += f" {ref['url']}"
    return body


def set_run_font(run, size=11, bold=False, eastasia="宋体"):
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), eastasia)


def p(doc, text, bold=False, size=11, align=None):
    para = doc.add_paragraph()
    if align is not None:
        para.alignment = align
    run = para.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return para


def h(doc, text, level=1):
    return doc.add_heading(text, level=level)


def table(doc, caption, headers, rows):
    p(doc, caption, bold=True, size=10)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, x in enumerate(headers):
        t.rows[0].cells[j].text = str(x)
    for i, row in enumerate(rows, 1):
        for j, v in enumerate(row):
            t.rows[i].cells[j].text = str(v)
    doc.add_paragraph()


def boot_ci(deltas, n_boot=10000, seed=42):
    rng = random.Random(seed)
    n = len(deltas)
    boots = []
    for _ in range(n_boot):
        s = [deltas[rng.randrange(n)] for __ in range(n)]
        boots.append(sum(s) / n)
    boots.sort()
    return sum(deltas) / n, boots[249], boots[9749]


def build():
    cf = list(csv.DictReader((ROOT / "4.3" / "results_counterfactual_semantic.csv").open(encoding="utf-8-sig")))
    t1b = list(csv.DictReader((ROOT / "4.3" / "results_t1b_topology_perturb.csv").open(encoding="utf-8-sig")))
    gain_all = list(
        csv.DictReader((ROOT / "4.3" / "results_per_campaign_gain_boundary.csv").open(encoding="utf-8-sig"))
    )
    gain = [r for r in gain_all if r["Campaign"] in {"C_00", "C_01", "C_02", "C_03", "C_04", "C_08"}]
    deltas = [float(r["Delta_F1"]) for r in gain_all]
    mean_d, lo, hi = boot_ci(deltas)
    w = sum(1 for d in deltas if d > 0)
    t_ = sum(1 for d in deltas if d == 0)
    l = sum(1 for d in deltas if d < 0)
    pilot = list(
        csv.DictReader(
            (ROOT / "4.6 reality data" / "pilot" / "results" / "results_pilot.csv").open(encoding="utf-8-sig")
        )
    )

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(15.5), Cm(23.5)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.top_margin = sec.bottom_margin = Cm(2.0)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run(
        "LLM-Trace：面向零信任 Tier-2/3 合规审计的应用层出处图单路径语义归因"
    )
    set_run_font(r, size=14, bold=True, eastasia="黑体")
    p(
        doc,
        "【内部中文备份】与 LLM_Trace_ISPEC2026_Paper_v26_EN.docx 同主张同数字；非正式投稿稿。",
        size=10,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )

    h(doc, "摘要")
    p(
        doc,
        "零信任 Tier-2/3 审计常因堡垒机/4A/库日志形成过大出处子图而难以人工复核。"
        "LLM-Trace 在账号/会话粒度做单路径语义归因：RAG 检索、反向闭包候选、批式 LLM 边打分与 MLE 路径抽取。"
        "在公平同图单路径协议下（合成应用层基准 20 战役，ρ=3000），LLM-Trace 主结果 F1=0.96（FP/FN=4/4），"
        "相对同图 hub-penalty 对照 L2-SP（F1=0.92，FP/FN=8/8）与规则先验 L2-SP-Rule（F1=0.90）"
        f"分别为 ΔF1=+0.04/+0.06，相对 L2-SP 残差错误减半。协议对齐消融与离线分数反事实表明，"
        f"增量来自非均匀 LLM 边分；战役增益集中（W/T/L={w}/{t_}/{l}），并报告 C_03 回归。"
        "部署边界含链首阶梯、深良性 T1b 崩溃（20/20→0/20）、DARPA 系统调用负对照（F1≈0.057）、"
        "同层真采案例研究（n=3；正文仅报 unpruned e2e F1∈{0.0,0.5}）及本地 7B 权衡（F1=0.90）。"
        "贡献为可复现的 LLM 语义归因实践评测包，而非对官方商业/学术二进制的对打。",
    )
    p(doc, "关键词：零信任；合规审计；出处图；语义归因；单路径归因；大语言模型", size=10)

    h(doc, "1 引言")
    p(
        doc,
        "研究应用层日志上的离线 Tier-2/3 合规研判（账号、审批、命令对象语义），"
        "有别于 DARPA Transparent Computing 等系统调用出处 [10]。宽窗抽象 [2] 与反向闭包 [3] "
        "易致枢纽假阳性爆炸；无约束 LLM 查询可能不可执行 [4–6]。分析师需要可复核的账号/会话攻击路径。",
    )
    p(
        doc,
        "LLM-Trace 以 LLM 语义打分为核心闭环：RAG [7]、反向 BFS 候选、批式 LLM 软分与 Dijkstra MLE 单路径"
        "（Text-to-SPL 仅辅助，见附录 B）。贡献：(1) LLM 驱动单路径语义归因，主表 Table/表2 F1=0.96，"
        "同图相对 L2-SP/L2-SP-Rule 的 ΔF1=+0.04/+0.06，含协议对齐消融与回归披露；"
        "(2) 链首部署阶梯与深良性失效；(3) DARPA 负对照、n=3 同层案例（正文 unpruned 下界）与本地 7B 敏感性。",
    )

    h(doc, "2 相关工作")
    p(
        doc,
        "系统调用出处检测器（HOLMES、POIROT、Kairos、反向闭包类、UNICORN 等）[3,12–16,18,26] "
        "侧重子图或训练模型。会话窗抽象 [2] 与告警研判 [20,21] 降低疲劳但未覆盖自然语言合规联结。"
        "LLM 安全综述与 ISPEC 实践文 [4,28–30] 激励 LLM 辅助。本文将多边闭包作可评审性对照，"
        "在小候选集上做零样本 LLM 打分，服务离线零信任路径归因实践。",
    )

    h(doc, "3 方法")
    p(
        doc,
        "威胁模型：经堡垒机/库的 LotL 横向移动 [9] 及并发会话/代理旁路抬高枢纽度。"
        "真采案例正文报 unpruned e2e，规则开启分数见附录 C。",
    )
    p(
        doc,
        "流水线（LLM 打分为语义核心）：Intent+RAG → 图 G → 自告警反向 BFS → I_causal "
        "→ 批式 LLM 分 p(e) → w(e)=-log(max(1-p(e),ε)) → Dijkstra 路径。"
        "同图非 LLM 对照：L2-SP、L2-SP-Rule，用于度量语义增益。",
    )

    h(doc, "4 实验设置")
    p(
        doc,
        "合成主集 C_00–C_19（SEED=42），ρ=3000；主后端 DeepSeek V4-Flash，temperature=0.0，τ=0.85；"
        "本地 Qwen2.5-7B-Instruct。表1 多边 foil 为仓内简化范式，非官方二进制。"
        "唯一主结果：表2 LLM-Trace F1=0.96。表5 仅为反事实轨。",
    )

    h(doc, "5 结果")
    h(doc, "5.1 可评审性对照与 LLM 单路径归因", level=2)
    table(
        doc,
        "表1 多边可评审性对照（不可与表2 比 F1；ρ=3000）",
        ["范式（仓内简化）", "F1", "FP", "FN"],
        [
            ["仅告警对照", "0.000", "2", "100"],
            ["会话窗对照", "0.004", "50000", "0"],
            ["反向闭包对照", "0.059", "3168", "0"],
        ],
    )
    table(
        doc,
        "表2 公平同图单路径对比（GT 链首）— LLM-Trace 主结果",
        ["系统", "LLM", "F1", "FP", "FN", "ΔF1 vs L2-SP"],
        [
            ["L2-SP-Rule", "否", "0.90", "10", "10", "−0.02"],
            ["L2-SP", "否", "0.92", "8", "8", "0.00"],
            ["LLM-Trace", "是", "0.96", "4", "4", "+0.04"],
        ],
    )
    p(doc, "主结果：LLM-Trace F1=0.96；L2-SP/L2-SP-Rule 为度量语义增益的对照，非本系统。")

    h(doc, "5.2 消融与条件增益", level=2)
    table(
        doc,
        "表3 协议对齐消融",
        ["层级", "协议", "F1", "FP"],
        [
            ["L1", "多边反向闭包", "0.059", "3168"],
            ["L2", "多边+I_causal", "0.059", "3168"],
            ["L2-SP", "单路径 hub-penalty", "0.92", "8"],
            ["L2-SP-const", "常数分单路径", "0.90", "10"],
            ["L3", "非均匀 LLM 分", "0.96", "4"],
        ],
    )
    table(
        doc,
        "表4 相对 L2-SP 的战役增益/回归（节选）",
        ["战役", "L2-SP_F1", "LLM_F1", "ΔF1"],
        [[r["Campaign"], r["Captain_F1"], r["LLM_F1"], r["Delta_F1"]] for r in gain],
    )
    p(
        doc,
        f"20 战役 W/T/L={w}/{t_}/{l}；均值战役 ΔF1={mean_d:.2f}，bootstrap 95% CI [{lo:.2f},{hi:.2f}]。"
        f"难例 C_00/01/02/04 各 +0.4；C_03 回归。聚合主结果仍为表2 的 0.96。",
    )

    h(doc, "5.3 反事实与 RAG 压力", level=2)
    table(
        doc,
        "表5 离线语义分反事实（非主结果）",
        ["模式", "F1", "FP", "FN"],
        [[r["Mode"], r["F1"], r["FP"], r["FN"]] for r in cf],
    )
    p(doc, "表5 不替代表2。压力克隆 C_21–C_25 上 RAG 使 F1 自 0.6 升至 1.0。")

    h(doc, "5.4 链首与深良性扰动", level=2)
    table(
        doc,
        "表6 链首部署阶梯",
        ["设定", "L2-SP F1", "LLM-Trace F1", "Hit"],
        [
            ["GT 上界", "0.92", "0.96", "oracle"],
            ["T1b 自动推断", "0.88", "0.96", "20/20"],
            ["T2 最长路", "0.74", "0.78", "0/20"],
            ["T1a UEBA 1-hop", "0.33", "0.33", "—"],
        ],
    )
    table(
        doc,
        "表7 深良性链下 T1b 恢复率",
        ["设定", "Hops", "Gamma", "Recovery"],
        [[r["Setting"], r["Inject_Hops"], r["Gamma"], r["Recovery_Rate"]] for r in t1b],
    )
    p(doc, "默认 T1b 20/20，深良性 8/12 跳崩溃为 0/20；提高动作先验可恢复。非生产保证。")

    h(doc, "5.5 外部边界、真采案例与本地 7B", level=2)
    p(doc, "DARPA TC 切片 F1≈0.057 [10]，为域外负对照。")
    table(
        doc,
        "表8 同层真采案例（n=3；仅 unpruned；不泛化）",
        ["案例", "闭包对照 F1", "LLM-Trace e2e unpruned"],
        [[r["Pilot"], r["F1_Captain"], r["F1_LLM_e2e_unpruned"]] for r in pilot],
    )
    p(
        doc,
        "正文仅报 unpruned∈{0.0,0.5}；规则开启 pruned=1.0 见附录 C。"
        "本地 7B：F1=0.90（−6pp），墙钟约 302s vs API 约 736s。",
    )

    h(doc, "6 讨论与局限")
    p(
        doc,
        "实践价值在于 LLM 单路径语义归因及可度量打分层增益（ΔF1=+0.04），"
        "并披露条件增益、回归与部署失效。局限：合成主结果、n=3 案例、简化对照、无多路径 APT 覆盖。",
    )

    h(doc, "7 结论")
    p(
        doc,
        "LLM-Trace 提供面向 ISPEC 实践经验轨的 LLM 中心离线路归因评测包："
        "主结果 F1=0.96、相对强单路径对照的语义增益、链首敏感性、外部下界与 7B 权衡。",
    )

    h(doc, "伦理声明")
    p(doc, "双盲匿名；合成日志与隔离靶场；无生产个人数据；查询应只读沙箱执行。")

    h(doc, "参考文献")
    for ref in sorted(REFS, key=lambda x: x["id"]):
        p(doc, fmt(ref), size=9)

    h(doc, "附录 A 可复现映射")
    table(
        doc,
        "表A1 表→产物",
        ["表", "产物", "角色"],
        [
            ["2", "4.3/results_431.csv 等", "主结果"],
            ["3", "results_three_level_ablation.csv", "消融"],
            ["4", "results_per_campaign_gain_boundary.csv", "战役Δ"],
            ["5", "results_counterfactual_semantic.csv", "反事实"],
            ["7", "results_t1b_topology_perturb.csv", "深良性"],
            ["8", "pilot/results/results_pilot.csv", "真采 unpruned"],
            ["C", "同 CSV pruned 列", "规则敏感性"],
        ],
    )

    h(doc, "附录 B 辅助 Text-to-SPL")
    p(doc, "自建 500 问句集上 RAG 模板层提升难连接可执行性；不进攻击边 F1 主结果。")

    h(doc, "附录 C 规则开启敏感性（非正文头条）")
    table(
        doc,
        "表C1 同 n=3 案例规则开启",
        ["案例", "unpruned", "pruned"],
        [[r["Pilot"], r["F1_LLM_e2e_unpruned"], r["F1_LLM_e2e"]] for r in pilot],
    )

    doc.save(str(OUT))
    print("WROTE", OUT)


if __name__ == "__main__":
    build()
