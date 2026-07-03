$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT
.\scripts\prepare_session.ps1
$env:RUN_CONFIG = "$ROOT\config\run_config.json"
function Invoke-Checked { param([string]$Label, [scriptblock]$Command); & $Command; if ($LASTEXITCODE -ne 0) { throw "$Label failed with exit code $LASTEXITCODE" } }
Invoke-Checked "compile_runner" { python -m py_compile ".\src\runner.py" }
Invoke-Checked "precheck_bug" { python ".\src\runner.py" precheck }
Write-Host "precheck_done"
