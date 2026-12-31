"""Cloud OTA Control Plane & Virtual EV Simulator (FastAPI)."""

from __future__ import annotations

import asyncio
import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from crypto_utils import ensure_keypair, get_public_key_pem, sha256_hex, sign_manifest


BASE_DIR = Path(__file__).parent
STORAGE_DIR = BASE_DIR / "storage"
FIRMWARE_DIR = STORAGE_DIR / "firmware"
DB_PATH = STORAGE_DIR / "ota_cloud.db"
STATIC_DIR = BASE_DIR / "static"

STORAGE_DIR.mkdir(parents=True, exist_ok=True)
FIRMWARE_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)

ensure_keypair()

app = FastAPI(title="EV Secure OTA Cloud Control Plane", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS releases (
                id TEXT PRIMARY KEY,
                ecu_id TEXT NOT NULL,
                version TEXT NOT NULL,
                security_counter INTEGER NOT NULL,
                min_soc INTEGER NOT NULL,
                sha256 TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                filename TEXT NOT NULL,
                manifest_json TEXT NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                source TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL
            )
            """
        )
        conn.commit()


init_db()


# In-memory live state for Virtual EV Simulator and connected ECUs
ev_state: dict[str, Any] = {
    "gear": "PARK",          # PARK | DRIVE
    "soc": 85,               # 0 - 100 %
    "hv_contactor": "OPEN",  # OPEN | CLOSED
    "fault_mode": "none",    # none | tamper_bin | downgrade | bad_selftest
}

ecu_telemetry: dict[str, dict[str, Any]] = {
    "GATEWAY_RPI": {
        "ecu_id": "GATEWAY_RPI",
        "role": "Vehicle Gateway (TCU)",
        "slot": "linux",
        "version": "1.0.0",
        "security_counter": 1,
        "ota_state": "IDLE",
        "health": "ONLINE",
        "last_seen": 0.0,
    },
    "BMS_01": {
        "ecu_id": "BMS_01",
        "role": "Virtual BMS ECU (0.9\" OLED)",
        "slot": "ota_0",
        "version": "1.0.0",
        "security_counter": 1,
        "ota_state": "IDLE",
        "health": "WAITING",
        "soc_model": 85.0,
        "last_seen": 0.0,
    },
    "INV_01": {
        "ecu_id": "INV_01",
        "role": "Virtual Inverter ECU",
        "slot": "ota_0",
        "version": "1.0.0",
        "security_counter": 1,
        "ota_state": "IDLE",
        "health": "WAITING",
        "rpm_model": 0,
        "last_seen": 0.0,
    },
}

ws_clients: set[WebSocket] = set()


def add_audit_log(source: str, level: str, message: str) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO audit_logs (ts, source, level, message) VALUES (?, ?, ?, ?)",
            (time.time(), source, level, message),
        )
        conn.commit()


def get_recent_logs(limit: int = 40) -> list[dict[str, Any]]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT ts, source, level, message FROM audit_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        {"ts": r[0], "source": r[1], "level": r[2], "message": r[3]}
        for r in reversed(rows)
    ]


def get_latest_release(ecu_id: str) -> dict[str, Any] | None:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            """
            SELECT id, ecu_id, version, security_counter, min_soc, sha256, size_bytes, filename, manifest_json, created_at
            FROM releases WHERE ecu_id = ? ORDER BY created_at DESC LIMIT 1
            """,
            (ecu_id,),
        ).fetchone()
    if not row:
        return None
    return {
        "id": row[0],
        "ecu_id": row[1],
        "version": row[2],
        "security_counter": row[3],
        "min_soc": row[4],
        "sha256": row[5],
        "size_bytes": row[6],
        "filename": row[7],
        "manifest": json.loads(row[8]),
        "created_at": row[9],
    }


def list_releases() -> list[dict[str, Any]]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT id, ecu_id, version, security_counter, min_soc, sha256, size_bytes, created_at
            FROM releases ORDER BY created_at DESC LIMIT 20
            """
        ).fetchall()
    return [
        {
            "id": r[0],
            "ecu_id": r[1],
            "version": r[2],
            "security_counter": r[3],
            "min_soc": r[4],
            "sha256": r[5],
            "size_bytes": r[6],
            "created_at": r[7],
        }
        for r in rows
    ]


async def broadcast_state() -> None:
    if not ws_clients:
        return
    payload = json.dumps(
        {
            "type": "state_update",
            "ev_state": ev_state,
            "ecus": ecu_telemetry,
            "releases": list_releases(),
            "logs": get_recent_logs(35),
        }
    )
    dead: list[WebSocket] = []
    for ws in list(ws_clients):
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        ws_clients.discard(ws)


class EVStateUpdate(BaseModel):
    gear: str = Field(..., pattern="^(PARK|DRIVE)$")
    soc: int = Field(..., ge=0, le=100)
    fault_mode: str = Field("none", pattern="^(none|tamper_bin|downgrade|bad_selftest)$")


class TelemetryReport(BaseModel):
    ecu_id: str
    slot: str | None = None
    version: str | None = None
    security_counter: int | None = None
    ota_state: str | None = None
    health: str | None = None
    extra: dict[str, Any] | None = None


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/public-key", response_class=PlainTextResponse)
async def public_key() -> str:
    return get_public_key_pem()


@app.get("/api/status")
async def full_status() -> dict[str, Any]:
    return {
        "ev_state": ev_state,
        "ecus": ecu_telemetry,
        "releases": list_releases(),
        "logs": get_recent_logs(35),
    }


@app.get("/api/ev-state")
async def get_ev_state() -> dict[str, Any]:
    return ev_state


@app.post("/api/ev-state")
async def update_ev_state(body: EVStateUpdate) -> dict[str, Any]:
    ev_state["gear"] = body.gear
    ev_state["soc"] = body.soc
    ev_state["hv_contactor"] = "OPEN" if body.gear == "PARK" else "CLOSED"
    ev_state["fault_mode"] = body.fault_mode
    add_audit_log(
        "EV_SIM",
        "INFO",
        f"EV State updated -> Gear={body.gear}, SoC={body.soc}%, FaultMode={body.fault_mode}",
    )
    await broadcast_state()
    return ev_state


@app.post("/api/firmware/upload")
async def upload_firmware(
    ecu_id: str = Form(...),
    version: str = Form(...),
    security_counter: int = Form(...),
    min_soc: int = Form(30),
    force_bad_selftest: bool = Form(False),
    file: UploadFile = File(...),
) -> dict[str, Any]:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty firmware binary")

    release_id = str(uuid.uuid4())[:8]
    filename = f"{ecu_id}_v{version}_{release_id}.bin"
    (FIRMWARE_DIR / filename).write_bytes(raw)

    digest = sha256_hex(raw)
    manifest: dict[str, Any] = {
        "release_id": release_id,
        "ecu_id": ecu_id,
        "version": version,
        "security_counter": security_counter,
        "min_soc": min_soc,
        "sha256": digest,
        "size_bytes": len(raw),
        "force_bad_selftest": force_bad_selftest,
        "timestamp": int(time.time()),
    }
    manifest["signature"] = sign_manifest(manifest)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO releases (id, ecu_id, version, security_counter, min_soc, sha256, size_bytes, filename, manifest_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                release_id,
                ecu_id,
                version,
                security_counter,
                min_soc,
                digest,
                len(raw),
                filename,
                json.dumps(manifest),
                time.time(),
            ),
        )
        conn.commit()

    add_audit_log(
        "CLOUD",
        "INFO",
        f"Signed release {release_id} for {ecu_id} v{version} (counter={security_counter}, sha256={digest[:12]}...)",
    )
    await broadcast_state()
    return {"release_id": release_id, "manifest": manifest}


@app.get("/api/firmware/manifest/{ecu_id}")
async def get_manifest(ecu_id: str) -> dict[str, Any]:
    rel = get_latest_release(ecu_id)
    if not rel:
        raise HTTPException(status_code=404, detail=f"No release found for {ecu_id}")

    manifest = dict(rel["manifest"])
    # Optional downgrade attack simulation: present security_counter = 0 with stale signature
    if ev_state["fault_mode"] == "downgrade":
        manifest["security_counter"] = 0
        manifest["version"] = "0.9.0-downgrade"
    return manifest


@app.get("/api/firmware/download/{release_id}")
async def download_firmware(release_id: str) -> Response:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT filename FROM releases WHERE id = ?", (release_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Release not found")

    file_path = FIRMWARE_DIR / row[0]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Binary file missing")

    data = bytearray(file_path.read_bytes())
    if ev_state["fault_mode"] == "tamper_bin" and len(data) > 0:
        data[len(data) // 2] ^= 0xFF
        add_audit_log("ATTACK_SIM", "WARN", f"Tampered 1 byte in binary for release {release_id}")
        await broadcast_state()

    return Response(
        content=bytes(data),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{row[0]}"'},
    )


@app.post("/api/telemetry")
async def post_telemetry(report: TelemetryReport) -> dict[str, Any]:
    entry = ecu_telemetry.setdefault(
        report.ecu_id,
        {
            "ecu_id": report.ecu_id,
            "role": "Target ECU",
            "slot": "ota_0",
            "version": "1.0.0",
            "security_counter": 1,
            "ota_state": "IDLE",
            "health": "ONLINE",
        },
    )
    if report.slot is not None:
        entry["slot"] = report.slot
    if report.version is not None:
        entry["version"] = report.version
    if report.security_counter is not None:
        entry["security_counter"] = report.security_counter
    if report.ota_state is not None:
        entry["ota_state"] = report.ota_state
    if report.health is not None:
        entry["health"] = report.health
    if report.extra:
        entry.update(report.extra)
    entry["last_seen"] = time.time()

    if report.ota_state and report.ota_state not in ("IDLE", "ONLINE"):
        add_audit_log(
            report.ecu_id,
            "ERROR" if "FAIL" in report.ota_state or "ROLLBACK" in report.ota_state else "INFO",
            f"State={report.ota_state}, Slot={entry.get('slot')}, Ver={entry.get('version')}",
        )

    await broadcast_state()
    return {"ok": True}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    ws_clients.add(ws)
    try:
        await ws.send_text(
            json.dumps(
                {
                    "type": "state_update",
                    "ev_state": ev_state,
                    "ecus": ecu_telemetry,
                    "releases": list_releases(),
                    "logs": get_recent_logs(35),
                }
            )
        )
        while True:
            await asyncio.sleep(30)
    except WebSocketDisconnect:
        ws_clients.discard(ws)
    except Exception:
        ws_clients.discard(ws)

