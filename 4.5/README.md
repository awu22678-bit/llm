# 4.5 artifacts

## `results_452_pipeline_p95_ms.csv` vs `_measured`

| File | Role |
|------|------|
| `results_452_pipeline_p95_ms.csv` | **Paper canonical** table for Table/Fig 4-5-2. Checked into repo with measured or illustrative rows. |
| `results_452_pipeline_p95_ms_measured.csv` | **Default bench output** (`PIPELINE_452_OUT`). Safe to overwrite when re-running API timing. |

The `_p95_ms` suffix is a **legacy filename**. It does **not** imply every row is a P95 statistic.

### How to read `note`

- `measured;single_shot;n=1;…` — one cold-start repetition per battle; **single trajectory point estimate** (paper: “单次冷启动剖析”). **Do not** call this P95.
- `measured;p95;n=<k>;…` with **k>1** — segment columns are P95 over k repetitions.
- `illustrative` / `illustrative_reference_only` — placeholder from `run_exp1_complexity_validation.py` when no measured file exists.

### Commands

```bash
# Real API timing (writes _measured by default)
set DRY_RUN=false
set PIPELINE_452_N=1
python run_452_pipeline_bench.py

# Paper fig/table from canonical CSV (does not overwrite measured rows)
python run_exp1_complexity_validation.py
```

Copy `_measured` → `results_452_pipeline_p95_ms.csv` only when deliberately updating the paper numbers.

Full cross-section mapping: [docs/paper_csv_mapping.md](../docs/paper_csv_mapping.md).
