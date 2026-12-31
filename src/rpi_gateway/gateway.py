"""Raspberry Pi Vehicle Gateway (TCU) with ISO 24089 Gating & 1.3" OLED."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from oled_display import GatewayOLED

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("rpi_gateway")

CLOUD_URL = os.getenv("CLOUD_URL", "http://127.0.0.1:8000").rstrip("/")
OLED_DRIVER = os.getenv("OLED_DRIVER", "sh1106")
MANAGED_ECUS = ("BMS_01", "INV_01")

STAGING_DIR = Path(__file__).parent / "staging"
STAGING_DIR.mkdir(parents=True, exist_ok=True)

oled = GatewayOLED(driver=OLED_DRIVER)

gateway_state: dict[str, Any] = {
    "ev_state": {"gear": "PARK", "soc": 85, "fault_mode": "none"},
    "public_key": None,
    "staged": {},  # ecu_id -> {"manifest": ..., "bin_path": Path}
    "ota_status": "IDLE",
    "progress": 0,
}


def canonical_manifest_bytes(manifest: dict[str, Any]) -> bytes:
    payload = {k: v for k, v in manifest.items() if k != "signature"}
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def verify_manifest(manifest: dict[str, Any], public_key: ec.EllipticCurvePublicKey) -> bool:
    sig_b64 = manifest.get("signature")
    if not sig_b64:
        return False
    try:
        public_key.verify(
            base64.b64decode(sig_b64),
            canonical_manifest_bytes(manifest),
            ec.ECDSA(hashes.SHA256()),
        )
        return True
    except Exception:
        return False


async def report_to_cloud(client: httpx.AsyncClient, payload: dict[str, Any]) -> None:
    try:
        await client.post(f"{CLOUD_URL}/api/telemetry", json=payload, timeout=5.0)
    except Exception as exc:
        logger.debug("Telemetry post failed: %s", exc)


async def sync_loop() -> None:
    async with httpx.AsyncClient() as client:
        while True:
            try:
                if gateway_state["public_key"] is None:
                    r = await client.get(f"{CLOUD_URL}/api/public-key", timeout=5.0)
                    if r.status_code == 200:
                        gateway_state["public_key"] = serialization.load_pem_public_key(r.text.encode("utf-8"))
                        logger.info("Fetched Cloud ECDSA P-256 Public Key")

                r_ev = await client.get(f"{CLOUD_URL}/api/ev-state", timeout=5.0)
                if r_ev.status_code == 200:
                    gateway_state["ev_state"] = r_ev.json()

                ev = gateway_state["ev_state"]
                pub_key = gateway_state["public_key"]

                for ecu_id in MANAGED_ECUS:
                    if pub_key is None:
                        continue
                    r_man = await client.get(f"{CLOUD_URL}/api/firmware/manifest/{ecu_id}", timeout=5.0)
                    if r_man.status_code != 200:
                        continue
                    manifest = r_man.json()
                    rel_id = manifest["release_id"]
                    already = gateway_state["staged"].get(ecu_id)
                    if already and already["manifest"]["release_id"] == rel_id:
                        continue

                    # Verify manifest signature at Gateway before downloading
                    if not verify_manifest(manifest, pub_key):
                        gateway_state["ota_status"] = f"SIG FAIL {ecu_id}"
                        await report_to_cloud(client, {"ecu_id": "GATEWAY_RPI", "ota_state": f"SIG_FAIL_{ecu_id}"})
                        continue

                    gateway_state["ota_status"] = f"DL {ecu_id} v{manifest['version']}"
                    gateway_state["progress"] = 30
                    oled.render(ev["gear"], ev["soc"], "ONLINE", gateway_state["ota_status"], 30)

                    r_bin = await client.get(f"{CLOUD_URL}/api/firmware/download/{rel_id}", timeout=30.0)
                    if r_bin.status_code != 200:
                        continue
                    raw = r_bin.content
                    digest = hashlib.sha256(raw).hexdigest()
                    if digest != manifest["sha256"]:
                        gateway_state["ota_status"] = f"SHA FAIL {ecu_id}"
                        gateway_state["progress"] = 0
                        logger.warning("Gateway SHA-256 mismatch for %s release %s", ecu_id, rel_id)
                        await report_to_cloud(client, {"ecu_id": "GATEWAY_RPI", "ota_state": f"SHA_FAIL_{ecu_id}"})
                        continue

                    bin_path = STAGING_DIR / f"{ecu_id}_{rel_id}.bin"
                    bin_path.write_bytes(raw)
                    gateway_state["staged"][ecu_id] = {"manifest": manifest, "bin_path": bin_path}
                    gateway_state["ota_status"] = f"STAGED {ecu_id}"
                    gateway_state["progress"] = 60
                    logger.info("Verified & staged %s v%s (%d bytes)", ecu_id, manifest["version"], len(raw))

                await report_to_cloud(
                    client,
                    {"ecu_id": "GATEWAY_RPI", "ota_state": gateway_state["ota_status"], "health": "ONLINE"},
                )
                oled.render(
                    ev["gear"],
                    ev["soc"],
                    "ONLINE",
                    gateway_state["ota_status"],
                    gateway_state["progress"],
                )
            except Exception as exc:
                logger.warning("Sync loop error: %s", exc)
                oled.render("?", 0, "OFFLINE", "CLOUD UNREACHABLE", 0)

            await asyncio.sleep(3.0)


async def udp_discovery_server() -> None:
    """Reply to ESP32 UDP broadcast discovery so ECUs find the Gateway IP automatically."""
    import socket

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", 9999))
    sock.setblocking(False)
    loop = asyncio.get_running_loop()
    logger.info("UDP Gateway Discovery listening on port 9999")
    try:
        while True:
            try:
                data, addr = await loop.sock_recvfrom(sock, 256)
                if data.strip() == b"DISCOVER_GW":
                    await loop.sock_sendto(sock, b"EV_OTA_GW", addr)
            except asyncio.CancelledError:
                raise
            except Exception:
                await asyncio.sleep(0.1)
    finally:
        sock.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(sync_loop())
    udp_task = asyncio.create_task(udp_discovery_server())
    try:
        yield
    finally:
        task.cancel()
        udp_task.cancel()


app = FastAPI(title="RPi Vehicle Gateway (TCU)", lifespan=lifespan)


class EcuTelemetry(BaseModel):
    slot: str
    version: str
    security_counter: int
    ota_state: str
    health: str
    extra: dict[str, Any] | None = None


@app.get("/api/ecu/{ecu_id}/poll")
async def poll_ecu_update(ecu_id: str, current_counter: int = 0) -> dict[str, Any]:
    ev = gateway_state["ev_state"]
    staged = gateway_state["staged"].get(ecu_id)
    if not staged:
        return {"update_available": False, "reason": "no_staged_release"}

    manifest = staged["manifest"]
    if manifest["security_counter"] <= current_counter:
        return {"update_available": False, "reason": "up_to_date_or_anti_rollback"}

    # ISO 24089 Safe-State Precondition Gate
    if ev["gear"] != "PARK":
        gateway_state["ota_status"] = "BLOCKED: DRIVING"
        return {"update_available": False, "reason": "unsafe_gear_not_park"}
    if ev["soc"] < manifest.get("min_soc", 30):
        gateway_state["ota_status"] = "BLOCKED: LOW SOC"
        return {"update_available": False, "reason": "low_battery_soc"}

    gateway_state["ota_status"] = f"PUSH {ecu_id}"
    gateway_state["progress"] = 85
    return {"update_available": True, "manifest": manifest}


@app.get("/api/ecu/{ecu_id}/firmware/{release_id}")
async def serve_ecu_firmware(ecu_id: str, release_id: str) -> Response:
    staged = gateway_state["staged"].get(ecu_id)
    if not staged or staged["manifest"]["release_id"] != release_id:
        raise HTTPException(status_code=404, detail="Staged firmware not found")
    return Response(content=staged["bin_path"].read_bytes(), media_type="application/octet-stream")


@app.post("/api/ecu/{ecu_id}/telemetry")
async def receive_ecu_telemetry(ecu_id: str, body: EcuTelemetry) -> dict[str, Any]:
    if body.ota_state in ("COMMITTED", "IDLE"):
        gateway_state["progress"] = 100 if body.ota_state == "COMMITTED" else gateway_state["progress"]
    async with httpx.AsyncClient() as client:
        await report_to_cloud(
            client,
            {
                "ecu_id": ecu_id,
                "slot": body.slot,
                "version": body.version,
                "security_counter": body.security_counter,
                "ota_state": body.ota_state,
                "health": body.health,
                "extra": body.extra,
            },
        )
    return {"ok": True}


@app.get("/api/gateway/state")
async def get_gateway_state() -> dict[str, Any]:
    staged_summary = {
        ecu_id: {
            "release_id": info["manifest"].get("release_id"),
            "version": info["manifest"].get("version"),
            "security_counter": info["manifest"].get("security_counter"),
            "size_bytes": info["manifest"].get("size_bytes"),
            "sha256": info["manifest"].get("sha256"),
        }
        for ecu_id, info in gateway_state["staged"].items()
    }
    return {
        "ev_state": gateway_state["ev_state"],
        "has_public_key": gateway_state["public_key"] is not None,
        "ota_status": gateway_state["ota_status"],
        "progress": gateway_state["progress"],
        "staged": staged_summary,
        "oled": oled.last_state,
    }

