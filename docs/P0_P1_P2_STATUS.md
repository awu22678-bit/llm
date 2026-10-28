# P0–P2 执行状态（主编审校对）

## P0 投稿前必做

| 项 | 状态 | 产物/说明 |
|---|---|---|
| 删除硬编码 API Key | ✅ | `4.2/run_hetero_exp.py`、`4.3/run_43_exp.py` → `_llm_api_key_from_env_or_file()` |
| `.env.example` + `.gitignore` | ✅ | 根目录；忽略 `.env`、`deepseek_api.txt`、`llm_trace_cache*.json` |
| **密钥轮换** | ⚠️ 需人工 | `deepseek_api.txt` 仍含旧 key；若曾 push 需轮换并 `git filter-repo` |
| F1/MTTR 统一 | ✅ | `docs/METRICS_F1_MTTR.md`；已改 `rewrite_*.md`；**论文.docx 需手工替换 93.6%** |
| 表↔CSV 对照 | ✅ | `docs/paper_csv_mapping.md` |
| 452 single_shot | ✅ | `4.5/README.md` + `sec_4_5_2_pipeline_latency_aligned_zh.md` |
| RAG 叙事 | ✅ | `docs/RAG_SECTION_DRAFT.md` |
| 基线声明 | ✅ | `docs/BASELINE_DECLARATION.md` |

## P1 提接受率

| 项 | 状态 | 产物/说明 |
|---|---|---|
| DARPA TC 最小实验 | ✅ | `results_darpa_tc_pilot.csv`（ρ=1000 slice，tokens=3008） |
| Token/成本/QoA 表 | ✅ | engine 埋点 + `results_452_pipeline_p95_ms_measured.csv` + `results_452_cost_qoa_summary.csv` |
| 多 seed 统计 | ✅ | `run_44_multi_seed_full.py` → macro F1 seed42–44：0.92/0.92, 0.94/0.90, 0.96/0.94 |
| latency n≥10 P95 | ✅ | C_08 P95 total≈10.51s，tokens≈17648 |

## P2 增强

| 项 | 状态 | 产物 |
|---|---|---|
| P2SQL 相关 | ✅ | `docs/RELATED_WORK_P2SQL.md` |
| 复现脚本 | ✅ | `requirements.txt`、`scripts/reproduce.ps1` / `.sh` |
| 论文压缩指南 | ✅ | `docs/PAPER_COMPRESSION_GUIDE.md` |
| Captain 官方同图 | 📋 | 见 `BASELINE_DECLARATION.md`；未接官方仓库 |

## 待你本地执行

```powershell
# QoA/成本汇总
python 4.5/run_452_token_qoa_summary.py

# 多 seed（DRY_RUN=true 快速；false 需 API）
$env:DRY_RUN="true"; python 4.4/run_44_multi_seed.py

# 注入探测
python 4.4/run_injection_probe.py

# 真实 452 计时（勿覆盖示意主表）
$env:DRY_RUN="false"; $env:PIPELINE_452_N="1"; python 4.5/run_452_pipeline_bench.py
```
