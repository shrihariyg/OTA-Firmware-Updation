$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "Starting EV_OTA (Mode 1: Complete PC Simulation - No Hardware)..." -ForegroundColor Cyan

$CloudDir = Join-Path $Root "src\cloud_server"
$GwDir = Join-Path $Root "src\rpi_gateway"
$CloudPy = Join-Path $CloudDir ".venv\Scripts\python.exe"
$GwVenv = Join-Path $GwDir ".venv"
if (-not (Test-Path $GwVenv)) {
    uv venv $GwVenv
    uv pip install --python (Join-Path $GwVenv "Scripts\python.exe") -r (Join-Path $GwDir "requirements.txt")
}
$GwPy = Join-Path $GwVenv "Scripts\python.exe"
$SimScript = Join-Path $Root "src\sim\sim_ecus.py"

Write-Host "1. Cloud Server         -> http://127.0.0.1:8000" -ForegroundColor Green
Start-Process -FilePath $CloudPy -ArgumentList "-m uvicorn main:app --host 0.0.0.0 --port 8000" -WorkingDirectory $CloudDir

Start-Sleep -Seconds 1
Write-Host "2. Simulated Gateway    -> http://127.0.0.1:8080" -ForegroundColor Green
Start-Process -FilePath $GwPy -ArgumentList "-m uvicorn gateway:app --host 0.0.0.0 --port 8080" -WorkingDirectory $GwDir

Start-Sleep -Seconds 1
Write-Host "3. Simulated ECUs       -> BMS_01 & INV_01 polling Gateway" -ForegroundColor Green
Start-Process -FilePath $GwPy -ArgumentList "`"$SimScript`"" -WorkingDirectory (Join-Path $Root "src\sim")

Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:8000"
Write-Host "Ready for demo at http://127.0.0.1:8000" -ForegroundColor Yellow
