$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

$j = Get-Content ".\config\run_config.json" -Raw | ConvertFrom-Json

$directCalls = $j.direct_conditions.Count * $j.temperatures.Count
$c4Calls = $j.tool_temperatures.Count * $j.max_rounds * $j.max_tool_steps
$totalCalls = $directCalls + $c4Calls
$q = ($j.quality_checks.PSObject.Properties | ForEach-Object { "$($_.Name)=$($_.Value)" }) -join ","

Write-Host "case_id:" $j.case_id
Write-Host "project:" $j.project
Write-Host "bug_id:" $j.bug_id
Write-Host "target_file:" $j.target_file
Write-Host "direct_conditions:" ($j.direct_conditions -join ",")
Write-Host "direct_temperatures:" ($j.temperatures -join ",")
Write-Host "tool_temperatures:" ($j.tool_temperatures -join ",")
Write-Host "max_rounds:" $j.max_rounds
Write-Host "max_tool_steps:" $j.max_tool_steps
Write-Host "maximum_C4_model_calls:" $c4Calls
Write-Host "planned_condition_model_calls:" $totalCalls
Write-Host "c4_stop_when_patch_passes:" $j.c4_stop_when_patch_passes
Write-Host "api_retries_only_on_request_failure:" $j.api_max_retries
Write-Host "c4_last_step_submission:" $j.c4_force_patch_on_last_step
Write-Host "quality_checks:" $q
