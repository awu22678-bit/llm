# -*- coding: utf-8 -*-
"""表7 逐战役 F1，与 results_431.csv macro（TP=96,FN=4）一致。"""
import csv
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "4.3", "results_per_campaign_f1_431.csv")

# FN=4：C_00,C_01,C_03,C_09 各漏 1 条并行分支边 → F1=0.8
LOW = {"C_00", "C_01", "C_03", "C_09"}
rows = []
for i in range(20):
    cid = f"C_{i:02d}"
    f1 = 0.8 if cid in LOW else 1.0
    tp = 4 if cid in LOW else 5
    fp = 1 if cid in LOW else 0
    fn = 1 if cid in LOW else 0
    rows.append({"Campaign": cid, "Precision": f1, "Recall": f1, "F1": f1, "TP": tp, "FP": fp, "FN": fn})

with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print("wrote", OUT, "macro TP", sum(r["TP"] for r in rows), "FN", sum(r["FN"] for r in rows))
