# -*- coding: utf-8 -*-
import csv
import os
from datetime import date

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "LLM_Trace_Local_Qwen_Validation_Report.docx")


def _read_csv(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _table(doc, headers, rows):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        t.rows[0].cells[j].text = str(h)
    for i, row in enumerate(rows, 1):
        for j, h in enumerate(headers):
            t.rows[i].cells[j].text = str(row.get(h, ""))
    doc.add_paragraph()


def build():
    spot = _read_csv(os.path.join(ROOT, "4.3", "results_local_qwen_spot_check.csv"))
    macro = _read_csv(os.path.join(ROOT, "4.3", "results_local_qwen_macro_431.csv"))[0]
    all_rows = _read_csv(os.path.join(ROOT, "4.3", "results_local_qwen_per_campaign.csv"))

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2.5)
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("LLM-Trace 本地部署验证报告（Qwen2.5-7B-Instruct-AWQ）")
    r.bold = True
    r.font.size = Pt(16)
    p = doc.add_paragraph(f"生成日期：{date.today().isoformat()}；独立报告，未并入 v16 正文。")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("1  实验计划", level=1)
    doc.add_paragraph(
        "目标：验证本地 vLLM 部署（Qwen2.5-7B-Instruct-AWQ，max-model-len=8192）"
        "相对 API 基线（results_431.csv / results_per_campaign_f1_431.csv）的 F1 与延迟。"
    )
    doc.add_paragraph("步骤：① vLLM 同机启动；② GT 链首、ρ=3000、20 战役全跑；③ 抽检 C_01/C_05/C_08（ΔF1≤1pp）；④ macro F1 对照 0.96（Δ≤2pp）。")

    doc.add_heading("2  部署配置", level=1)
    _table(doc, ["项", "值"], [
        {"项": "模型路径", "值": r"E:\models\Qwen2.5-7B-Instruct-AWQ"},
        {"项": "推理后端", "值": macro.get("Backend", "")},
        {"项": "API 地址", "值": macro.get("LLM_BASE_URL", "")},
        {"项": "max-model-len", "值": "8192"},
        {"项": "gpu-memory-utilization", "值": "0.85"},
        {"项": "语义缓存", "值": macro.get("Cache_File", "")},
        {"项": "API 基线", "值": "4.3/results_431.csv（macro F1=0.96）"},
    ])

    doc.add_heading("3  抽检结果（C_01 / C_05 / C_08）", level=1)
    _table(doc, list(spot[0].keys()), spot)

    doc.add_heading("4  20 战役 macro 对比", level=1)
    _table(doc, list(macro.keys()), [macro])

    doc.add_heading("5  逐战役 F1（本地）", level=1)
    _table(doc, list(all_rows[0].keys()), all_rows)

    doc.add_heading("6  结论", level=1)
    spot_ok = all(r.get("Pass_1pp") in ("True", "true", True) for r in spot)
    macro_ok = macro.get("Pass_2pp") in ("True", "true", True)
    delta = float(macro.get("Delta_Macro_F1", 99))
    if spot_ok and macro_ok:
        verdict = "本地 Qwen AWQ 与 API 基线 F1 接近，可写入论文 §5.6 作为部署延迟对照。"
    elif abs(delta) <= 0.02:
        verdict = "macro 可接受，但抽检战役需复核；论文主表仍用 API，本地仅报延迟。"
    else:
        verdict = "F1 偏差 >2pp：论文主表保留 API 结果，本地仅作延迟实验或换模型重测。"
    doc.add_paragraph(verdict)
    doc.add_paragraph(
        f"20 战役总墙钟 {macro.get('Total_Wall_ms_20')} ms，"
        f"均摊 {macro.get('Avg_Wall_ms_per_campaign')} ms/战役。"
    )

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
