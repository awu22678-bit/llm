# Capture P4/P5 only (after fresh >=30min benign)
$ErrorActionPreference = "Continue"
$Pilot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $Pilot
$Play = Join-Path $Pilot "playbooks\playbooks.ps1"
$Tpl = Join-Path $Pilot "templates"

function Capture-One($id, $action) {
  $dir = Join-Path $Pilot "raw\$id"
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  $t0 = (Get-Date).ToUniversalTime()
  Write-Host "=== $id attack start $t0 ==="
  powershell -ExecutionPolicy Bypass -File $Play $action 2>&1 | Tee-Object (Join-Path $dir "playbook_out.txt")
  $t1 = (Get-Date).ToUniversalTime()
  $meta = @{
    campaign_id = $id
    playbook = $action
    W_ingest_start_utc = [string](Get-Content (Join-Path $Pilot "raw\benign_start_iso.txt") -Raw -ErrorAction SilentlyContinue).Trim()
    T_attack_start_utc = $t0.ToString("yyyy-MM-ddTHH:mm:ssZ")
    T_attack_end_utc = $t1.ToString("yyyy-MM-ddTHH:mm:ssZ")
    benign_job_id = "ops_backup_loop"
    hub_id = "appgw"
    notes = "p4/p5 n=5 expansion; captured under /zero gate flow"
  } | ConvertTo-Json
  Set-Content -Encoding utf8 (Join-Path $dir "meta.json") $meta
  Copy-Item (Join-Path $Tpl "gt_checklist_$id.csv") (Join-Path $dir "gt_checklist.csv") -Force
  $ts = [int][double]::Parse(($t0 - [datetime]'1970-01-01Z').TotalSeconds)
  $csv = Import-Csv (Join-Path $dir "gt_checklist.csv")
  foreach ($r in $csv) { if ($r.timestamp -eq "0") { $r.timestamp = "$ts" } }
  $csv | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $dir "gt_checklist.csv")
  Write-Host "=== $id done ==="
}

Capture-One "p4" "p4"
Capture-One "p5" "p5"
Write-Host "p4/p5 captured"
