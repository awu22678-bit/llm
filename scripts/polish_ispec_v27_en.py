# -*- coding: utf-8 -*-
"""v27 polish: fix residual CN + critical MT + P1-P7; zero deletion."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "LLM_Trace_ISPEC2026_Paper_v27_EN.docx"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
CN = re.compile(r"[\u4e00-\u9fff]")

# exact full-paragraph replacements (ZH residual + front-matter / key MT fixes)
EXACT: dict[str, str] = {
    "攻击者能力：可在已授权终端执行 LotL 操作，经堡垒机横向移动并访问敏感数据库；并可制造与合规操作同形的并发会话/代理旁路，抬高出处图咽喉度数。[9]":
        "Adversary capabilities: the attacker can execute Living-off-the-Land (LotL) actions on authorized endpoints, move laterally via bastion hosts, and access sensitive databases; they may also create concurrent-session/proxy bypasses that mimic benign compliance operations and inflate hub degree in the provenance graph [9].",
    "目标：日志编译后得到实体集 V 与事件序列，构成出处图 G=(V,E)，|V|≈10^3/战役。实体为账号、主机、会话与命令事件；不建模工号/姓名等自然人身份。告警节点 a∈V 由规则或 UEBA 触发。给定 a，在 G 上恢复攻击边子集 E_attack ⊆ E，使 v_start→a 路径可解释且 FP 最小。":
        "Objective: after log compilation we obtain entity set V and an event sequence forming provenance graph G=(V,E) with |V|≈10^3 per campaign. Entities are accounts, hosts, sessions, and command events; we do not model natural-person identifiers (employee ID/name). Alert node a∈V is raised by rules or UEBA. Given a, recover attack-edge subset E_attack ⊆ E so that the path v_start→a is explainable with minimal FP.",
    "3.2  意图捕获与 RAG 合规注入":
        "3.2  Intent Capture and RAG Compliance Injection",
    "LLM 后端（主实验）：DeepSeek API，模型 deepseek-v4-flash（非思考模式，temperature=0.0 贪婪解码）。deepseek-chat 为兼容别名，路由至 V4-Flash。剪枝语义阈值 τ=0.85；批处理 batch≤20；I_causal 时间窗 Δt≤3600 s。主实验语义分写入 4.3/llm_trace_cache.json（真实 API 调用）；DRY_RUN=false 为论文数字来源；DRY_RUN=true 仅用于断网调试。":
        "LLM backend (main experiments): DeepSeek API, model deepseek-v4-flash (non-thinking mode, temperature=0.0 greedy decoding). deepseek-chat is a compatibility alias routed to V4-Flash. Semantic pruning threshold τ=0.85; batch size ≤20; I_causal time window Δt≤3600 s. Main-experiment semantic scores are written to 4.3/llm_trace_cache.json (real API calls); DRY_RUN=false is the source of paper numbers; DRY_RUN=true is for offline debugging only.",
    "LLM-Trace: Security semantic compilation and provenance graph pruning for zero-trust terminal compliance auditing":
        "LLM-Trace: Single-Path Semantic Attribution on Application-Layer Provenance Graphs for Zero-Trust Tier-2/3 Compliance Auditing",
    "——Semantic counterfactuals, chain head perturbations and lower bounds of true mining at the same level":
        "—Semantic Score Counterfactuals, Chain-Start Perturbations, and Same-Layer Real-Capture Lower Bounds",
    "(Internal Chinese working draft; please use anonymous English draft LLM_Trace_ISPEC2026_Paper_v22_EN.docx for official submission to ISPEC 2026)":
        "Anonymous submission — ISPEC 2026 (Information Security Practice and Experience)",
    "summary": "Abstract",
    "Keywords: zero trust; compliance audit; Text-to-SPL; provenance map; large language model":
        "Keywords: Zero Trust · compliance auditing · provenance graph · single-path semantic attribution · large language model",
}

# Chinese abstract → proper English (full replace when matched loosely via startswith key)
ABSTRACT_ZH_PREFIX = "零信任落地后"
ABSTRACT_EN = (
    "After Zero Trust deployment, Tier-2/3 audits often yield oversized provenance subgraphs "
    "with many false-positive edges that are hard to review. We study explainable attack-edge "
    "path attribution under hub noise at account/session granularity (no natural-person mapping) "
    "and propose LLM-Trace: RAG-assisted cross-source retrieval, LLM semantic scoring on "
    "reverse-closure candidates, and MLE single-path extraction. On a synthetic application-layer "
    "benchmark under a fair same-graph single-path protocol, LLM-Trace reaches primary F1=0.96 "
    "(+4pp over an in-repo simplified single-path control; not a reproduction of official "
    "WATSON/Captain binaries). Offline semantic-score counterfactuals drop F1 to 0.90/0.88 under "
    "constant/shuffled scores; topology-only single-path already reaches ~0.90–0.92 under the "
    "same protocol, so LLM scores supply a measured increment rather than replacing the "
    "single-path constraint. Automatic chain-start inference can fully fail under ultra-deep "
    "benign noise; a syscall slice marks an out-of-scope domain; a same-layer real-capture pilot "
    "(n=3) reports unpruned e2e F1≈0–0.5 as the main-text lower bound (pruned=1.0 is rule-on "
    "sensitivity only). We position this as Practice and Experience: a reproducible evaluation "
    "protocol and deployment-sensitivity evidence package, not an SOTA claim."
)

# ordered substring replacements (apply to every paragraph)
SUBS: list[tuple[str, str]] = [
    ("true mining", "real-capture"),
    ("True mining", "Real-capture"),
    ("true sampling", "real-capture"),
    ("Real sampling", "Real-capture"),
    ("chain head", "chain-start"),
    ("Chain head", "Chain-start"),
    ("head of the chain", "chain-start"),
    ("battles", "campaigns"),
    ("Battles", "Campaigns"),
    ("provenance map", "provenance graph"),
    ("liability evidence", "attribution evidence"),
    ("Captain-SinglePath-Rule", "L2-SP-Rule"),
    ("Captain-SinglePath-Inferred", "L2-SP-Inferred"),
    ("Captain-SinglePath", "L2-SP"),
    ("Captain SinglePath", "L2-SP"),
    ("simplified Captain", "simplified reverse-closure foil"),
    ("in-repo Captain", "in-repo L2-SP"),
    ("WATSON (simplified)", "Session-window foil"),
    ("SIEM (simplified)", "Alert-only foil"),
    ("Captain closure", "Reverse-closure foil"),
    ("Captain 闭包", "reverse-closure"),
    (" → Captain 闭包 → ", " → reverse-closure → "),
    ("→ Captain closure →", "→ reverse-closure →"),
    ("and Captain closure", "and reverse-closure"),
    ("with Captain closure", "with reverse-closure"),
    ("Blinded Captain single-path", "Blinded L2-SP"),
    ("blinded Captain", "blinded L2-SP"),
    ("Blinded after Captain", "Blinded L2-SP"),
]


def para_text(p: ET.Element) -> str:
    return "".join(t.text or "" for t in p.iter(W + "t"))


def set_para_text(p: ET.Element, text: str) -> None:
    ts = list(p.iter(W + "t"))
    if not ts:
        r = ET.SubElement(p, W + "r")
        t = ET.SubElement(r, W + "t")
        t.text = text
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        return
    ts[0].text = text
    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in ts[1:]:
        t.text = ""


def polish_text(tx: str) -> str:
    if tx.startswith(ABSTRACT_ZH_PREFIX) or (
        "Tier-2/3" in tx and "过大的出处子图" in tx
    ):
        return ABSTRACT_EN
    # also replace if EN abstract is still the bad MT of Chinese abstract start
    if tx.startswith("After zero trust was implemented") and "provenance subgraphs" in tx.lower():
        return ABSTRACT_EN
    if tx in EXACT:
        return EXACT[tx]
    out = tx
    for a, b in SUBS:
        out = out.replace(a, b)
    # Table 17 / pilot: force unpruned as main-text bound wording if caption
    if re.search(r"Table\s*17|same-layer real-capture pilot", out, re.I):
        if "unpruned" in out.lower() and "main-text" not in out.lower():
            out = out.rstrip(".") + ". Main-text external bound: unpruned e2e; pruned is sensitivity only."
    return out


def main() -> None:
    tmp = OUT.with_suffix(".polish.tmp.docx")
    with zipfile.ZipFile(OUT, "r") as zin:
        xml = zin.read("word/document.xml")
        root = ET.fromstring(xml)
        n_change = 0
        for p in root.iter(W + "p"):
            tx = para_text(p)
            if not tx.strip():
                continue
            new = polish_text(tx)
            if new != tx:
                set_para_text(p, new)
                n_change += 1
        new_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = new_xml if item.filename == "word/document.xml" else zin.read(item.filename)
                zout.writestr(item, data)
    tmp.replace(OUT)

    root = ET.fromstring(zipfile.ZipFile(OUT).read("word/document.xml"))
    left = [para_text(p) for p in root.iter(W + "p") if CN.search(para_text(p))]
    media = [n for n in zipfile.ZipFile(OUT).namelist() if n.startswith("word/media/")]
    paras = [para_text(p) for p in root.iter(W + "p") if para_text(p).strip()]
    print("changed_paras", n_change)
    print("residual_cn", len(left))
    for x in left:
        print("CN:", x[:120])
    print("media", len(media), "paras", len(paras))
    print("TITLE:", paras[0][:120] if paras else None)
    print("P1:", paras[1][:120] if len(paras) > 1 else None)
    print("P2:", paras[2][:120] if len(paras) > 2 else None)
    print("ABS:", next((p[:160] for p in paras if p.startswith("After Zero Trust")), None))


if __name__ == "__main__":
    main()
