# Connected EV Secure OTA System (Raspberry Pi + ESP32 + Dual OLED)

A three-tier Over-the-Air (OTA) Firmware Update prototype for Connected Electric Vehicles, built using:
- **PC / Workstation (`src/cloud_server/`):** Cloud OTA Control Plane (FastAPI + ECDSA P-256 + Web EV Simulator)
- **Raspberry Pi (`src/rpi_gateway/`):** Vehicle Gateway / TCU + **1.3" I2C OLED** (with console fallback)
- **Dual ESP32s (`src/esp32_bms_gyro/`, `src/esp32_dash_13/`):** Dual-Bank A/B Target ECUs (`BMS_01` with MPU-6050 & 0.91" OLED, `INV_01` with 1.3" Dashboard OLED)
- **Virtual ECU Simulator (`src/sim/sim_ecus.py`):** Full-PC simulation without hardware

---

## Architecture & Secure OTA Flow

![EV Secure OTA Architecture Flow](docs/ota_architecture_flow.jpg)

1. **Cloud Upload & Sign (`src/cloud_server/`):** Computes the `SHA-256` digest of the uploaded `.bin` and signs the canonical JSON manifest (`version`, `security_counter`, `min_soc`, `sha256`) using **ECDSA P-256**.
2. **Gateway Verify & Stage (`src/rpi_gateway/`):** Verifies the ECDSA signature with the pinned Cloud public key and checks the downloaded binary's `SHA-256` before staging; rejects tampered or forged releases (`SIG_FAIL_<ECU>`, `SHA_FAIL_<ECU>`).
3. **ISO 24089 Safe-State Gate:** On each ECU poll, blocks delivery (`BLOCKED: DRIVING / LOW SOC`) unless `gear == PARK` and `SoC >= min_soc`.
4. **ECU Flash Safely (`src/esp32_*`):** Enforces NVS monotonic anti-rollback (`security_counter > stored_counter`), streams 1024-byte chunks to the inactive A/B slot (`ota_0` / `ota_1`) with running `mbedTLS` `SHA-256` verification, and restarts.
5. **Boot Self-Test (`PENDING_VERIFY`):** Runs a 5-second health check on the new slot—commits (`VALID`) on pass, or automatically rolls back (`ROLLBACK_TO_OTA_0`) on failure or crash.

---

## Project Structure
- `src/` — Cloud server, Raspberry Pi gateway, ESP32 sketches, and virtual ECU simulator
- `scripts/` — PowerShell startup and firmware build scripts
- `docs/` — Blueprint, handover report, user manual, report PDF, IEEE paper, presentation PPTX, and demo commands
- `papers/` — Reference papers
- `artifacts/` — Compiled `.bin` firmwares and LaTeX archive

---

## Quickstart Demo Modes (PowerShell from Repo Root)
1. **Complete Simulation (No Hardware):** `.\scripts\start_sim_no_hw.ps1`
2. **All Hardware (PC Cloud + Physical RPi + Physical ESP32s):** `.\scripts\start_all_hw.ps1`
3. **PC-Simulated Gateway + Physical ESP32s:** `.\scripts\launch_pc_gateway.ps1`

Open **http://127.0.0.1:8000** in your browser.

---

## Build All 6 Demo Firmware Binaries
```powershell
.\scripts\build_all_firmwares.ps1
```
Outputs `BMS_01_v*.bin` and `INV_01_v*.bin` into `artifacts\compiled_firmwares\`.
