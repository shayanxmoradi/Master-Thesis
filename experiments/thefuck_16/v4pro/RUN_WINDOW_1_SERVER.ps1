$ErrorActionPreference = "Stop"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
cd "$HOME\Desktop\validation_pipeline_thefuck16_deepseekv4pro_complex_v2"
.\scripts\prepare_session.ps1
.\scripts\stop_server.ps1
.\scripts\setup_existing_container.ps1
.\scripts\show_run_size.ps1
.\scripts\start_server.ps1
