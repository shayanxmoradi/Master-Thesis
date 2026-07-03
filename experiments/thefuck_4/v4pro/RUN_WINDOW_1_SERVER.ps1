$ErrorActionPreference = "Stop"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
cd "$HOME\Desktop\validation_pipeline_thefuck4_deepseekv4pro_medium_v1"
.\scripts\prepare_session.ps1
.\scripts\stop_server.ps1
.\scripts\setup_existing_container.ps1
.\scripts\show_run_size.ps1
.\scripts\start_server.ps1
