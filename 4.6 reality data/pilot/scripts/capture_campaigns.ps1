# Capture P1/P2/P3 while benign may still run; write meta + filled checklists
param(
  [string]$CampaignRoot = ""
)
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
    W_ingest_start_utc = (Get-Content (Join-Path $Pilot "raw\benign_start_iso.txt") -ErrorAction SilentlyContinue)
    T_attack_start_utc = $t0.ToString("yyyy-MM-ddTHH:mm:ssZ")
    T_attack_end_utc = $t1.ToString("yyyy-MM-ddTHH:mm:ssZ")
    benign_job_id = "ops_backup_loop"
    hub_id = "appgw"
    notes = "captured under /zero gate flow"
  } | ConvertTo-Json
  Set-Content -Encoding utf8 (Join-Path $dir "meta.json") $meta
  Copy-Item (Join-Path $Tpl "gt_checklist_$id.csv") (Join-Path $dir "gt_checklist.csv") -Force
  # stamp wall times into checklist timestamp column as unix approx
  $ts = [int][double]::Parse(($t0 - [datetime]'1970-01-01Z').TotalSeconds)
  $csv = Import-Csv (Join-Path $dir "gt_checklist.csv")
  foreach ($r in $csv) { if ($r.timestamp -eq "0") { $r.timestamp = "$ts" } }
  $csv | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $dir "gt_checklist.csv")
  Write-Host "=== $id done ==="
}

Capture-One "p1" "p1"
Capture-One "p2" "p2"
Capture-One "p3" "p3"
Write-Host "all campaigns captured"
