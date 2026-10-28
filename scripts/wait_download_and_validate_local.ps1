# 等待 ModelScope 下载完成 -> 启动 vLLM -> 跑 C_01/C_05/C_08 F1 抽检
$ErrorActionPreference = "Stop"
$ModelDir = "E:\models\Qwen2.5-7B-Instruct-AWQ"
$RepoRoot = "F:\llm_trace_exp"
$LogDir = "E:\models\logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$Required = @(
    "config.json",
    "tokenizer.json",
    "model-00001-of-00002.safetensors",
    "model-00002-of-00002.safetensors"
)

function Test-ModelReady {
    foreach ($f in $Required) {
        $p = Join-Path $ModelDir $f
        if (-not (Test-Path $p)) { return $false }
        if ($f -like "*.safetensors" -and (Get-Item $p).Length -lt 1MB) { return $false }
    }
    return $true
}

Write-Host "[wait] polling $ModelDir ..."
while (-not (Test-ModelReady)) {
    $partial = Get-ChildItem $ModelDir -Recurse -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Extension -eq ".safetensors" } |
        Measure-Object -Property Length -Sum
    $gb = if ($partial.Sum) { [math]::Round($partial.Sum / 1GB, 2) } else { 0 }
    Write-Host ("[wait] not ready, safetensors ~{0} GB / ~5.2 GB" -f $gb)
    Start-Sleep -Seconds 15
}
Write-Host "[ok] model files complete"

$vllmLog = Join-Path $LogDir "vllm_qwen.log"
$vllmErr = Join-Path $LogDir "vllm_qwen.err.log"
if (Get-Process -Name "vllm" -ErrorAction SilentlyContinue) {
    Write-Host "[vllm] already running"
} else {
    Write-Host "[vllm] starting..."
    Start-Process -FilePath "vllm" -ArgumentList @(
        "serve", $ModelDir,
        "--host", "127.0.0.1",
        "--port", "8000",
        "--gpu-memory-utilization", "0.85",
        "--max-model-len", "8192"
    ) -RedirectStandardOutput $vllmLog -RedirectStandardError $vllmErr -WindowStyle Hidden
}

$deadline = (Get-Date).AddMinutes(20)
$ready = $false
while ((Get-Date) -lt $deadline) {
    try {
        $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/v1/models" -TimeoutSec 5
        if ($r.data) { $ready = $true; break }
    } catch {}
    Start-Sleep -Seconds 5
}
if (-not $ready) {
    Write-Host "[fail] vLLM not ready. see $vllmErr"
    Get-Content $vllmErr -Tail 40 -ErrorAction SilentlyContinue
    exit 1
}
Write-Host "[ok] vLLM ready"

$env:LLM_BASE_URL = "http://127.0.0.1:8000/v1"
$env:LLM_MODEL = "Qwen2.5-7B-Instruct-AWQ"
$env:LLM_API_KEY = "EMPTY"
$env:DRY_RUN = "false"
$env:LLM_CACHE_FILE = "f:\llm_trace_exp\4.3\llm_trace_cache_qwen_local.json"

Push-Location $RepoRoot
python scripts\run_local_qwen_campaign_check.py
$code = $LASTEXITCODE
Pop-Location

if ($code -ne 0) { exit $code }
Write-Host "[done] results -> 4.3\results_local_qwen_campaign_check.csv"
