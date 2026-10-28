# -*- coding: utf-8 -*-
"""
实测 4.5.2 管线分段耗时，默认写入 results_452_pipeline_p95_ms_measured.csv（论文示意表勿覆盖 results_452_pipeline_p95_ms.csv）并更新堆叠图。
需先 chdir 至 4.4 以加载 generate_dataset / engine_llm_trace_44。

术语映射（本仓库可客观计时部分）：
  T_retrieval_ms   build_provenance_graph(ρ) 墙钟
  T_compile_ms     单场 GT 切片 + captain_backward_edges(alert)
  T_LLM_prune_ms   engine_llm_trace(..., semantic_pruning=True) 墙钟（含 save_cache）

note 字段：n=1 时为 measured;single_shot;…（单轨迹点估计，非 P95）；n>1 时为 measured;p95;…（各段取重复次的 P95）。

关于缓存：磁盘上的 llm_trace JSON 存语义指纹→H_sem；不清空则重复跑极快。
PIPELINE_452_CLEAR_EACH_REP=1（默认）：每次 repetition 在 load_cache 之前把当前 cache 文件 trunc 为 {}，
跨 repetition 不读旧指纹，迫使未命中走 API（DRY_RUN=false 时）。
默认若 DRY_RUN=true 将直接退出；仅本地调试 mock 请设 PIPELINE_452_ALLOW_DRY=1。
单次 engine_llm_trace 内部仍会把本趟已算过的指纹放进内存 dict，这是单次调用内去重，不是读磁盘旧缓存。

测 DeepSeek 等真实 API：必须 DRY_RUN=false。

用法（4.5 目录）：
  python run_452_pipeline_bench.py
  set PIPELINE_452_N=30
  set DRY_RUN=false
  set PIPELINE_452_CLEAR_EACH_REP=1
"""
from __future__ import annotations

import csv
import os
import sys
import time

_ROOT5 = os.path.dirname(os.path.abspath(__file__))
_ROOT44 = os.path.join(_ROOT5, "..", "4.4")
OUT_452 = os.path.join(
    _ROOT5,
    os.getenv("PIPELINE_452_OUT", "results_452_pipeline_p95_ms_measured.csv"),
)

PIPELINE_452_N = max(1, int(os.getenv("PIPELINE_452_N", "15")))
PIPELINE_452_RHO = int(os.getenv("PIPELINE_452_RHO", os.getenv("RAG_ABLATION_RHO", "3000")))
PIPELINE_452_CACHE = os.getenv("PIPELINE_452_CACHE", "fresh_campaign").strip().lower()
PIPELINE_452_CLEAR_EACH_REP = os.getenv("PIPELINE_452_CLEAR_EACH_REP", "1").lower() in (
    "1",
    "true",
    "yes",
)


def bench_api_guard(eng, clear_each_rep: bool) -> None:
    if eng.DRY_RUN and os.getenv("PIPELINE_452_ALLOW_DRY", "").lower() not in ("1", "true", "yes"):
        print(
            "[ERR] DRY_RUN=true 时不调用真实 API（本地 mock）。请: $env:DRY_RUN=\"false\"；"
            "仅调试可加 PIPELINE_452_ALLOW_DRY=1",
            flush=True,
        )
        sys.exit(2)
    if not eng.DRY_RUN:
        print("[bench] DRY_RUN=false → 使用 HTTP API；磁盘指纹文件由 CLEAR_EACH_REP 在每 rep 截断。", flush=True)
    if not clear_each_rep:
        print(
            "[WARN] PIPELINE_452_CLEAR_EACH_REP=0 → repetition 间可能命中磁盘语义缓存，非全程冷调用。",
            flush=True,
        )


def _p95(xs):
    xs = sorted(float(x) for x in xs)
    if not xs:
        return 0.0
    import numpy as np

    return float(np.percentile(xs, 95))


def gt_single_campaign(gt: dict, cid: int) -> dict:
    cam = next(c for c in gt["campaigns"] if c["campaign_id"] == cid)
    es = cam["attack_edge_set"]
    return {
        "attack_chain": cam["attack_chain"],
        "alert_node": cam["alert_node"],
        "attack_edge_set": es,
        "attack_edges": list(es),
        "n_attack_edges": len(es),
        "campaigns": [cam],
    }


def measure_pipeline_battle_rows(
    rho: int,
    *,
    n_rep: int,
    campaigns,
    eng,
    build_provenance_graph,
    clear_each_rep: bool,
    cache_mode: str,
    shared_cache_path: str,
):
    """对给定 ρ 测 C_01/C_05/C_08 的 P95，返回三行 dict（无 Human）。"""
    dry = eng.DRY_RUN
    out = []
    for cid, battle in campaigns:
        comp_l, retr_l, llm_l = [], [], []
        tok_in_l, tok_out_l, tok_tot_l = [], [], []
        if cache_mode in ("warm", "shared", "one"):
            cache_path = shared_cache_path
        else:
            cache_path = os.path.join(_ROOT44, f"llm_trace_cache_452_bench_{battle}_r{rho}.json")

        for rep in range(n_rep):
            if clear_each_rep:
                with open(cache_path, "w", encoding="utf-8") as fp:
                    fp.write("{}")
            elif cache_mode in ("warm", "shared", "one"):
                if battle == "C_01" and rep == 0 and os.getenv(
                    "PIPELINE_452_COLD_START", ""
                ).lower() in ("1", "true", "yes"):
                    try:
                        os.remove(shared_cache_path)
                    except OSError:
                        pass
            elif rep == 0:
                with open(cache_path, "w", encoding="utf-8") as fp:
                    fp.write("{}")

            eng.CACHE_FILE = cache_path

            t0 = time.perf_counter_ns()
            G, gt = build_provenance_graph(noise_ratio=rho)
            t1 = time.perf_counter_ns()
            retr_ms = (t1 - t0) / 1e6

            gtc = gt_single_campaign(gt, cid)
            cam = gtc["campaigns"][0]
            cap = eng.captain_backward_edges(G, cam["alert_node"])
            t2 = time.perf_counter_ns()
            comp_ms = (t2 - t1) / 1e6

            eng.reset_llm_usage()
            cache = eng.load_cache()
            t2b = time.perf_counter_ns()
            eng.engine_llm_trace(
                G, gtc, cap, cache,
                enable_rag=True, semantic_pruning=True,
            )
            eng.save_cache(cache)
            usage = eng.get_llm_usage()
            t3 = time.perf_counter_ns()
            llm_ms = (t3 - t2b) / 1e6
            tokens_total = usage.get("total_tokens", 0)
            tokens_in = usage.get("prompt_tokens", 0)
            tokens_out = usage.get("completion_tokens", 0)

            comp_l.append(comp_ms)
            retr_l.append(retr_ms)
            llm_l.append(llm_ms)
            tok_in_l.append(tokens_in)
            tok_out_l.append(tokens_out)
            tok_tot_l.append(tokens_total)

        cp = round(_p95(comp_l), 2)
        rp = round(_p95(retr_l), 2)
        lp = round(_p95(llm_l), 2)
        tot = round((cp + rp + lp) / 1000.0, 2)
        ti = int(round(_p95(tok_in_l))) if tok_in_l else 0
        to = int(round(_p95(tok_out_l))) if tok_out_l else 0
        tt = int(round(_p95(tok_tot_l))) if tok_tot_l else 0
        api_tag = "api_http" if not dry else "api_mock"
        stat = "single_shot" if n_rep <= 1 else "p95"
        note = (
            f"measured;{stat};n={n_rep};rho={rho};"
            f"cache={cache_mode};clear_each_rep={clear_each_rep};dry_run={dry};{api_tag}"
        )
        out.append(
            {
                "Battle": battle,
                "T_compile_ms": cp,
                "T_retrieval_ms": rp,
                "T_LLM_prune_ms": lp,
                "T_total_s": tot,
                "tokens_in": ti,
                "tokens_out": to,
                "tokens_total": tt,
                "note": note,
            }
        )
        tag = "single_shot_ms" if n_rep <= 1 else "P95_ms"
        print(
            f"[bench] rho={rho} {battle} {tag} compile={cp} retrieval={rp} llm={lp} total_s={tot}",
            flush=True,
        )
    return out


def main():
    os.chdir(_ROOT44)
    if _ROOT44 not in sys.path:
        sys.path.insert(0, _ROOT44)

    from generate_dataset import build_provenance_graph

    import engine_llm_trace_44 as eng

    bench_api_guard(eng, PIPELINE_452_CLEAR_EACH_REP)

    shared_cache = os.path.join(_ROOT44, "llm_trace_cache_452_bench_shared.json")
    campaigns = [(1, "C_01"), (5, "C_05"), (8, "C_08")]
    out_rows = measure_pipeline_battle_rows(
        PIPELINE_452_RHO,
        n_rep=PIPELINE_452_N,
        campaigns=campaigns,
        eng=eng,
        build_provenance_graph=build_provenance_graph,
        clear_each_rep=PIPELINE_452_CLEAR_EACH_REP,
        cache_mode=PIPELINE_452_CACHE,
        shared_cache_path=shared_cache,
    )

    out_rows.append(
        {
            "Battle": "Human_Tier3_MTTR_s",
            "T_compile_ms": "-",
            "T_retrieval_ms": "-",
            "T_LLM_prune_ms": "-",
            "T_total_s": 2700,
            "note": "illustrative_reference_only",
        }
    )
    with open(OUT_452, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "Battle",
                "T_compile_ms",
                "T_retrieval_ms",
                "T_LLM_prune_ms",
                "T_total_s",
                "tokens_in",
                "tokens_out",
                "tokens_total",
                "note",
            ],
        )
        w.writeheader()
        w.writerows(out_rows)
    print("[OK]", OUT_452, flush=True)

    os.chdir(_ROOT5)
    sys.path.insert(0, _ROOT5)
    from run_exp1_complexity_validation import plot_452_stacked_from_csv_rows

    plot_452_stacked_from_csv_rows(out_rows)


if __name__ == "__main__":
    main()
