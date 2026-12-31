$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

$LanIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.InterfaceAlias -notmatch "Loopback" -and $_.IPAddress -notmatch "^169\.254\." -and $_.PrefixOrigin -ne "WellKnown"
} | Select-Object -First 1 -ExpandProperty IPAddress)

Write-Host "Starting EV_OTA (Mode 3: PC Cloud + PC-Hosted Gateway for Physical ESP32s)..." -ForegroundColor Cyan
if ($LanIP) {
    Write-Host "Your PC LAN IP (set GATEWAY_HOST in src\esp32_*\config.h): $LanIP" -ForegroundColor Yellow
}

$CloudDir = Join-Path $Root "src\cloud_server"
$GwDir = Join-Path $Root "src\rpi_gateway"
$GwVenv = Join-Path $GwDir ".venv"
if (-not (Test-Path $GwVenv)) {
    uv venv $GwVenv
    uv pip install --python (Join-Path $GwVenv "Scripts\python.exe") -r (Join-Path $GwDir "requirements.txt")
}

$GwPy = Join-Path $GwVenv "Scripts\python.exe"
$CloudPy = Join-Path $CloudDir ".venv\Scripts\python.exe"

Write-Host "1. Cloud Server -> http://0.0.0.0:8000" -ForegroundColor Green
Start-Process -FilePath $CloudPy -ArgumentList "-m uvicorn main:app --host 0.0.0.0 --port 8000" -WorkingDirectory $CloudDir

Write-Host "2. PC-Hosted RPi Gateway -> http://0.0.0.0:8080" -ForegroundColor Green
Start-Process -FilePath $GwPy -ArgumentList "-m uvicorn gateway:app --host 0.0.0.0 --port 8080" -WorkingDirectory $GwDir

Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:8000"
