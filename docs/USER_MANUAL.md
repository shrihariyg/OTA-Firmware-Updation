# User Manual: Connected EV Secure OTA Firmware Update System

This manual provides step-by-step instructions to wire, configure, run, and test the three-tier **Connected EV Secure Over-the-Air (OTA) Firmware Update System**.

---

## 1. System Overview & Components

| Tier | Hardware / Host | Role | Port / Interface |
| :--- | :--- | :--- | :--- |
| **Tier 1: OEM Cloud Control Plane** | PC / Workstation (`cloud_server/`) | FastAPI server, SQLite release DB, ECDSA P-256 manifest signer, WebSocket EV simulator & dashboard | HTTP / WS `:8000` |
| **Tier 2: Vehicle Gateway (TCU)** | Raspberry Pi 4 Model B (`rpi_gateway/`) | Verifies ECDSA P-256 signatures & SHA-256 hashes, enforces ISO 24089 preconditions, stages `.bin` files | HTTP `:8080`, optional 1.3" I2C OLED |
| **Tier 3: Target ECU #1 (`BMS_01`)** | ESP32-WROOM-32 (`esp32_bms_gyro/`) | Emulates Battery Management System with MPU-6050 gyro/accel + 0.91" SSD1306 OLED | Wi-Fi HTTP, I2C (`0x3C`, `0x68`), LED (`GPIO 2`) |
| **Tier 3: Target ECU #2 (`INV_01`)** | ESP32-WROOM-32 (`esp32_dash_13/`) | Emulates Traction Inverter / Instrument Cluster with 1.3" SH1106 EV Dashboard OLED | Wi-Fi HTTP, I2C (`0x3C`), LED (`GPIO 2`) |

---

## 2. Hardware Wiring & Pinouts

### ESP32 #1 (`BMS_01` — `esp32_bms_gyro`)
- **0.91" SSD1306 OLED (`0x3C`) & MPU-6050 (`0x68`):**
  - `VCC` → `3.3V`
  - `GND` → `GND`
  - `SDA` → `GPIO 21`
  - `SCL` → `GPIO 22`
- **Status LED:** Onboard LED on `GPIO 2`

### ESP32 #2 (`INV_01` — `esp32_dash_13`)
- **1.3" SH1106 OLED (`0x3C`):**
  - `VCC` → `3.3V`
  - `GND` → `GND`
  - `SDA` → `GPIO 21`
  - `SCL` → `GPIO 22`
- **Status LED:** Onboard LED on `GPIO 2`

### Raspberry Pi 4B (`rpi_gateway` — Optional 1.3" OLED)
- `VCC` → `3.3V`, `GND` → `GND`, `SDA` → `GPIO 2`, `SCL` → `GPIO 3` (enable I2C via `sudo raspi-config`).
- If no OLED is attached, `oled_display.py` automatically falls back to console logging.

---

## 3. Network & Configuration Setup

1. Connect the **PC**, **Raspberry Pi**, and both **ESP32s** to the same local Wi-Fi network or Windows Mobile Hotspot (e.g., PC at `192.168.137.1`, Raspberry Pi at `192.168.137.200`).
2. Update `WIFI_SSID`, `WIFI_PASSWORD`, and `GATEWAY_HOST` in:
   - `esp32_bms_gyro/config.h`
   - `esp32_dash_13/config.h`

---

## 4. Startup Procedure

### Step 1: Start the Cloud OTA Server (PC)
```powershell
cd cloud_server
uv venv
uv pip install -r requirements.txt
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```
Open **`http://localhost:8000`** in your browser.

### Step 2: Start the Vehicle Gateway (Raspberry Pi)
Copy `rpi_gateway/` to the Raspberry Pi and run:
```bash
cd rpi_gateway
chmod +x start.sh
./start.sh http://<PC_LAN_IP>:8000
```
*(For PC-only testing without a Raspberry Pi, run `.\launch_pc_gateway.ps1` from the project root.)*

### Step 3: Flash the ESP32 Target ECUs
1. Open `esp32_bms_gyro/esp32_bms_gyro.ino` and `esp32_dash_13/esp32_dash_13.ino` in Arduino IDE.
2. Select **ESP32 Dev Module** and set **Partition Scheme** to **`Minimal SPIFFS (1.9MB APP with OTA/190KB SPIFFS)`** (`esp32:esp32:esp32:PartitionScheme=min_spiffs`).
3. Flash `v1.0.0` (`SECURITY_COUNTER 1`, `UI_THEME 1`) to each board.
4. *(Optional)* To batch-compile `v1.0.0`, `v2.0.0`, and `v3.0.0` `.bin` artifacts using `arduino-cli`, run:
   ```powershell
   .\build_all_firmwares.ps1
   ```

---

## 5. Operating the Web Control Plane (`http://localhost:8000`)

- **Panel 1 — Virtual EV Precondition & Attack Simulator:**
  - Toggle **Vehicle Gear** (`PARK` / `DRIVE`), **Battery SoC (%)**, and **Fault Mode** (`None`, `Tamper Binary`, `Downgrade Attack`, `Bad Self-Test`), then click **Apply EV Simulator State**.
- **Panel 2 — Sign & Publish Firmware Release:**
  - Choose **Target ECU** (`BMS_01` or `INV_01`), set **Semantic Version**, **Anti-Rollback Security Counter** (must be strictly greater than the ECU's current counter), and **Required Min SoC (%)**, select a compiled `.bin`, and click **Sign (ECDSA P-256) & Publish**.
- **Panel 3 — Live Vehicle & ECU Fleet Status:**
  - Confirms `GATEWAY_RPI` (`ONLINE`), `BMS_01`, and `INV_01` active slot (`ota_0` / `ota_1`), version, counter, and state (`IDLE`, `COMMITTED`, `ROLLBACK_TO_OTA_0`).
- **Panel 4 — Real-Time Security & OTA Audit Log:**
  - Streams timestamped Cloud, Gateway, and ECU events over WebSocket.

---

## 6. Verification & Fault-Injection Scenarios

1. **Nominal A/B OTA Upgrade:**
   - Set `Gear = PARK`, `SoC >= 30%`, `Fault Mode = None`.
   - Upload `v2.0.0` with `security_counter = 2`.
   - Observe OLED transition: `DOWNLOADING` → `SHA OK! REBOOTING` → `SELF-TEST` → `COMMITTED` on the alternate slot (`ota_1`) with the updated UI theme.
2. **ISO 24089 Safe-State Gate:**
   - Set `Gear = DRIVE` (or `SoC < 30%`) and publish an update.
   - Gateway blocks delivery (`BLOCKED: DRIVING` / `BLOCKED: LOW SOC`) until `PARK` and `SoC >= 30%` are restored.
3. **Tampered Binary Attack:**
   - Set `Fault Mode = Tamper Binary` and publish a `.bin`.
   - Gateway detects the SHA-256 mismatch (`SHA_FAIL_<ECU>`) and rejects staging.
4. **Downgrade / Anti-Rollback Attack:**
   - Set `Fault Mode = Downgrade Attack` (`security_counter = 0` without re-signing).
   - Gateway rejects the forged manifest (`SIG_FAIL_<ECU>`), and ECUs also enforce `new_counter > stored_counter` in NVS.
5. **Automated A/B Boot Rollback:**
   - Flash/publish a build with `FORCE_BAD_SELFTEST 1` and a higher `SECURITY_COUNTER`.
   - The ECU boots the candidate slot in `PENDING_VERIFY`, fails the 5-second self-test, and automatically reverts to the prior working slot (`ROLLBACK_TO_OTA_0`).

---

## 7. Troubleshooting

- **Resetting the ESP32 NVS Anti-Rollback Counter:** In Arduino IDE, set **Tools → Erase All Flash Before Sketch Upload → Enabled**, upload `v1.0.0` once to reset `sec_counter` to `1`, then switch it back to **Disabled**.
- **Gateway Cannot Reach Cloud:** Verify Windows Firewall allows inbound TCP on port `8000` and that `start.sh` was launched with the PC's current LAN/hotspot IP.
- **ECUs Cannot Reach Gateway:** Confirm `GATEWAY_HOST` in `config.h` matches the Raspberry Pi's IP (`192.168.137.200` by default) and both are on the same 2.4 GHz Wi-Fi network.

