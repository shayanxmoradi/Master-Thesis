Sanic bug 5 full C0-C4 package for gemini-2.5-flash.

Case ID: sanic_5_gemini25flash_full_c4_40_v1
Project: sanic
Bug ID: 5
Target file: sanic/log.py
Model: gemini-2.5-flash
Provider base URL: GapGPT-compatible endpoint from config/run_config.json

Run order

Window 1
cd "$HOME\Desktop\validation_pipeline_sanic_5_gemini25flash_full_c4_40_v1"
.\scripts\prepare_session.ps1
.\scripts\stop_server.ps1
.\scripts\setup_existing_container.ps1
.\scripts\show_run_size.ps1
.\scripts\start_server.ps1

Window 2
cd "$HOME\Desktop\validation_pipeline_sanic_5_gemini25flash_full_c4_40_v1"
.\scripts\prepare_session.ps1
.\scripts\check_server.ps1
.\scripts\test_model.ps1
.\scripts\run_all.ps1

Continue to run_all.ps1 only after test_model.ps1 prints both temperature checks and final OK.
