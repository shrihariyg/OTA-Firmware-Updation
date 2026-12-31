# Connected EV Secure OTA System (Raspberry Pi + ESP32 + Dual OLED)

A software-first, hardware-minimal Over-the-Air (OTA) Firmware Update prototype for Connected Electric Vehicles, built using:
- **PC / Workstation:** Cloud OTA Control Plane (FastAPI + ECDSA P-256 + Web EV Simulator)
- **1× Raspberry Pi:** Vehicle Gateway / TCU + **1.3" I2C OLED**
- **2–3× ESP32s:** Dual-Bank A/B Target ECUs (`BMS_01` with **0.9" I2C OLED**, `INV_01` with onboard LED)

---

## 1. Run Cloud OTA Server (PC)
```bash
cd cloud_server
uv venv
uv pip install -r requirements.txt
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```
Open **http://localhost:8000** in your browser.

---

## 2. Run Raspberry Pi Vehicle Gateway
Wire the **1.3" OLED** to the Raspberry Pi (`3.3V`, `GND`, `SDA=GPIO2`, `SCL=GPIO3`), enable I2C (`sudo raspi-config`), and run:
```bash
cd rpi_gateway
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt luma.oled
export CLOUD_URL="http://<PC_IP>:8000"
uvicorn gateway:app --host 0.0.0.0 --port 8080
```
*(You can also run `rpi_gateway/gateway.py` on your PC for testing—it automatically falls back to console logging when the OLED hardware is absent.)*

---

## 3. Flash ESP32 Target ECUs
1. Edit `esp32_ecu/include/config.h` with your Wi-Fi credentials and Raspberry Pi IP (`GATEWAY_HOST`).
2. Wire the **0.9" OLED** to **ESP32 #1 (`BMS_01`)** (`3.3V`, `GND`, `SDA=GPIO21`, `SCL=GPIO22`).
3. Flash with PlatformIO:
   ```bash
   cd esp32_ecu
   pio run -e bms_ecu -t upload
   pio run -e inv_ecu -t upload
   ```
4. To build a `v2.0.0` OTA binary for upload in the Web Dashboard, bump `-DFW_VERSION=\"2.0.0\"`, `-DSECURITY_COUNTER=2`, and `-DBLINK_MS=250` in `platformio.ini`, run `pio run -e bms_ecu`, and upload `.pio/build/bms_ecu/firmware.bin` via **http://localhost:8000**.

