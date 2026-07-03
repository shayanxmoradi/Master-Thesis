$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

.\scripts\prepare_session.ps1

$env:RUN_CONFIG = "$ROOT\config\run_config.json"
$env:GAPGPT_API_KEY = Read-Host "Paste API key"

$ok = $false
$wait = 20
for ($i = 1; $i -le 4; $i++) {
    python -c "import os,json; from pathlib import Path; from openai import OpenAI; cfg=json.loads(Path(os.environ['RUN_CONFIG']).read_text(encoding='utf-8-sig')); c=OpenAI(api_key=os.environ['GAPGPT_API_KEY'], base_url=cfg['provider_base_url'], timeout=180, max_retries=0); r=c.chat.completions.create(model=cfg['model'], messages=[{'role':'user','content':'Reply only OK.'}]); print('MODEL_API_OK_BASE'); print(r.choices[0].message.content or str(r)[:300])"
    if ($LASTEXITCODE -eq 0) {
        $ok = $true
        break
    }
    if ($i -lt 4) {
        Write-Host "test_retry=$i wait=$wait"
        Start-Sleep -Seconds $wait
        $wait = [Math]::Min($wait * 2, 90)
    }
}

if (!$ok) { throw "model_test failed" }

Write-Host "MODEL_API_OK"
Write-Host "OK"
