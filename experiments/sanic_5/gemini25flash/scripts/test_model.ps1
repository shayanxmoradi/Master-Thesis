$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

.\scripts\prepare_session.ps1

$env:RUN_CONFIG = "$ROOT\config\run_config.json"
$env:GAPGPT_API_KEY = Read-Host "Paste API key"

$TestFile = Join-Path $env:TEMP "model_preflight_gemini25flash.py"
@'
import json, os, sys
from pathlib import Path
from openai import OpenAI

cfg = json.loads(Path(os.environ["RUN_CONFIG"]).read_text(encoding="utf-8-sig"))
client = OpenAI(api_key=os.environ["GAPGPT_API_KEY"], base_url=cfg["provider_base_url"], timeout=160, max_retries=0)

def text_from_response(r):
    t = getattr(r, "output_text", None)
    if t:
        return t
    try:
        return r.choices[0].message.content or ""
    except Exception:
        return str(r)[:300]

def call(temp):
    try:
        return client.responses.create(model=cfg["model"], input="Reply only OK.", temperature=temp)
    except Exception as e:
        msg = str(e).lower()
        if any(x in msg for x in ["responses", "endpoint", "not found", "unsupported", "unknown url", "404"]):
            return client.chat.completions.create(model=cfg["model"], messages=[{"role":"user","content":"Reply only OK."}], temperature=temp)
        raise

for label, temp in [("T0P0", 0.0), ("T0P7", 0.7)]:
    r = call(temp)
    print(f"MODEL_API_OK_{label}")
    print(text_from_response(r))

print("MODEL_API_OK")
print("OK")
'@ | Set-Content -Path $TestFile -Encoding UTF8

python $TestFile
if ($LASTEXITCODE -ne 0) { throw "model test failed with exit code $LASTEXITCODE" }
