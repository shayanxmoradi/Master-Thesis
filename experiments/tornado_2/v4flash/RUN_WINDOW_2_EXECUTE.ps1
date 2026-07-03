$ErrorActionPreference = "Stop"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

cd "$HOME\Desktop\validation_pipeline_tornado2_deepseekv4flash_simple_v1"

.\scripts\prepare_session.ps1
.\scripts\check_server.ps1
.\scripts\test_model.ps1

.\scripts\run_all.ps1
