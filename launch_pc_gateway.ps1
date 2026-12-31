$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

$LanIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.InterfaceAlias -notmatch "Loopback" -and $_.IPAddress -notmatch "^169\.254\." -and $_.PrefixOrigin -ne "WellKnown"
} | Select-Object -First 1 -ExpandProperty IPAddress)

Write-Host "Starting EV_OTA (PC as Cloud + RPi Gateway for Physical ESP32)..." -ForegroundColor Cyan
if ($LanIP) {
    Write-Host "Your PC LAN IP (set GATEWAY_HOST in esp32_ecu/include/config.h): $LanIP" -ForegroundColor Yellow
}

$GwVenv = Join-Path $Root "rpi_gateway\.venv"
if (-not (Test-Path $GwVenv)) {
    uv venv $GwVenv
    uv pip install --python (Join-Path $GwVenv "Scripts\python.exe") -r (Join-Path $Root "rpi_gateway\requirements.txt")
}

$GwPy = Join-Path $GwVenv "Scripts\python.exe"
$CloudPy = Join-Path $Root "cloud_server\.venv\Scripts\python.exe"

Write-Host "1. Cloud Server -> http://0.0.0.0:8000" -ForegroundColor Green
Start-Process -FilePath $CloudPy -ArgumentList "-m uvicorn main:app --host 0.0.0.0 --port 8000" -WorkingDirectory (Join-Path $Root "cloud_server")

Write-Host "2. PC-Hosted RPi Gateway -> http://0.0.0.0:8080" -ForegroundColor Green
Start-Process -FilePath $GwPy -ArgumentList "-m uvicorn gateway:app --host 0.0.0.0 --port 8080" -WorkingDirectory (Join-Path $Root "rpi_gateway")

Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:8000"

