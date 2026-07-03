$ErrorActionPreference = "Stop"
$cfg = Get-Content "$PSScriptRoot\..\config
un_config.json" -Raw | ConvertFrom-Json
if ($cfg.case_id -ne "validation_pipeline_youtubedl1_deepseekv4flash_simple_v1") { throw "BAD_CASE_ID" }
if ($cfg.project -ne "youtube-dl") { throw "BAD_PROJECT" }
if ($cfg.bug_id -ne 1) { throw "BAD_BUG" }
if ($cfg.model -ne "deepseek-v4-flash") { throw "BAD_MODEL" }
if ($cfg.target_file -ne "youtube_dl/utils.py") { throw "BAD_TARGET" }
$targets = ($cfg.target_files -join ",")
if ($targets -ne "youtube_dl/utils.py") { throw "BAD_TARGET_FILES" }
Write-Host "package_ok"
