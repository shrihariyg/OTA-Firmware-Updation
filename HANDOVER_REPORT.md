# Project Handover Report: Connected EV Secure OTA Firmware Update System

**Project Workspace:** `g:\Python\eMOB`  
**Date:** 2026-11-26  
**Architecture:** Software-First, Hardware-Minimal Testbed (PC Cloud + 1× Raspberry Pi + 2–3× ESP32 + Dual I2C OLEDs)

---

## 1. Executive Summary & Architectural Pivot

The original blueprint in [secure_ev_ota_project_blueprint.md](file:///g:/Python/eMOB/secure_ev_ota_project_blueprint.md) targeted a Raspberry Pi 3B + STM32 + physical CAN bus (`MCP2515`/`SN65HVD230`) setup. Based on available hardware (**1× Raspberry Pi**, **2–3× ESP32 DevKits**, **1× 1.3" I2C OLED**, **1× 0.9" I2C OLED**, and no external sensors, motor drivers, or CAN transceivers), the system was redesigned and scaffolded as a **software-first testbed** (documented in **Section 18** of the blueprint).

- **Vehicle Bus Replacement:** Physical CAN is replaced by a local Wi-Fi IP/HTTP staging bus between the Raspberry Pi Gateway and ESP32 Target ECUs.
- **Physical Sensor Replacement:** Vehicle state (`gear`: `PARK`/`DRIVE`, `soc`: `0–100%`) and attack/fault conditions (`tamper_bin`, `downgrade`, `bad_selftest`) are driven in software from the Cloud Web Dashboard.
- **Visual Hardware Feedback:**
  - **1.3" I2C OLED** on the Raspberry Pi acts as the Vehicle Instrument Cluster / Gateway Monitor.
  - **0.9" I2C OLED** on ESP32 #1 (`BMS_01`) displays live ECU slot (`ota_0`/`ota_1`), firmware version, security counter, and OTA state.

---

## 2. Deliverables & File Inventory

| Component | File | Purpose |
| :--- | :--- | :--- |
| **Documentation** | [README.md](file:///g:/Python/eMOB/README.md) | Quickstart setup and run commands for PC, RPi, and ESP32 |
| **Blueprint** | [secure_ev_ota_project_blueprint.md](file:///g:/Python/eMOB/secure_ev_ota_project_blueprint.md) | Research blueprint + **Section 18** (RPi + ESP32 + Dual OLED adaptation) |
| **Cloud Server** | [cloud_server/main.py](file:///g:/Python/eMOB/cloud_server/main.py) | FastAPI control plane, SQLite DB (`ota_cloud.db`), WebSocket state broadcast, EV simulator & fault-injection endpoints |
| **Cloud Crypto** | [cloud_server/crypto_utils.py](file:///g:/Python/eMOB/cloud_server/crypto_utils.py) | ECDSA P-256 keypair management (`cloud_server/keys/`), canonical manifest signing/verification, SHA-256 |
| **Web Dashboard** | [cloud_server/static/index.html](file:///g:/Python/eMOB/cloud_server/static/index.html) | Browser UI for EV precondition toggles, fault injection, `.bin` upload/signing, live ECU fleet view, and audit log |
| **Cloud Deps** | [cloud_server/requirements.txt](file:///g:/Python/eMOB/cloud_server/requirements.txt) | Python dependencies (`fastapi`, `uvicorn`, `cryptography`, `pydantic`, `python-multipart`) |
| **RPi Gateway** | [rpi_gateway/gateway.py](file:///g:/Python/eMOB/rpi_gateway/gateway.py) | Polls Cloud manifests, verifies ECDSA P-256 & SHA-256, enforces ISO 24089 preconditions, stages `.bin` files, and serves ECUs on port `8080` |
| **RPi OLED** | [rpi_gateway/oled_display.py](file:///g:/Python/eMOB/rpi_gateway/oled_display.py) | Drives 1.3" I2C OLED (`SH1106`/`SSD1306` via `luma.oled`) with automatic console fallback when hardware is absent |
| **RPi Deps** | [rpi_gateway/requirements.txt](file:///g:/Python/eMOB/rpi_gateway/requirements.txt) | Gateway Python dependencies (`fastapi`, `uvicorn`, `httpx`, `cryptography`, `pillow`; `luma.oled` for RPi) |
| **ECU Build** | [esp32_ecu/platformio.ini](file:///g:/Python/eMOB/esp32_ecu/platformio.ini) | PlatformIO environments `bms_ecu` (`BMS_01`, `HAS_OLED=1`) and `inv_ecu` (`INV_01`, `HAS_OLED=0`) |
| **ECU Partitions** | [esp32_ecu/partitions.csv](file:///g:/Python/eMOB/esp32_ecu/partitions.csv) | 4 MB flash map: `nvs`, `otadata`, `phy_init`, `ota_0` (1.5 MB), `ota_1` (1.5 MB) |
| **ECU Config** | [esp32_ecu/include/config.h](file:///g:/Python/eMOB/esp32_ecu/include/config.h) | Wi-Fi credentials, RPi Gateway IP/port (`8080`), I2C OLED pins (`SDA=21`, `SCL=22`), `FORCE_BAD_SELFTEST` flag |
| **ECU Firmware** | [esp32_ecu/src/main.cpp](file:///g:/Python/eMOB/esp32_ecu/src/main.cpp) | A/B OTA streaming (`Update`), SHA-256 check (`mbedtls`), NVS anti-rollback counter (`Preferences`), 5s boot self-test & `esp_ota_ops` rollback, 0.9" OLED UI |

---

## 3. Security & Reliability Mechanisms Implemented

1. **Manifest Authentication (Cloud & Gateway):**
   - `cloud_server/crypto_utils.py` generates an ECDSA P-256 keypair (`ota_signing_private.pem` / `ota_signing_public.pem`) and signs canonical manifest JSON (`ECDSA(SHA256)`).
   - `rpi_gateway/gateway.py` fetches `/api/public-key` and verifies both the manifest signature and the downloaded binary's SHA-256 before staging.
2. **ISO 24089 Safe-State Gating:**
   - `rpi_gateway/gateway.py` (`/api/ecu/{ecu_id}/poll`) blocks ECU update delivery unless `gear == "PARK"` and `soc >= manifest.min_soc` (default `30%`).
3. **ECU Integrity & Anti-Rollback:**
   - `esp32_ecu/src/main.cpp` persists `sec_counter` in NVS (`ota_sec` namespace) and rejects any manifest with `security_counter <= storedCounter`.
   - Incoming firmware is streamed to the inactive A/B partition while computing a running `mbedtls_sha256` digest; mismatches abort `Update` before rebooting.
4. **Automated A/B Rollback:**
   - On boot in `ESP_OTA_IMG_PENDING_VERIFY` state, `runBootSelfTest()` runs a 5-second verification window.
   - If `FORCE_BAD_SELFTEST` is `0`, it calls `esp_ota_mark_app_valid_cancel_rollback()`.
   - If `FORCE_BAD_SELFTEST` is `1` (or if the app crashes/WDT resets before committing), it calls `esp_ota_mark_app_invalid_rollback_and_reboot()` to revert to the prior working slot.

---

## 4. Verification Status & Known Gaps

### Verified in This Session
- **Cloud Server:** Created `cloud_server/.venv` via `uv`, installed `cloud_server/requirements.txt`, imported `main` and `crypto_utils`, and verified ECDSA P-256 + SHA-256 manifest signing/verification round-trip (`Cloud crypto & FastAPI app OK`).
- **Raspberry Pi Gateway:** Compiled `rpi_gateway/gateway.py` and `rpi_gateway/oled_display.py` with `python -m py_compile` (`Gateway syntax OK`).

### Pending Hardware / Field Verification (Not Run Here)
- **ESP32 Compilation & Flashing:** PlatformIO (`pio`) is not installed in this Windows environment, so `esp32_ecu/src/main.cpp` has not yet been compiled or flashed to physical ESP32 boards.
- **End-to-End Live Hardware Run:** Live Wi-Fi communication between PC, Raspberry Pi, and ESP32s, as well as physical rendering on the 1.3" and 0.9" OLEDs, must be verified on the target hardware.
- **Optional Enhancement:** Currently, ECDSA signature verification is performed at the Cloud and Raspberry Pi Gateway, while the ESP32 performs SHA-256 + NVS anti-rollback verification. If end-to-end ECU-side ECDSA verification is desired for defense/viva, `mbedtls_pk_verify` with the embedded PEM public key can be added to `esp32_ecu/src/main.cpp`.

---

## 5. Operator Runbook & Demo Checklist

### Step 1: Start Cloud Server (PC)
```powershell
cd g:\Python\eMOB\cloud_server
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```
Open `http://localhost:8000` in a browser.

### Step 2: Start Vehicle Gateway (Raspberry Pi)
Wire the 1.3" OLED (`3.3V`, `GND`, `SDA=GPIO2`, `SCL=GPIO3`), enable I2C, and run:
```bash
cd rpi_gateway
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt luma.oled
export CLOUD_URL="http://<PC_IP>:8000"
uvicorn gateway:app --host 0.0.0.0 --port 8080
```

### Step 3: Configure & Flash ESP32s
1. Update `WIFI_SSID`, `WIFI_PASSWORD`, and `GATEWAY_HOST` in [esp32_ecu/include/config.h](file:///g:/Python/eMOB/esp32_ecu/include/config.h).
2. Wire the 0.9" OLED to ESP32 #1 (`3.3V`, `GND`, `SDA=GPIO21`, `SCL=GPIO22`).
3. Flash `bms_ecu` (ESP32 #1) and `inv_ecu` (ESP32 #2) via PlatformIO:
   ```bash
   cd esp32_ecu
   pio run -e bms_ecu -t upload
   pio run -e inv_ecu -t upload
   ```

### Step 4: Recommended Demo Scenarios
1. **Normal A/B Update:** Build `v2.0.0` (`-DFW_VERSION=\"2.0.0\"`, `-DSECURITY_COUNTER=2`, `-DBLINK_MS=250`), upload `.pio/build/bms_ecu/firmware.bin` at `http://localhost:8000`, and observe the 0.9" OLED flip from `ota_0` to `ota_1` and the onboard LED blink faster.
2. **ISO 24089 Safe-State Gate:** Set Gear to `DRIVE` (or SoC `< 30%`) in the Web UI and verify the Gateway blocks the update (`BLOCKED: DRIVING`).
3. **Tampered Binary Attack:** Enable `Tamper Binary` in the Web UI; verify the Gateway/ECU detects the SHA-256 mismatch and rejects the image.
4. **Downgrade Attack:** Enable `Downgrade Attack` (`security_counter=0`); verify the ECU rejects it via NVS anti-rollback.
5. **Automated Rollback:** Build a test binary with `-DFORCE_BAD_SELFTEST=1` and higher `SECURITY_COUNTER`; upload and observe the ECU boot into the candidate slot, fail the 5-second self-test, and automatically revert to the previous slot.

