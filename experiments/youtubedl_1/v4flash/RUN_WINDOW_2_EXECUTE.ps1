$ErrorActionPreference = "Stop"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

cd "$HOME\Desktop\validation_pipeline_youtubedl1_deepseekv4flash_simple_v1"

.\scripts\prepare_session.ps1
.\scripts\check_server.ps1
.\scripts	est_model.ps1

.\scripts
un_all.ps1
