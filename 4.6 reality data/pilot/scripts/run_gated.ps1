#Requires -Version 5
param(
  [Parameter(Mandatory = $true)][string]$Step,
  [Parameter(Mandatory = $true)][string]$Action
)
$ErrorActionPreference = "Stop"
$Pilot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $Pilot
Write-Host "[gate] checking step $Step ..."
python ".\scripts\gate_check.py" --step $Step
if ($LASTEXITCODE -ne 0) {
  Write-Host "[gate] FAIL — refuse to run Action. Fix fails above, then retry."
  exit 2
}
Write-Host "[gate] PASS — running Action"
Invoke-Expression $Action
exit $LASTEXITCODE
