#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export DRY_RUN="${DRY_RUN:-true}"
export PIPELINE_452_N="${PIPELINE_452_N:-15}"
export SMOKE_TEST="${SMOKE_TEST:-true}"
export ONLY_432="${ONLY_432:-1}"
export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}"
export TRANSFORMERS_OFFLINE="${TRANSFORMERS_OFFLINE:-1}"

echo "[reproduce] ROOT=$ROOT DRY_RUN=$DRY_RUN PIPELINE_452_N=$PIPELINE_452_N"

python -m pip install -r requirements.txt

echo "=== 4.2 (charts only; full bench needs Splunk + API) ==="
if [[ "$DRY_RUN" == "false" ]]; then
  (cd 4.2 && python run_hetero_exp.py --quick)
else
  echo "[skip] 4.2 run_hetero_exp.py (set DRY_RUN=false and Splunk up to run)"
fi
(cd 4.2 && python plot_academic_charts.py)

echo "=== 4.3 ==="
(cd 4.3 && python run_43_exp.py)

echo "=== 4.4 ==="
(cd 4.4 && python run_44_exp.py)
(cd 4.4 && python plot_44_charts.py)

echo "=== 4.5 ==="
(cd 4.5 && python run_451_bfs_frontier.py)
(cd 4.5 && python run_exp1_complexity_validation.py)
if [[ "$DRY_RUN" == "false" ]]; then
  export PIPELINE_452_CLEAR_EACH_REP="${PIPELINE_452_CLEAR_EACH_REP:-1}"
  (cd 4.5 && python run_452_pipeline_bench.py)
else
  export PIPELINE_452_ALLOW_DRY=1
  (cd 4.5 && python run_452_pipeline_bench.py)
fi

echo "[reproduce] done"
