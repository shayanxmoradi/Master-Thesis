$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

.\scripts\prepare_session.ps1

$env:RUN_CONFIG = "$ROOT\config\run_config.json"

docker start bip38 | Out-Host

python -m py_compile ".\src\server.py"
python ".\src\server.py"
