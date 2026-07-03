$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

.\scripts\prepare_session.ps1

$env:RUN_CONFIG = "$ROOT\config\run_config.json"
$env:GAPGPT_API_KEY = Read-Host "Paste API key"

function Invoke-Checked {
    param([string]$Label, [scriptblock]$Command)
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$Label failed with exit code $LASTEXITCODE" }
}

Invoke-Checked "model_test_t0p0" { python -c "import os,json; from pathlib import Path; from openai import OpenAI; cfg=json.loads(Path(os.environ['RUN_CONFIG']).read_text(encoding='utf-8-sig')); c=OpenAI(api_key=os.environ['GAPGPT_API_KEY'], base_url=cfg['provider_base_url'], timeout=160, max_retries=0); r=c.responses.create(model=cfg['model'], input='Reply only OK.', temperature=0.0); print('MODEL_API_OK_T0P0'); print(getattr(r,'output_text','') or str(r)[:300])" }

Start-Sleep -Seconds 20

Invoke-Checked "model_test_t0p7" { python -c "import os,json; from pathlib import Path; from openai import OpenAI; cfg=json.loads(Path(os.environ['RUN_CONFIG']).read_text(encoding='utf-8-sig')); c=OpenAI(api_key=os.environ['GAPGPT_API_KEY'], base_url=cfg['provider_base_url'], timeout=160, max_retries=0); r=c.responses.create(model=cfg['model'], input='Reply only OK.', temperature=0.7); print('MODEL_API_OK_T0P7'); print(getattr(r,'output_text','') or str(r)[:300])" }

Write-Host "MODEL_API_OK"
Write-Host "OK"
