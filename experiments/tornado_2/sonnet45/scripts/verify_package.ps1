$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
$cfg = Get-Content "$ROOT\config\run_config.json" -Raw | ConvertFrom-Json
if ($cfg.case_id -ne "validation_pipeline_tornado2_claudesonnet45_simple_v1") { throw "BAD_CASE_ID" }
if ($cfg.project -ne "black") { throw "BAD_PROJECT" }
if ($cfg.bug_id -ne 4) { throw "BAD_BUG" }
if ($cfg.model -ne "claude-sonnet-4-5-20250929") { throw "BAD_MODEL" }
if ($cfg.target_file -ne "tornado/http1connection.py") { throw "BAD_TARGET" }
$targets = ($cfg.target_files -join ";")
if ($targets -ne "tornado/http1connection.py") { throw "BAD_TARGET_FILES" }
python -m py_compile "$ROOT\src\server.py"
python -m py_compile "$ROOT\src\runner.py"
python "$ROOT\src\parser_selftest.py"
Write-Host "verify_ok"
