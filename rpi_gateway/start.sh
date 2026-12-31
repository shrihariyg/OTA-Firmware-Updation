#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

# Usage: ./start.sh [CLOUD_URL]
# Example: ./start.sh http://192.168.1.102:8000
if [ -n "$1" ]; then
  export CLOUD_URL="$1"
else
  export CLOUD_URL="${CLOUD_URL:-http://192.168.1.102:8000}"
fi

if [ ! -f ".venv/bin/uvicorn" ]; then
  echo "[RPi Gateway] Creating Python virtual environment..."
  rm -rf .venv
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
fi

RPI_IP=$(hostname -I | awk '{print $1}')
echo "=========================================="
echo " RPi Vehicle Gateway (Port 8080)"
echo " RPi LAN IP  : ${RPI_IP:-unknown}"
echo " Cloud URL   : ${CLOUD_URL}"
echo " Set GATEWAY_HOST=\"${RPI_IP}\" in ESP32 config.h"
echo "=========================================="

exec .venv/bin/uvicorn gateway:app --host 0.0.0.0 --port 8080

