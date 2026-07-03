$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

$j = Get-Content ".\config\run_config.json" -Raw | ConvertFrom-Json

$directReps = [int]$j.direct_repetitions
$c4Reps = [int]$j.c4_repetitions
$directCalls = $j.direct_conditions.Count * $j.temperatures.Count * $directReps
$c4Calls = $c4Reps * [int]$j.max_tool_steps
$totalCalls = $directCalls + $c4Calls
$q = ($j.quality_checks.PSObject.Properties | ForEach-Object { "$($_.Name)=$($_.Value)" }) -join ","

Write-Host "case_id:" $j.case_id
Write-Host "project:" $j.project
Write-Host "bug_id:" $j.bug_id
Write-Host "target_file:" $j.target_file
Write-Host "direct_conditions:" ($j.direct_conditions -join ",")
Write-Host "direct_temperatures:" ($j.temperatures -join ",")
Write-Host "direct_repetitions_each_condition_temperature:" $directReps
Write-Host "c4_temperature_policy: no sweep, only 0.0"
Write-Host "c4_repetitions:" $c4Reps
Write-Host "c4_max_steps_each_repetition:" $j.max_tool_steps
Write-Host "maximum_C4_model_calls:" $c4Calls
Write-Host "planned_condition_model_calls:" $totalCalls
Write-Host "selected_test_repetitions_each_validation:" $j.test_repetitions
Write-Host "quality_checks:" $q
