$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT
$cfg = Get-Content ".\config\run_config.json" -Raw | ConvertFrom-Json
if ($cfg.case_id -ne "validation_pipeline_thefuck16_deepseekv4pro_complex_v2") { throw "BAD_CASE_ID" }
if ($cfg.project -ne "thefuck") { throw "BAD_PROJECT" }
if ($cfg.bug_id -ne 16) { throw "BAD_BUG_ID" }
if ($cfg.model -ne "deepseek-v4-pro") { throw "BAD_MODEL" }
if ($cfg.target_file -ne "thefuck/shells/bash.py") { throw "BAD_TARGET" }
$targets = $cfg.target_files -join ";"
if ($targets -ne "thefuck/shells/bash.py;thefuck/shells/zsh.py;thefuck/shells/fish.py;thefuck/types.py") { throw "BAD_TARGET_FILES" }
if (($cfg.direct_conditions -join ",") -ne "C0,C1,C2,C3") { throw "BAD_DIRECT_CONDITIONS" }
if (($cfg.temperatures | Measure-Object).Count -ne 1) { throw "BAD_DIRECT_TEMPERATURE_COUNT" }
if (($cfg.tool_temperatures | Measure-Object).Count -ne 1) { throw "BAD_TOOL_TEMPERATURE_COUNT" }
if ($cfg.max_tool_steps -ne 10) { throw "BAD_C4_STEPS" }
if ($cfg.direct_repetitions -ne 3) { throw "BAD_DIRECT_REPETITIONS" }
if ($cfg.c4_repetitions -ne 3) { throw "BAD_C4_REPETITIONS" }
if (!(Test-Path ".\case_data\run_test.sh")) { throw "RUN_TEST_MISSING" }
$runner = Get-Content ".\src\runner.py" -Raw
if ($runner -notmatch "Allowed target files") { throw "C4_ALLOWED_TARGETS_MISSING" }
if ($runner -notmatch "multi-file patch is allowed") { throw "C4_MULTI_FILE_RULE_MISSING" }
python -m py_compile ".\src\runner.py"
python -m py_compile ".\src\server.py"
python ".\src\parser_selftest.py"
Write-Host "package_ok"
Write-Host "case_id:" $cfg.case_id
Write-Host "model:" $cfg.model
Write-Host "target_files:" $targets
Write-Host "planned_real_model_calls_max: 42"
Write-Host "planned_test_model_calls: 1"
Write-Host "c4_real_model_calls_max: 30"
