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

Invoke-Checked "docker_start_bip38" { docker start bip38 }
Invoke-Checked "compile_server" { python -m py_compile ".\src\server.py" }
Invoke-Checked "start_mcp_server" { python ".\src\server.py" }
