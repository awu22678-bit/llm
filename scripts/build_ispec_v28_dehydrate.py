# -*- coding: utf-8 -*-
"""v27 → v28: dehydrate prose, keep evidence tables/sections; sync EN+ZH."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
SRC_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v27_EN.docx"
SRC_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v27_ZH_backup.docx"
OUT_EN = ROOT / "LLM_Trace_ISPEC2026_Paper_v28_EN.docx"
OUT_ZH = ROOT / "LLM_Trace_ISPEC2026_Paper_v28_ZH_backup.docx"


def set_text(p: Paragraph, text: str, *, size: float | None = None, bold: bool | None = None) -> None:
    old_bold = bool(p.runs[0].bold) if p.runs else False
    old_size = p.runs[0].font.size if p.runs and p.runs[0].font.size else Pt(11)
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    run.bold = old_bold if bold is None else bold
    run.font.size = Pt(size) if size is not None else (old_size or Pt(11))
    run.font.name = "Times New Roman"
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:eastAsia"), "Times New Roman")


def clear_para(p: Paragraph) -> None:
    set_text(p, "")


def force_body_11pt(doc: Document) -> None:
    for p in doc.paragraphs:
        for r in p.runs:
            if r.font.size is None or r.font.size < Pt(11):
                # only bump body-like small text that looks like 10.5
                if r.font.size is not None and r.font.size <= Pt(10.5):
                    r.font.size = Pt(11)


# --- EN replacements ---
EN_51 = (
    "LLM-Trace adopts a RAG-assisted front-end to compile natural language into executable SPL "
    "queries, effectively overcoming cross-source schema barriers (Table 1). This retrieval layer "
    "achieves a macro ESR of 100% under full RAG injection and serves as the compilable baseline "
    "for candidate generation; granular difficulty breakdowns remain in Table 1 and Appendix B."
)

EN_42_EXTRA = (
    " Global baseline disclaimer (applies to all of §5): Alert-only / Session-window / Reverse-closure "
    "foils and L2-SP / L2-SP-Rule are simplified in-repo paradigm controls on the same provenance graph; "
    "they are not official WATSON/Captain/SIEM binaries. Relative gains are valid only under identical "
    "graphs and output granularity and must not be read as beating NDSS systems. Primary headline numbers "
    "are Table 3 and Table 10 (F1=0.96); replay-track 0.98 in subset/counterfactual tables is not primary."
)

EN_DISC = (
    "Taken together, the evidence package means three things for practice. First, single-path constraints "
    "make reverse closures reviewable, while non-uniform LLM edge scores add a measured increment "
    "(about +4pp over L2-SP; constant/shuffle counterfactuals still leave topology-only performance near "
    "0.90). Second, gains concentrate on hard hub campaigns (S_gain) and are not free: C_03 shows local "
    "regression that is absorbed by the primary aggregate F1=0.96. Third, deployment is brittle without "
    "explicit assumptions—deep-benign chains can nullify T1b recovery, syscall graphs are out of scope, "
    "and same-layer capture without bypass suppression can fall to unpruned e2e F1∈{0.0,0.5}. "
    "In-repo foils remain paradigm contrasts only. Unique contribution: a reproducible single-path "
    "attribution protocol that separates semantic credit from topology constraints and reports failure modes "
    "alongside headline accuracy."
)

EN_CONC = (
    "LLM-Trace shows that account/session-level single-path semantic attribution is feasible for offline "
    "Zero Trust Tier-2/3 triage: primary fair single-path F1=0.96 with protocol-aligned semantic credit, "
    "explicit chain-start fragility, and same-layer unpruned lower bounds. What changes is the audit "
    "artifact—from browsing oversized subgraphs to a reviewable attack-edge path—not natural-person naming. "
    "Next: larger de-identified enterprise logs, multi-path recall, and productizing bypass suppression "
    "with chain-start priors."
)

ZH_51 = (
    "LLM-Trace 采用 RAG 辅助前端将自然语言编译为可执行 SPL，以跨越异构日志的字段与 join 障碍（表1）。"
    "在完整 RAG 注入下宏 ESR 达 100%，该检索层作为候选生成的可编译基线；难度分层细节见表1与附录 B。"
)

ZH_42_EXTRA = (
    " 全局基线声明（适用于整个§5）：Alert-only / Session-window / Reverse-closure 箔与 L2-SP / L2-SP-Rule "
    "均为同出处图上的仓内范式对照，非官方 WATSON/Captain/SIEM 二进制；相对增益仅在同图同输出粒度成立，"
    "不得解读为超越 NDSS 原文系统。全文主数字仅表3与表10（F1=0.96）；子集/反事实中的复现轨 0.98 非 primary。"
)

ZH_DISC = (
    "综合证据对实践意味着三点。其一，单路径约束使反向闭包可审阅，非均匀 LLM 边分在同构协议上再提供可测增量"
    "（相对 L2-SP 约 +4pp；常数/打乱反事实后拓扑单路径仍约 0.90）。其二，增益集中于困难咽喉战役（S_gain），"
    "且非无代价：C_03 局部回归已被主表聚合 F1=0.96 吸收。其三，部署依赖显式假设——超深良性链可使 T1b 恢复率归零，"
    "系统调用图划出不适用域，同层真采无旁路抑制时 unpruned e2e 可降至 0–0.5。仓内箔仅为范式对照。"
    "独特贡献：可复现的单路径归因协议，分离语义信用与拓扑约束，并与头条精度一并报告失效模式。"
)

ZH_CONC = (
    "LLM-Trace 表明账号/会话级单路径语义归因可用于离线零信任 Tier-2/3 分诊：主表公平单路径 F1=0.96，"
    "语义增量协议对齐，链首脆弱性与同层 unpruned 下界一并披露。改变的是审计产物——从浏览过大子图到可审攻击边路径，"
    "而非自然人点名。下一步：更大企业脱敏日志、多路径召回，以及旁路抑制与链首先验的产品化。"
)


def dehydrate_en(doc: Document) -> dict:
    stats = {"cleared": 0, "rewritten": 0, "tables_trimmed": 0}
    # §5.1 body
    in_51 = False
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("5.1"):
            in_51 = True
            continue
        if in_51 and (t.startswith("5.2") or t.startswith("5.")):
            in_51 = False
        if in_51 and t and not t.startswith(("Table", "difficulty", "Number", "ESR", "easy", "medium", "hard", "150", "200", "88", "93", "52", "100%")):
            # replace first substantial prose once
            if "RAG" in t or "front-end" in t.lower() or "Front-End" in t or "natural language" in t.lower() or "compile" in t.lower():
                if "macro ESR" not in t:
                    set_text(p, EN_51)
                    stats["rewritten"] += 1
                    # clear following prose until table/section
                    in_51 = "clear_rest"
                    continue
        if in_51 == "clear_rest":
            if t.startswith("5.2") or t.startswith("Table"):
                in_51 = False
            elif t and not re.match(r"^(difficulty|Number|ESR|easy|medium|hard|\d)", t):
                clear_para(p)
                stats["cleared"] += 1

    # Clear Fact:/Note: lines in results (keep table notes that are short? clear Fact and long Note paragraphs)
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("Fact:") or t.startswith("Fact："):
            clear_para(p)
            stats["cleared"] += 1
        elif t.startswith("Note:") or t.startswith("Note："):
            # keep very short table-critical notes; clear long defensive notes in body
            if len(t) > 120 or "must not" in t.lower() or "simplified" in t.lower() or "warehouse" in t.lower():
                # if it's clearly a paragraph note under results, clear; captions often "Note:" after tables
                if "Table" not in t[:20]:
                    clear_para(p)
                    stats["cleared"] += 1

    # Strengthen §4.2
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("In order to avoid mixed reading") or t.startswith("To avoid mixed") or (
            "main conclusion numbers" in t and "0.96" in t
        ):
            if "Global baseline disclaimer" not in t:
                set_text(p, t.rstrip(".") + "." + EN_42_EXTRA)
                stats["rewritten"] += 1

    # Compress repeated disclaimer paragraphs in §5
    for p in doc.paragraphs:
        t = p.text.strip()
        low = t.lower()
        if not t:
            continue
        if t.startswith(("5.", "Table", "Figure", "Fig.", "System", "Campaign", "Mode", "Level", "Setting", "Backend", "Pilot", "Subset")):
            continue
        # long defensive repeats
        if ("must not be extrapolated" in low or "must not be interpreted" in low or "defeating captain" in low) and len(t) > 180:
            if "Global baseline" not in t:
                clear_para(p)
                stats["cleared"] += 1
        # campaign anatomy long prose before Table 20 — replace with short pointer
        if t.startswith("Battle-by-campus") or t.startswith("Campaign-by-campaign") or (
            "S_gain=" in t and "C_03" in t and len(t) > 200
        ):
            set_text(
                p,
                "Table 20 summarizes campaign-level gain and regression on the replay track "
                "(S_gain uplift vs C_03 local drop); full per-campaign scores remain in Table A3. "
                "Primary aggregate stays Table 3 (F1=0.96).",
            )
            stats["rewritten"] += 1

    # Discussion / conclusion
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("Taken together") or t.startswith("Result meaning") or t.startswith("结果含义"):
            set_text(p, EN_DISC)
            stats["rewritten"] += 1
        if t.startswith("Limitations.") or t.startswith("局限："):
            # keep limitations but shorten if English long
            if t.startswith("Limitations.") and len(t) > 400:
                set_text(
                    p,
                    "Limitations. Headlines remain synthetic; real capture is n=3; pruned perfect scores "
                    "are rule-on sensitivity only and must not replace unpruned lower bounds. "
                    "No multi-path APT coverage; residual generator–prompt co-adaptation risk remains.",
                )
                stats["rewritten"] += 1
        if t.startswith("LLM-Trace shows") or t.startswith("LLM-Trace provides") or t.startswith("面向 ISPEC") or t.startswith("Core finding"):
            if "Next:" in EN_CONC:
                set_text(p, EN_CONC)
                stats["rewritten"] += 1

    # Trim Table 20 rows: keep header + C_00,C_01,C_02,C_03,C_04,C_08 if present
    keep = {"Campaign", "C_00", "C_01", "C_02", "C_03", "C_04", "C_08"}
    for table in doc.tables:
        rows = table.rows
        if not rows:
            continue
        header = [c.text.strip() for c in rows[0].cells]
        if not header:
            continue
        if header[0] in {"Campaign", "战役"} or (len(header) > 1 and "Captain" in header[1]):
            # detect table20-like
            first_col = [rows[i].cells[0].text.strip() for i in range(min(len(rows), 12))]
            if any(x.startswith("C_0") for x in first_col[1:]):
                # delete rows not in keep from bottom
                for i in range(len(rows) - 1, 0, -1):
                    key = rows[i].cells[0].text.strip()
                    if key.startswith("C_") and key not in keep:
                        table._tbl.remove(rows[i]._tr)
                        stats["tables_trimmed"] += 1
                break

    force_body_11pt(doc)
    return stats


def dehydrate_zh(doc: Document) -> dict:
    stats = {"cleared": 0, "rewritten": 0, "tables_trimmed": 0}
    # 5.1
    in_51 = False
    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("5.1"):
            in_51 = True
            continue
        if in_51 and t.startswith("5.2"):
            in_51 = False
        if in_51 and t and ("RAG" in t or "检索" in t or "自然语言" in t):
            if "宏 ESR" not in t and "表1" in t or "RAG" in t:
                set_text(p, ZH_51)
                stats["rewritten"] += 1
                in_51 = "clear_rest"
                continue
        if in_51 == "clear_rest":
            if t.startswith("5.2") or t.startswith("表"):
                in_51 = False
            elif t and not t.startswith(("难度", "问句", "ESR", "easy", "medium", "hard")) and not re.match(r"^\d", t):
                # don't clear numeric table cells mirrored as paras
                if len(t) > 15:
                    clear_para(p)
                    stats["cleared"] += 1

    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("事实：") or t.startswith("Fact:"):
            clear_para(p)
            stats["cleared"] += 1
        elif t.startswith("注：") and ("不得" in t or "仓内" in t or "简化" in t) and len(t) > 80:
            if not t.startswith("注：表"):
                clear_para(p)
                stats["cleared"] += 1

    for p in doc.paragraphs:
        t = p.text.strip()
        if t.startswith("为避免多套 engine") or ("主结论数字" in t and "0.96" in t):
            if "全局基线声明" not in t:
                set_text(p, t.rstrip("。") + "。" + ZH_42_EXTRA)
                stats["rewritten"] += 1
        if "不得外推为对官方" in t and len(t) > 160:
            clear_para(p)
            stats["cleared"] += 1
        if t.startswith("逐战役解剖") or ("S_gain=" in t and "C_03" in t and len(t) > 180):
            set_text(
                p,
                "表20给出复现轨上的战役级增益与回归样例（S_gain 抬升 vs C_03 回落）；完整逐战役见附录表A3。"
                "主结论仍以表3聚合 F1=0.96 为准。",
            )
            stats["rewritten"] += 1
        if t.startswith("结果含义："):
            set_text(p, ZH_DISC)
            stats["rewritten"] += 1
        if t.startswith("面向 ISPEC") or t.startswith("核心发现："):
            set_text(p, ZH_CONC)
            stats["rewritten"] += 1
        if t.startswith("局限：") and len(t) > 200:
            set_text(
                p,
                "局限：主结果仍在合成应用层基准；真采 n=3；剪枝满分仅为 rule-on 敏感性，不得替换 unpruned 下界。"
                "不做多路径 APT 全覆盖；生成器–提示共适应风险仍在。",
            )
            stats["rewritten"] += 1

    keep = {"C_00", "C_01", "C_02", "C_03", "C_04", "C_08"}
    for table in doc.tables:
        rows = table.rows
        if len(rows) < 3:
            continue
        first_col = [rows[i].cells[0].text.strip() for i in range(min(len(rows), 15))]
        if any(x in keep for x in first_col[1:]):
            for i in range(len(rows) - 1, 0, -1):
                key = rows[i].cells[0].text.strip()
                if key.startswith("C_") and key not in keep:
                    table._tbl.remove(rows[i]._tr)
                    stats["tables_trimmed"] += 1
            stats["tables_trimmed"] += 0
            break

    force_body_11pt(doc)
    return stats


def main():
    shutil.copy2(SRC_EN, OUT_EN)
    shutil.copy2(SRC_ZH, OUT_ZH)

    doc_en = Document(str(OUT_EN))
    s_en = dehydrate_en(doc_en)
    doc_en.save(str(OUT_EN))

    doc_zh = Document(str(OUT_ZH))
    s_zh = dehydrate_zh(doc_zh)
    doc_zh.save(str(OUT_ZH))

    print("WROTE", OUT_EN, s_en)
    print("WROTE", OUT_ZH, s_zh)


if __name__ == "__main__":
    main()
