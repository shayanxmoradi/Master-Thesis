$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

.\scripts\prepare_session.ps1

$env:RUN_CONFIG = "$ROOT\config\run_config.json"

python -m py_compile ".\src\runner.py"
python ".\src\runner.py" direct
python ".\src\runner.py" tool
python ".\src\runner.py" collect
python ".\src\runner.py" bundle
