# -*- coding: utf-8 -*-
"""将三稿对比审稿报告写入 LLM_Trace_写作大纲与修改计划.docx"""
from __future__ import annotations

import os
from datetime import date

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_写作大纲与修改计划.docx")


def H(doc, text, level=1):
    return doc.add_heading(text, level=level)


def P(doc, text, bold=False):
    r = doc.add_paragraph()
    run = r.add_run(text)
    run.font.size = Pt(10.5)
    run.bold = bold


def build():
    if os.path.isfile(OUT):
        doc = Document(OUT)
        # 删除旧审稿章节（若存在）
        to_remove = []
        in_review = False
        for i, p in enumerate(doc.paragraphs):
            t = p.text.strip()
            if t.startswith("八、三稿对比诊断"):
                in_review = True
            if in_review:
                to_remove.append(p)
        for p in reversed(to_remove):
            el = p._element
            el.getparent().remove(el)
    else:
        doc = Document()
        sec = doc.sections[0]
        sec.left_margin = sec.right_margin = Cm(2.5)
        t = doc.add_paragraph()
        t.alignment = WD_ALIGN_PARAGRAPH.CENTER
        tr = t.add_run("LLM-Trace 论文写作大纲与修改总计划")
        tr.bold = True
        tr.font.size = Pt(16)
        P(doc, f"更新日期：{date.today().isoformat()}　|　投稿：EI 检索国际会议")

    P(doc, "")
    H(doc, "八、三稿对比诊断：为何图表多、正文少", 1)

    P(
        doc,
        "对比对象：LLM_Trace_EI_Conference_Paper_v2.docx（初稿）、v3.docx（数字刷新稿）、"
        "LLM_Trace_EI_Full_Paper_15p.docx（扩页稿）。统计口径：正文段落字符数不含表格单元格；"
        "图表数为 docx 内嵌图片与表格对象计数。",
    )
    P(
        doc,
        "v2/v3：正文约 2250–2310 字，图 4、表 4，合计可视对象占版面约 60–70%，"
        "实质性论证段落仅 8 段、平均 220 字/段。引言 1 段、无独立相关工作节、"
        "方法 1 段、实验设置 1 段；§4 各子节多为「图/表标题 + CSV 粘贴 + 1–2 句解读」。"
        "读者打开文档首先看到的是 results_431.csv 等原始列名，而非论文叙事。",
    )
    P(
        doc,
        "15p 稿：正文约 7060 字、图 10、表 7，表面页数达标，但正文/表格字符比约 3:1，"
        "且大量文字是摘要式重复罗列数字（表1 与正文 §5.2 完全同构）。"
        "10 张图中 fig_baseline_prf 与 4.3 节 Fig_4_3_1、fig08_latency_stack 与表5、"
        "fig_cost_tradeoff 与 results_431 Time_ms 存在信息重复；"
        "7 张表中有 4 张为仓库 CSV 全列直贴，无论文级裁剪与合并。",
    )
    P(
        doc,
        "根因归纳（按严重程度）："
        "（1）写作流程倒置：先跑实验、出图、贴 CSV，再套模板填空，未按「主张→证据→解释」写段落；"
        "（2）自动化脚本 build_ei_conference_paper.py / build_ei_paper_skill.py 将「图表嵌入」等同于「结果章节」，"
        "缺少从 CSV 到论述的二次加工层；"
        "（3）10–15 页硬性扩页时，通过堆叠图/表凑版面，而非扩展方法推导、案例走查、失败分析与相关工作；"
        "（4）v2→v3 仅做字符串替换（延迟、Token），未增删论证结构，说明修订停留在数据层。",
    )
    P(
        doc,
        "表现症状：引言 Move 标签（【Move 1·Stakes】）外露，像写作提纲而非定稿；"
        "相关工作 4 句带过；方法无算法伪代码、无 prompt 结构、无复杂度讨论；"
        "实验节标题虽为 claim-first，但段内仍重复表内数字，缺「机制解释」与「反例」；"
        "讨论节重复摘要已说过的边界声明，未回答审稿人必问：单路径 vs 全闭包时 F1 是否仍有意义、"
        "chain_start oracle 对 F1=0.96 贡献多少。",
    )

    H(doc, "九、审稿报告（投稿目标：EI 检索国际会议）", 1)
    H(doc, "Part 1  The Review Report", 2)

    H(doc, "Summary", 3)
    P(
        doc,
        "本文提出 LLM-Trace：在零信任合规审计场景下，以 RAG+Text-to-SPL 编译异构日志查询，"
        "并在 Captain 式告警反向子图上用 LLM 语义评分提取 MLE 单路径，"
        "在合成基准（20 战役、ρ=3000）上报告攻击边 F1=0.96，相对仓内简化 Captain 闭包基线 F1=0.059，"
        "核心主张是闭包 FP 压缩与可执行审计工作流，而非超越 NDSS 原系统。",
    )

    H(doc, "Strengths", 3)
    P(
        doc,
        "（1）任务边界披露相对诚实：明确指出 Captain 全闭包与 MLE 单路径的输出不对称、"
        "基线为范式级简化实现，并区分 results_431 主表 F1=0.96 与 RAG 消融 0.94/0.92 的不同配置——"
        "这在本科生/硕士生初稿中少见，可降低被指控「数字造假」的风险。",
    )
    P(
        doc,
        "（2）三级消融（results_three_level_ablation.csv）直接支撑「I_causal 不升 F1、MLE 单路径升 F1」"
        "这一可检验主张，对理解咽喉节点 FP 爆炸后的剪枝机制有参考价值。",
    )
    P(
        doc,
        "（3）工程可复现性较好：延迟 P95（n=10）、Token 埋点、multiseed、DARPA 切片试点均有 CSV 溯源，"
        "适合作为安全语义编译原型的技术报告或 workshop 稿，而非当前薄正文形态下的完整会议论文。",
    )

    H(doc, "Weaknesses (Critical)", 3)
    P(
        doc,
        "（W1）正文实质性过薄，图表堆叠掩盖论证缺口。v2/v3 全文可读论述不足 2500 字，"
        "15p 稿中约 40% 正文字符为「来源 results_xxx.csv」式标注与数字复述。"
        "§4 未对 SIEM F1=0、WATSON FP 触顶 50k 等异常基线行为做机制解释，"
        "也未说明为何这些基线仍构成「公平对照」而非「稻草人」。"
        "审稿人感受：实验仓库直接打印成 PDF，而非论文。",
    )
    P(
        doc,
        "（W2）核心对比存在任务不对等，主结论外推风险高。Captain-simplified 输出全闭包边集（FP=3168），"
        "LLM-Trace 输出约 5 边/战役的单路径；在 macro 攻击边 F1 上比较，"
        "Recall 优势部分来自「只输出一条路径」而非「更准地识别攻击边」。"
        "虽文中有披露，但摘要与标题仍用 F1=0.96 作为 headline，"
        "缺少 chain_start oracle 敏感性实验（文中标注为规划），"
        "无法量化「已知链起点」对 MLE 路径选择的贡献上界。",
    )
    P(
        doc,
        "（W3）外部效度不足且与主结论张力大。主实验完全依赖合成 ZTA（SEED=42，20 战役）；"
        "DARPA schema 切片试点 F1_LLM≈0.057（results_darpa_tc_pilot.csv），"
        "与主表 0.96 相差一个数量级，目前仅一句「非主结论」带过，"
        "未分析失败原因（字段对齐、chain_start、ρ 差异）。"
        "对 EI 会议而言，单一合成数据集上的高 F1 难以支撑「零信任终端合规审计」的泛化主张。",
    )
    P(
        doc,
        "（W4）贡献点与实验覆盖不一致。引言声称 Text-to-SPL ESR=100%（500 问句），"
        "但 v2/v3 正文无 §4.x 展开，15p 稿 §5.1 仅 2 句；"
        "RAG 在主集 0.94 vs 0.92 几乎无差，却占用独立小节与 2 表 1 图——"
        "篇幅分配与证据强度不匹配。",
    )
    P(
        doc,
        "（W5）表述与结构问题（修订期内可修，但当前形态像未定稿）。"
        "v2/v3 无相关工作节；15p 稿保留【Move n】标签；图编号跳跃（正文提图8、图10 缺图9 顺序混乱）；"
        "表6 在 §5.6 与 §5.7 各出现一次语义（Token 表 vs DARPA 表）易混淆。",
    )

    H(doc, "Rating", 3)
    P(
        doc,
        "预估评分：4/10（Weak Reject / Major Revision）。"
        "依据：有可复现数字与诚实的基线声明，但正文未达到 EI 会议论文应有的论证密度，"
        "且核心 F1 对比在任务不对等条件下仍被作为主要卖点；"
        "外部验证薄弱。若将图表减半、正文扩写至方法+案例+oracle 实验，可提升至 5–6 分边界。",
    )

    H(doc, "Part 2  Strategic Advice", 2)

    H(doc, "问题根源", 3)
    P(
        doc,
        "W1 源于写作范式错误：把「有实验结果」等同于「有论文」，脚本优先嵌入 assets 而非构建论证链。"
        "W2 是实验设计层面的结构性问题：用边集 F1 评价单路径输出，指标与任务天然错位；"
        "表述上虽披露，但叙事仍引导读者把 0.96 读成「检测器 SOTA」。"
        "W3 是数据覆盖先天不足，非润色能完全弥补。"
        "W4 是章节规划未按贡献权重分配篇幅。"
        "W5 是纯表述/排版问题，与科学贡献无关。",
    )

    H(doc, "可救性判断", 3)
    P(
        doc,
        "修订期内可解决：W1（重写正文、删冗余图表、合并重复表图）、W4（压缩 RAG 主集至 1 段，"
        "扩展 Text-to-SPL 与案例走查）、W5（去 Move 标签、统一图序、补相关工作）。",
    )
    P(
        doc,
        "部分可缓解：W2——补 chain_start oracle 敏感性（GT 链首 vs BFS 叶节点启发式 vs 随机起点）"
        "3 条件 × 5 战役即可；另增「分析师审阅时间」或「FP 边数」作为主指标，"
        "F1 降为辅助指标，可显著降低攻击面。",
    )
    P(
        doc,
        "难以在短周期内彻底解决：W3——需真实企业日志或官方 DARPA TC 全量切片 + 字段映射文档；"
        "若仅保留合成数据，应将论文定位收缩为「受控基准上的剪枝机制消融」，"
        "避免「零信任终端合规审计」过宽 claim。",
    )

    H(doc, "行动指南（写入下一版 v4 的具体任务）", 3)
    P(
        doc,
        "篇幅配比目标（10–15 页）：图 ≤6、表 ≤4；正文 ≥12000 汉字（不含表内文字）。"
        "每张图必须对应一段「主张→图证→机制→局限」四句式解读，禁止只写「见图X」。",
    )
    P(
        doc,
        "必删/合并：删除与表1 同数据的第二张 PRF 柱状图；合并表5+表6 为一张「成本与拓扑」表；"
        "DARPA  pilot 改为讨论段 1 段 + 小表，不占独立 §4.5；multiseed 热力图若无新论点则删。",
    )
    P(
        doc,
        "必写扩写段：① 引言扩至 3 段（背景 / 缺口 / 贡献），删除 Move 标签；"
        "② 相关工作独立 1 页，按「出处图追溯 / 行为抽象 / LLM 安全」三条线对比假设差异；"
        "③ 方法增至 2 页：算法 1（Text-to-SPL 校验）、算法 2（MLE 剪枝）、prompt 要点、复杂度；"
        "④ C_08 案例 1 页 walkthrough（告警→闭包 161 边→剪枝 5 边，配 fig_4442）；"
        "⑤ 实验解读：解释 WATSON FP=50k 触顶机制、Captain Recall=1 的原因。",
    )
    P(
        doc,
        "必补实验（P1）：chain_start oracle 敏感性表；主指标改为 edges_before/after 与 FP 为主、F1 为辅；"
        "报告「无 oracle 时 F1 下限」。",
    )
    P(
        doc,
        "Rebuttal 预设句：「本文比较的是同图同 GT 下闭包 FP 的可审阅性，非 NDSS 系统复现；"
        "F1=0.96 在单路径输出设定下成立，已补充 oracle 消融。」",
    )

    H(doc, "十、三稿选用建议", 1)
    P(doc, "不以任一现稿直接投稿。", bold=True)
    P(
        doc,
        "v2/v3：适合作「图表骨架 + 数字索引」，正文需从零扩写。v3 优于 v2（P95/Token 已更新）。",
    )
    P(
        doc,
        "15p 稿：适合作「边界声明 + 图表清单 + claim-first 标题」模板，"
        "但须删 40% 图表、去掉 Move 标签、将 CSV 直贴改为论文表（仅保留 P/R/F1/FP/FN 等列）。",
    )
    P(
        doc,
        "推荐路径：以 v3 结构为骨、15p 的边界声明与 Takeaway 风格为肉，"
        "按本节行动指南生成 LLM_Trace_EI_Conference_Paper_v4.docx；"
        "母版仍以本文档为唯一写作计划。",
    )

    P(doc, f"\n审稿报告写入日期：{date.today().isoformat()}")
    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
