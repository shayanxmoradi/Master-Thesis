$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT
$env:RUN_CONFIG = "$ROOT\config\run_config.json"
python ".\src\runner.py" collect
python ".\src\runner.py" bundle
Get-ChildItem ".\reports" -Recurse -Filter "*.zip"
