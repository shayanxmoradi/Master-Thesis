param(
    [switch]$InstallMissing
)

$ErrorActionPreference = "Stop"

$ROOT = Split-Path -Parent $PSScriptRoot
cd $ROOT

$env:RUN_CONFIG = "$ROOT\config\run_config.json"

New-Item -ItemType Directory -Force -Path ".\reports" | Out-Null

python -m py_compile ".\src\server.py"
python -m py_compile ".\src\runner.py"

$hostCheck = @'
import importlib, sys
mods = ["openai", "fastmcp", "httpx", "pandas", "openpyxl"]
missing = []
for m in mods:
    try:
        importlib.import_module(m)
        print("host_ok", m)
    except Exception:
        print("host_missing", m)
        missing.append(m)
sys.exit(1 if missing else 0)
'@

$hostFile = ".\reports\host_package_check.py"
$hostCheck | Set-Content $hostFile -Encoding UTF8
python $hostFile
$hostMissing = $LASTEXITCODE -ne 0

if ($hostMissing) {
    if ($InstallMissing) {
        python -m pip install -r requirements-host.txt
    } else {
        Write-Host "host_packages_missing"
        Write-Host "Run this only if installation is allowed:"
        Write-Host ".\scripts\setup_existing_container.ps1 -InstallMissing"
        return
    }
}

docker start bip38 | Out-Host

docker exec bip38 /bin/sh -lc "python --version && git --version && python -m pip --version"

docker exec bip38 /bin/sh -lc "python - <<'PY'
import importlib, sys
mods = ['pytest','pylint','radon','lizard']
missing = []
for m in mods:
    try:
        importlib.import_module(m)
        print('container_ok', m)
    except Exception:
        print('container_missing', m)
        missing.append(m)
sys.exit(1 if missing else 0)
PY"
$containerMissing = $LASTEXITCODE -ne 0

if ($containerMissing) {
    if ($InstallMissing) {
        docker exec bip38 /bin/sh -lc "python -m pip install pytest pylint radon lizard python-gettext"
    } else {
        Write-Host "container_packages_missing"
        Write-Host "Run this only if installation is allowed:"
        Write-Host ".\scripts\setup_existing_container.ps1 -InstallMissing"
        return
    }
}

Write-Host "setup_done"
