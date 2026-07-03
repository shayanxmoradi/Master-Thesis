$ErrorActionPreference = "SilentlyContinue"
Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | ForEach-Object {
    Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
}
$ErrorActionPreference = "Stop"
Write-Host "port_8000_cleared"
