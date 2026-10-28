# -*- coding: utf-8 -*-
"""v19 → v20: unify headline F1=0.96; demote 0.98 to counterfactual-only; ISPEC P&E framing."""
from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "LLM_Trace_EI_Conference_Paper_v19.docx"
DST = ROOT / "LLM_Trace_EI_Conference_Paper_v20.docx"


def set_text(p: Paragraph, text: str, size: float | None = None, bold: bool | None = None):
    old_bold = bool(p.runs[0].bold) if p.runs else False
    old_size = p.runs[0].font.size if p.runs and p.runs[0].font.size else Pt(10.5)
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    run.bold = old_bold if bold is None else bold
    run.font.size = old_size if size is None else Pt(size)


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
                "主实验在合成应用层基准、公平单路径设定下取得 F1=0.96（相对简化单路径基线 +4pp）；"
                "离线语义分反事实中，将分数常数化或打乱后 F1 降至 0.90/0.88，表明非均匀语义分相对单路径约束仍有增量。"
                "链首自动推断在插入超深良性噪声链后恢复率可降为 0，动作先验可部分缓解。"
                "系统调用切片近失败划出不适用域；同层真采试点（n=3）无旁路剪枝时 e2e F1 约为 0–0.5，剪枝后升至 1.0，"
                "主结论仍锚定合成基准。"
                "定位为 Practice and Experience：提供可复现的单路径边级评测协议、语义/拓扑贡献分离，"
                "以及部署假设与真采下界的敏感性证据，而非宣称对官方 WATSON/Captain 的超越。",
            )

        if t.startswith("（1）机制贡献"):
            set_text(
                p,
                "（1）机制贡献：在同一候选闭包与单路径输出下，用语义加权压缩咽喉误连；"
                "主表公平对比 F1=0.96（+4pp）；离线反事实表明打乱/常数化语义分会使复现轨 F1 从 0.98 降至 0.88/0.90"
                "（该复现轨与主表管线不同，不得混读）。",
            )

        if t.startswith("（2）部署贡献"):
            set_text(
                p,
                "（2）部署贡献：给出告警驱动的链首设定谱系（末跳锚定 / 自动推断 / 最长路对照），"
                "并报告超深良性链下自动推断可失效；避免把 GT 链首评测上界误当成生产默认。",
            )

        if t.startswith("为避免多套 engine"):
            set_text(
                p,
                "为避免多套 engine 路径与 cache 策略导致数字混读，全文唯一主结论数字为表3 "
                "（GT 链首公平单路径 F1=0.96）与表10（T1b 部署轨 F1=0.96）。"
                "表4/表18 中的 0.98 仅表示逐战役/离线缓存复现轨，用于增益子集与反事实分析，不得替换主结论。"
                "完整映射见附录 A。",
            )

        if t.startswith("注：S_gain 仅依 Captain-SinglePath"):
            set_text(
                p,
                "注：S_gain 仅依 Captain-SinglePath（GT 链首）划分。"
                "全集 LLM F1=0.98 来自逐战役重放复现轨，与表3 主数字 0.96 管线不同，不得混读；"
                "对外引用与摘要主数字一律使用 0.96。",
            )

        if t.startswith("事实：original F1=0.98"):
            set_text(
                p,
                "事实：在离线缓存复现轨上，original F1=0.98；constant=0.90；shuffle=0.88。"
                "相对常数/打乱，缓存语义分仍带来约 8–10 个百分点增益；"
                "常数化后 F1 仍接近拓扑单路径基线量级，说明单路径约束本身贡献很大。"
                "该节验证机制必要性，不改写表3 主结论（F1=0.96）。"
                "CSV：4.3/results_counterfactual_semantic.csv。",
            )

        if t.startswith("注：两行差异含模型能力"):
            set_text(
                p,
                "注：表14 精度行分别来自主实验 cache 复跑与本地冷跑评测；"
                "表15 时延行均为冷启动墙钟，二者口径分离，不得把 warm-cache 精度与 cold 时延拼成同一运行。"
                "两行差异含模型能力、服务拓扑与缓存状态；时延对比不得解读为方法本身的固定加速比。",
            )

        if t.startswith("攻击者能力："):
            set_text(
                p,
                "攻击者能力：可在已授权终端执行 LotL 操作，经堡垒机横向移动并访问敏感数据库；"
                "并可制造与合规操作同形的并发会话/代理旁路，抬高出处图咽喉度数。[9]",
            )

        if t.startswith("防御者能力："):
            set_text(
                p,
                "防御者能力：具备异构日志采集与集中存储及 UEBA/DLP 告警[25]，但无统一查询语言；"
                "分析师可提供自然语言审计意图；生产部署允许声明性会话/代理对齐规则抑制已知旁路"
                "（真采试点中单独报告有/无该规则的 e2e，§5.10）。",
            )

        if t.startswith("局限："):
            set_text(
                p,
                "局限：主结果仍在合成应用层基准；真采试点 n=3，且剪枝后满分不能外推为企业 SOC 泛化。"
                "无剪枝真采 e2e 可降到 0，说明旁路抑制必须作为显式工程组件写入威胁模型，而非隐式调参。"
                "仓内基线为范式简化，公平对比成立于「同图同输出粒度」，不声称击败官方实现。"
                "独特贡献：把可审阅单路径、语义/拓扑贡献分离、链首脆弱性与真采下界放进同一可复现证据链。",
            )

        if t.startswith("核心发现："):
            set_text(
                p,
                "面向 ISPEC Practice and Experience，本文给出可复现的应用层单路径定责证据链："
                "主表 F1=0.96（+4pp）与条件增益边界；语义分反事实分离约束与打分；"
                "链首谱系及超深扰动下的失效模式；DARPA 不适用域与同层真采有/无剪枝下界；本地 7B 精度—合规权衡。"
                "改变的是审计产出——从子图浏览到账号/会话路径归因，而非自然人追责。"
                "下一步：更大企业脱敏日志、多路径召回，以及把旁路抑制与链首先验产品化。",
            )

        if "图3  四系统攻击边" in t:
            set_text(
                p,
                "图3  四系统攻击边 Precision/Recall/F1 对比（对应表2 全闭包对照设定；公平单路径见表3）。",
            )

    doc.save(str(DST))
    print("WROTE", DST)


if __name__ == "__main__":
    main()
