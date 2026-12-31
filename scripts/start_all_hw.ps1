$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

$LanIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.InterfaceAlias -notmatch "Loopback" -and $_.IPAddress -notmatch "^169\.254\." -and $_.PrefixOrigin -ne "WellKnown"
} | Select-Object -First 1 -ExpandProperty IPAddress)

Write-Host "Starting EV_OTA (Mode 2: All Hardware - PC Cloud + RPi + ESP32s)..." -ForegroundColor Cyan
$CloudDir = Join-Path $Root "src\cloud_server"
$CloudPy = Join-Path $CloudDir ".venv\Scripts\python.exe"

Write-Host "1. Cloud Server -> http://0.0.0.0:8000" -ForegroundColor Green
Start-Process -FilePath $CloudPy -ArgumentList "-m uvicorn main:app --host 0.0.0.0 --port 8000" -WorkingDirectory $CloudDir

if ($LanIP) {
    Write-Host "2. Run on Raspberry Pi via SSH:" -ForegroundColor Yellow
    Write-Host "   ssh pi@192.168.137.200 `"cd ~/ota/rpi_gateway && ./start.sh http://${LanIP}:8000`"" -ForegroundColor White
}
Write-Host "3. Power ON ESP32 #1 (BMS_01) and ESP32 #2 (INV_01) on the same Wi-Fi network." -ForegroundColor Yellow

Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:8000"
