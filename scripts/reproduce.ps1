$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not $env:DRY_RUN) { $env:DRY_RUN = "true" }
if (-not $env:PIPELINE_452_N) { $env:PIPELINE_452_N = "15" }
if (-not $env:SMOKE_TEST) { $env:SMOKE_TEST = "true" }
if (-not $env:ONLY_432) { $env:ONLY_432 = "1" }
if (-not $env:HF_HUB_OFFLINE) { $env:HF_HUB_OFFLINE = "1" }
if (-not $env:TRANSFORMERS_OFFLINE) { $env:TRANSFORMERS_OFFLINE = "1" }

Write-Host "[reproduce] ROOT=$Root DRY_RUN=$env:DRY_RUN PIPELINE_452_N=$env:PIPELINE_452_N"

python -m pip install -r requirements.txt

Write-Host "=== 4.2 (charts only; full bench needs Splunk + API) ==="
if ($env:DRY_RUN -eq "false") {
  Push-Location 4.2
  python run_hetero_exp.py --quick
  Pop-Location
} else {
  Write-Host "[skip] 4.2 run_hetero_exp.py (set DRY_RUN=false and Splunk up to run)"
}
Push-Location 4.2
python plot_academic_charts.py
Pop-Location

Write-Host "=== 4.3 ==="
Push-Location 4.3
python run_43_exp.py
Pop-Location

Write-Host "=== 4.4 ==="
Push-Location 4.4
python run_44_exp.py
python plot_44_charts.py
Pop-Location

Write-Host "=== 4.5 ==="
Push-Location 4.5
python run_451_bfs_frontier.py
python run_exp1_complexity_validation.py
if ($env:DRY_RUN -eq "false") {
  if (-not $env:PIPELINE_452_CLEAR_EACH_REP) { $env:PIPELINE_452_CLEAR_EACH_REP = "1" }
  python run_452_pipeline_bench.py
} else {
  $env:PIPELINE_452_ALLOW_DRY = "1"
  python run_452_pipeline_bench.py
}
Pop-Location

Write-Host "[reproduce] done"
