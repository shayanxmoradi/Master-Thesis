param(
    [Parameter(Mandatory=$true)][string]$NewRoot,
    [Parameter(Mandatory=$true)][string]$CaseId,
    [Parameter(Mandatory=$true)][string]$Project,
    [Parameter(Mandatory=$true)][int]$BugId,
    [Parameter(Mandatory=$true)][string]$TargetFile,
    [Parameter(Mandatory=$true)][string]$RepositoryUrl,
    [Parameter(Mandatory=$true)][string]$RepositoryCheckout,
    [Parameter(Mandatory=$true)][string[]]$TestCommands,
    [string[]]$TestFiles = @(),
    [string]$ContainerName = "bip38",
    [string]$Model = "claude-sonnet-4-5-20250929",
    [string]$ModelTag = "claudesonnet45"
)

$ErrorActionPreference = "Stop"

$TemplateRoot = Split-Path -Parent $PSScriptRoot
$Destination = [Environment]::ExpandEnvironmentVariables($NewRoot)

if (Test-Path $Destination) {
    throw "Destination already exists: $Destination"
}

New-Item -ItemType Directory -Force -Path $Destination | Out-Null

Get-ChildItem $TemplateRoot -Force |
Where-Object { $_.Name -notin @("runs","reports","work","evidence","__pycache__") } |
ForEach-Object {
    $target = Join-Path $Destination $_.Name
    if ($_.PSIsContainer) {
        Copy-Item $_.FullName $target -Recurse -Force
    } else {
        Copy-Item $_.FullName $target -Force
    }
}

New-Item -ItemType Directory -Force -Path `
    (Join-Path $Destination "runs"), `
    (Join-Path $Destination "reports"), `
    (Join-Path $Destination "work"), `
    (Join-Path $Destination "evidence") | Out-Null

$configPath = Join-Path $Destination "config\run_config.json"
$config = Get-Content $configPath -Raw | ConvertFrom-Json

$config.case_id = $CaseId
$config.project = $Project
$config.bug_id = $BugId
$config.model = $Model
$config.model_tag = $ModelTag
$config.container_name = $ContainerName
$config.target_file = $TargetFile
$config.repository_url = $RepositoryUrl
$config.repository_checkout = $RepositoryCheckout
$config.project_dir = "/home/workspace/validation_case/$CaseId/$Project"
$config.fallback_project_dirs = @()
$config.test_commands = @($TestCommands)
$config.test_files = @($TestFiles)

$config | ConvertTo-Json -Depth 20 | Set-Content $configPath -Encoding UTF8

Write-Host "case_folder_created"
Write-Host $Destination
Write-Host "config_updated"
