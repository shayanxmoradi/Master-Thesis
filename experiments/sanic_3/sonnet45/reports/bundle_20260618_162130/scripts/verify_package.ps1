$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
$cfg = Get-Content "$ROOT\config
un_config.json" -Raw | ConvertFrom-Json
if ($cfg.case_id -ne "validation_pipeline_sanic3_claudesonnet45_medium_v1") { throw "BAD_CASE_ID" }
if ($cfg.project -ne "sanic") { throw "BAD_PROJECT" }
if ($cfg.bug_id -ne 3) { throw "BAD_BUG_ID" }
if ($cfg.model -ne "claude-sonnet-4-5-20250929") { throw "BAD_MODEL" }
if ($cfg.target_file -ne "sanic/app.py") { throw "BAD_TARGET" }
$targets = ($cfg.target_files -join ";")
if ($targets -ne "sanic/app.py") { throw "BAD_TARGET_FILES" }
Write-Host "package_ok"
