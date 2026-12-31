# Connected EV Secure OTA System (Raspberry Pi + ESP32 + Dual OLED)

A three-tier Over-the-Air (OTA) Firmware Update prototype for Connected Electric Vehicles, built using:
- **PC / Workstation (`src/cloud_server/`):** Cloud OTA Control Plane (FastAPI + ECDSA P-256 + Web EV Simulator)
- **Raspberry Pi (`src/rpi_gateway/`):** Vehicle Gateway / TCU + **1.3" I2C OLED** (with console fallback)
- **Dual ESP32s (`src/esp32_bms_gyro/`, `src/esp32_dash_13/`):** Dual-Bank A/B Target ECUs (`BMS_01` with MPU-6050 & 0.91" OLED, `INV_01` with 1.3" Dashboard OLED)
- **Virtual ECU Simulator (`src/sim/sim_ecus.py`):** Full-PC simulation without hardware

---

## Project Structure
- `src/` — Cloud server, Raspberry Pi gateway, ESP32 sketches, and virtual ECU simulator
- `scripts/` — PowerShell startup and firmware build scripts
- `docs/` — Blueprint, handover report, user manual, and demo commands
- `papers/` — IEEE paper source/PDF and reference papers
- `artifacts/` — Compiled `.bin` firmwares, LaTeX archive, and diagrams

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
