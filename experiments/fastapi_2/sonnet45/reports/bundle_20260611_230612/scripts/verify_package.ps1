$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
$cfg = Get-Content "$ROOT\configun_config.json" -Raw | ConvertFrom-Json
if ($cfg.case_id -ne "validation_pipeline_fastapi_2_claudesonnet45_full_c4_10_allx3_v1") { throw "BAD_CASE_ID" }
if ($cfg.project -ne "fastapi") { throw "BAD_PROJECT" }
if ($cfg.bug_id -ne 2) { throw "BAD_BUG_ID" }
if ($cfg.model -ne "claude-sonnet-4-5") { throw "BAD_MODEL" }
if ($cfg.max_tool_steps -ne 10) { throw "BAD_C4_STEPS" }
if ($cfg.direct_repetitions -ne 3) { throw "BAD_DIRECT_REPETITIONS" }
if ($cfg.c4_repetitions -ne 3) { throw "BAD_C4_REPETITIONS" }
Write-Host "package_check_ok"
