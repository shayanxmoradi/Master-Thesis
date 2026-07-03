$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT
$env:RUN_CONFIG = "$ROOT\config\run_config.json"
function Invoke-Checked { param([string]$Label, [scriptblock]$Command); & $Command; if ($LASTEXITCODE -ne 0) { throw "$Label failed with exit code $LASTEXITCODE" } }
Invoke-Checked "collect_results" { python ".\src\runner.py" collect }
Invoke-Checked "make_bundle" { python ".\src\runner.py" bundle }
Get-ChildItem ".\reports" -Recurse -Filter "*.zip"
