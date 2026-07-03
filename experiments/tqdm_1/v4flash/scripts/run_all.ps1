$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

.\scripts\prepare_session.ps1

$env:RUN_CONFIG = "$ROOT\config\run_config.json"

function Invoke-Checked {
    param([string]$Label, [scriptblock]$Command)
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$Label failed with exit code $LASTEXITCODE" }
}

Invoke-Checked "compile_runner" { python -m py_compile ".\src\runner.py" }
Invoke-Checked "run_direct_conditions" { python ".\src\runner.py" direct }
Invoke-Checked "run_tool_loop" { python ".\src\runner.py" tool }
Invoke-Checked "collect_results" { python ".\src\runner.py" collect }
Invoke-Checked "make_bundle" { python ".\src\runner.py" bundle }

if (Test-Path ".\runs\summary_report.txt") {
    Get-Content ".\runs\summary_report.txt"
}
