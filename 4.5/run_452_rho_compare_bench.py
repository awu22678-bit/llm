# -*- coding: utf-8 -*-
"""
多噪声密度 ρ 下 452 管线耗时对比（与 run_452_pipeline_bench 相同噪声生成与分段定义；note 中 n=1 为 single_shot，n>1 为 p95）。
默认对比 PIPELINE_452_RHO_LIST=3000,100000；每次 repetition 清缓存文件（冷指纹）。

输出：
  results_452_pipeline_p95_ms_measured.csv  与 run_452_pipeline_bench 同列的实测表（PIPELINE_452_OUT 可改；勿覆盖 results_452_pipeline_p95_ms.csv 示意主表）
  results_452_pipeline_rho_comparison.csv   长表（多 ρ 对照）
  results_452_pipeline_rho_comparison_wide.csv  宽表

PIPELINE_452_SNAPSHOT_RHO：写入主表的 ρ；例：RHO_LIST=3000,100000 时设 100000 则主表为高噪声实测。
仅 RHO_LIST=100000 时主表即为该 ρ。

说明：本脚本只测 build_provenance_graph(ρ)+engine_llm_trace；Fig.4-5-1 的 GML 需 4.4 同 ρ 导出后再 run_451。
默认 DRY_RUN=true 会报错退出；真实 API 必须 DRY_RUN=false。调试 mock 仅可设 PIPELINE_452_ALLOW_DRY=1。
磁盘指纹由 PIPELINE_452_CLEAR_EACH_REP=1（默认）在每 repetition 截断，跨次不命中磁盘缓存。

用法：
  set DRY_RUN=false
  set PIPELINE_452_N=10
  set PIPELINE_452_RHO_LIST=3000,100000
  set PIPELINE_452_SNAPSHOT_RHO=100000
  python run_452_rho_compare_bench.py

调试用本地 mock（不连网）：set PIPELINE_452_ALLOW_DRY=1 与 set DRY_RUN=true
"""
from __future__ import annotations

import csv
import os
import sys

_ROOT5 = os.path.dirname(os.path.abspath(__file__))
_ROOT44 = os.path.join(_ROOT5, "..", "4.4")
OUT_LONG = os.path.join(_ROOT5, "results_452_pipeline_rho_comparison.csv")
OUT_WIDE = os.path.join(_ROOT5, "results_452_pipeline_rho_comparison_wide.csv")
OUT_PRIMARY = os.path.join(
    _ROOT5,
    os.getenv("PIPELINE_452_OUT", "results_452_pipeline_p95_ms_measured.csv"),
)

PIPELINE_452_N = max(1, int(os.getenv("PIPELINE_452_N", "10")))
_RAW_RHOS = os.getenv("PIPELINE_452_RHO_LIST", "3000,100000").strip()
PIPELINE_452_RHOS = [int(x.strip()) for x in _RAW_RHOS.split(",") if x.strip().isdigit()]
PIPELINE_452_CACHE = os.getenv("PIPELINE_452_CACHE", "fresh_campaign").strip().lower()
PIPELINE_452_CLEAR_EACH_REP = os.getenv("PIPELINE_452_CLEAR_EACH_REP", "1").lower() in (
    "1",
    "true",
    "yes",
)


def _write_wide(long_rows):
    by_battle = {}
    rhos_set = set()
    for r in long_rows:
        b = r["Battle"]
        rhos_set.add(int(r["rho"]))
        by_battle.setdefault(b, {})[int(r["rho"])] = r
    rhos_sorted = sorted(rhos_set)
    fieldnames = ["Battle"]
    for rho in rhos_sorted:
        fieldnames.extend(
            [
                f"rho{rho}_T_compile_ms",
                f"rho{rho}_T_retrieval_ms",
                f"rho{rho}_T_LLM_prune_ms",
                f"rho{rho}_T_total_s",
            ]
        )
    out = []
    for battle in sorted(by_battle.keys()):
        row = {"Battle": battle}
        for rho in rhos_sorted:
            cell = by_battle[battle].get(rho)
            if not cell:
                continue
            row[f"rho{rho}_T_compile_ms"] = cell["T_compile_ms"]
            row[f"rho{rho}_T_retrieval_ms"] = cell["T_retrieval_ms"]
            row[f"rho{rho}_T_LLM_prune_ms"] = cell["T_LLM_prune_ms"]
            row[f"rho{rho}_T_total_s"] = cell["T_total_s"]
        out.append(row)
    with open(OUT_WIDE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    print("[OK wide]", OUT_WIDE, flush=True)


def _write_primary_from_long(long_rows, snapshot_rho: int):
    primary = [r for r in long_rows if int(r["rho"]) == snapshot_rho]
    if not primary:
        print("[WARN] snapshot rho", snapshot_rho, "无数据，跳过主表", flush=True)
        return
    out_primary = [{k: v for k, v in r.items() if k != "rho"} for r in primary]
    out_primary.append(
        {
            "Battle": "Human_Tier3_MTTR_s",
            "T_compile_ms": "-",
            "T_retrieval_ms": "-",
            "T_LLM_prune_ms": "-",
            "T_total_s": 2700,
            "note": "illustrative_reference_only",
        }
    )
    os.chdir(_ROOT5)
    with open(OUT_PRIMARY, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "Battle",
                "T_compile_ms",
                "T_retrieval_ms",
                "T_LLM_prune_ms",
                "T_total_s",
                "note",
            ],
        )
        w.writeheader()
        w.writerows(out_primary)
    print("[OK primary]", OUT_PRIMARY, "rho=", snapshot_rho, flush=True)
    if _ROOT5 not in sys.path:
        sys.path.insert(0, _ROOT5)
    from run_exp1_complexity_validation import plot_452_stacked_from_csv_rows

    plot_452_stacked_from_csv_rows(out_primary)


def main():
    if not PIPELINE_452_RHOS:
        print("[ERR] PIPELINE_452_RHO_LIST 为空或非法", flush=True)
        sys.exit(1)

    if _ROOT5 not in sys.path:
        sys.path.insert(0, _ROOT5)
    os.chdir(_ROOT44)
    if _ROOT44 not in sys.path:
        sys.path.insert(0, _ROOT44)

    from generate_dataset import build_provenance_graph

    import engine_llm_trace_44 as eng

    from run_452_pipeline_bench import bench_api_guard, measure_pipeline_battle_rows

    bench_api_guard(eng, PIPELINE_452_CLEAR_EACH_REP)
    shared_cache = os.path.join(_ROOT44, "llm_trace_cache_452_bench_shared.json")
    campaigns = [(1, "C_01"), (5, "C_05"), (8, "C_08")]
    long_rows = []

    for rho in PIPELINE_452_RHOS:
        rows = measure_pipeline_battle_rows(
            rho,
            n_rep=PIPELINE_452_N,
            campaigns=campaigns,
            eng=eng,
            build_provenance_graph=build_provenance_graph,
            clear_each_rep=PIPELINE_452_CLEAR_EACH_REP,
            cache_mode=PIPELINE_452_CACHE,
            shared_cache_path=shared_cache,
        )
        for r in rows:
            rr = {"rho": rho, **r}
            long_rows.append(rr)

    with open(OUT_LONG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "rho",
                "Battle",
                "T_compile_ms",
                "T_retrieval_ms",
                "T_LLM_prune_ms",
                "T_total_s",
                "note",
            ],
        )
        w.writeheader()
        w.writerows(long_rows)
    print("[OK long]", OUT_LONG, flush=True)

    _write_wide(long_rows)

    snap = os.getenv("PIPELINE_452_SNAPSHOT_RHO", "").strip()
    if snap.isdigit():
        snapshot_rho = int(snap)
        if snapshot_rho not in PIPELINE_452_RHOS:
            snapshot_rho = PIPELINE_452_RHOS[-1]
            print("[WARN] PIPELINE_452_SNAPSHOT_RHO 不在列表中，改用", snapshot_rho, flush=True)
    else:
        snapshot_rho = PIPELINE_452_RHOS[-1]
    _write_primary_from_long(long_rows, snapshot_rho)


if __name__ == "__main__":
    main()
