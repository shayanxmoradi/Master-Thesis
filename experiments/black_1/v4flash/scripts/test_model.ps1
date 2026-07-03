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

Invoke-Checked "model_test_base" { python -c "import os,json; from pathlib import Path; from openai import OpenAI; cfg=json.loads(Path(os.environ['RUN_CONFIG']).read_text(encoding='utf-8-sig')); c=OpenAI(api_key=os.environ['GAPGPT_API_KEY'], base_url=cfg['provider_base_url'], timeout=160, max_retries=0); r=c.chat.completions.create(model=cfg['model'], messages=[{'role':'user','content':'Reply only OK.'}]); print('MODEL_API_OK_BASE'); print(r.choices[0].message.content or str(r)[:300])" }

Write-Host "MODEL_API_OK"
Write-Host "OK"
