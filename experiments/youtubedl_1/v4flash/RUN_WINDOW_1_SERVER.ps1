$ErrorActionPreference = "Stop"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

$Name = "validation_pipeline_youtubedl1_deepseekv4flash_simple_v1"
$Zip = Get-ChildItem "$HOME\Downloads","$HOME\Desktop" -Filter "$Name.zip" -File -Recurse -ErrorAction SilentlyContinue |
Sort-Object LastWriteTime -Descending |
Select-Object -First 1

if (!$Zip) { throw "Zip file not found. Put $Name.zip in Downloads or Desktop." }

$Dest = "$HOME\Desktop"

if (Test-Path "$Dest\$Name") {
    Rename-Item "$Dest\$Name" "$Name`_old_$(Get-Date -Format yyyyMMdd_HHmmss)"
}

Expand-Archive $Zip.FullName -DestinationPath $Dest -Force
cd "$Dest\$Name"

Get-ChildItem -Recurse | Unblock-File -ErrorAction SilentlyContinue

.\scripts\prepare_session.ps1
.\scripts\stop_server.ps1
.\scripts\setup_existing_container.ps1
.\scripts\show_run_size.ps1
.\scripts\start_server.ps1
