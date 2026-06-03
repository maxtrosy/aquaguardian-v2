$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)
$env:USE_DATABASE = "false"
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue

python -m pytest -q
