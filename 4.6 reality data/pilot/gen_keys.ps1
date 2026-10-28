# Generate SSH key for Mini-Range (run once)
$ErrorActionPreference = "Stop"
$keys = Join-Path $PSScriptRoot "keys"
New-Item -ItemType Directory -Force -Path $keys | Out-Null
$key = Join-Path $keys "id_rsa"
if (-not (Test-Path $key)) {
  ssh-keygen -t rsa -b 2048 -f $key -N '""' -q
  Write-Host "Generated $key"
} else {
  Write-Host "Key exists: $key"
}
Get-ChildItem $keys
