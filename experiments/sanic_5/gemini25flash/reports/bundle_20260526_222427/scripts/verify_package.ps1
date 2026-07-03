$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT
$cfg = Get-Content ".\config\run_config.json" -Raw | ConvertFrom-Json
if ($cfg.case_id -ne "sanic_5_gemini25flash_full_c4_40_v1") { throw "BAD_CASE_ID" }
if ($cfg.project -ne "sanic") { throw "BAD_PROJECT" }
if ($cfg.bug_id -ne 5) { throw "BAD_BUG_ID" }
if ($cfg.model -ne "gemini-2.5-flash") { throw "BAD_MODEL" }
if ($cfg.target_file -ne "sanic/log.py") { throw "BAD_TARGET" }
if (($cfg.direct_conditions -join ",") -ne "C0,C1,C2,C3") { throw "BAD_DIRECT_CONDITIONS" }
if (($cfg.temperatures -join ",") -ne "0,0.7") { throw "BAD_DIRECT_TEMPERATURE_VALUES" }
if (($cfg.tool_temperatures -join ",") -ne "0,0.7") { throw "BAD_TOOL_TEMPERATURE_VALUES" }
if (($cfg.temperatures | Measure-Object).Count -ne 2) { throw "BAD_DIRECT_TEMPERATURES" }
if (($cfg.tool_temperatures | Measure-Object).Count -ne 2) { throw "BAD_TOOL_TEMPERATURES" }
if ($cfg.max_rounds -ne 2) { throw "BAD_C4_ROUNDS" }
if ($cfg.max_tool_steps -ne 10) { throw "BAD_C4_STEPS" }
if ($cfg.c4_direct_evidence_in_prompt -ne $true) { throw "BAD_C4_EVIDENCE_FLAG" }
if ($cfg.c4_accept_raw_patch_at_any_step -ne $true) { throw "BAD_C4_PATCH_ACCEPTANCE_FLAG" }
if (!(Test-Path ".\case_data\bug_patch.txt")) { throw "LOCAL_OFFICIAL_PATCH_MISSING" }
if ($cfg.api_pause_after_success_seconds -lt 20) { throw "BAD_API_PAUSE" }
if ($cfg.api_max_retries -lt 5) { throw "BAD_API_RETRY_COUNT" }
$testModel = Get-Content ".\scripts\test_model.ps1" -Raw
if ($testModel -notmatch "T0P0" -or $testModel -notmatch "0.0") { throw "TEST_MODEL_T0P0_MISSING" }
if ($testModel -notmatch "T0P7" -or $testModel -notmatch "0.7") { throw "TEST_MODEL_T0P7_MISSING" }

$runner = Get-Content ".\src\runner.py" -Raw
if ($runner -notmatch "c4_source = read") { throw "C4_DIRECT_SOURCE_MISSING" }
if ($runner -notmatch "looks_like_patch") { throw "C4_RAW_PATCH_DETECTION_MISSING" }
if ($runner -notmatch "read_project_file with path exactly sanic/log.py") { throw "C4_TARGET_PATH_INSTRUCTION_MISSING" }

if ($runner -notmatch "json_object_from_text") { throw "RUNNER_JSON_EXTRACTION_MISSING" }
if ($runner -notmatch "patch_text_from_action") { throw "RUNNER_PATCH_TEXT_ACTION_MISSING" }
if ($runner -notmatch "index ") { throw "RUNNER_INDEX_LINE_SUPPORT_MISSING" }
if ($runner -notmatch "action is None and looks_like_patch") { throw "RUNNER_JSON_FIRST_C4_ORDER_MISSING" }
$server = Get-Content ".\src\server.py" -Raw
if ($server -notmatch "_patch_text_from_json_wrapper") { throw "SERVER_JSON_PATCH_WRAPPER_MISSING" }
if ($server -notmatch "_decode_literal_patch_escapes") { throw "SERVER_LITERAL_NEWLINE_DECODER_MISSING" }
if ($server -notmatch 'line.startswith\("@@"\)') { throw "SERVER_MALFORMED_HUNK_SUPPORT_MISSING" }
if ($server -notmatch "hunks_reanchored") { throw "SERVER_REANCHOR_REPORT_MISSING" }

python -m py_compile ".\src\runner.py"
python -m py_compile ".\src\server.py"
python ".\src\parser_selftest.py"
Write-Host "package_ok"
Write-Host "parser_guard: json_first_index_safe_malformed_hunk_reanchor"
Write-Host "case_id:" $cfg.case_id
Write-Host "model:" $cfg.model
Write-Host "target_file:" $cfg.target_file
Write-Host "temperatures:" ($cfg.temperatures -join ",")
Write-Host "tool_temperatures:" ($cfg.tool_temperatures -join ",")
Write-Host "planned_real_model_calls_max: 48"
Write-Host "planned_test_model_calls: 2"
Write-Host "c4_real_model_calls_max: 40"
