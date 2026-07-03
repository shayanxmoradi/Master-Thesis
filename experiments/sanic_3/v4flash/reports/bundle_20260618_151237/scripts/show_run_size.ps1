$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

$j = Get-Content ".\config\run_config.json" -Raw | ConvertFrom-Json

$directReps = [int]$j.direct_repetitions
$c4Reps = [int]$j.c4_repetitions
$directCalls = $j.direct_conditions.Count * $directReps
$c4Calls = $c4Reps * [int]$j.max_tool_steps
$totalCalls = $directCalls + $c4Calls
$q = ($j.quality_checks.PSObject.Properties | ForEach-Object { "$($_.Name)=$($_.Value)" }) -join ","

Write-Host "case:" $j.case_id
Write-Host "project:" $j.project
Write-Host "bug:" $j.bug_id
Write-Host "file:" $j.target_file
Write-Host "conditions:" ($j.conditions -join ",")
Write-Host "sampling: default"
Write-Host "direct_repeats:" $directReps
Write-Host "c4_repeats:" $c4Reps
Write-Host "c4_steps:" $j.max_tool_steps
Write-Host "max_calls:" $totalCalls
Write-Host "test_repeats:" $j.test_repetitions
Write-Host "checks:" $q
