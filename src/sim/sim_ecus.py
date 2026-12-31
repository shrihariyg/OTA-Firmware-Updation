"""Virtual ECU Simulator (BMS_01 & INV_01) for no-hardware full-PC demo."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
from typing import Any

import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("sim_ecus")

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://127.0.0.1:8080").rstrip("/")


class VirtualECU:
    def __init__(self, ecu_id: str) -> None:
        self.ecu_id = ecu_id
        self.slot = "ota_0"
        self.version = "1.0.0"
        self.counter = 1
        self.ota_state = "IDLE"
        self.health = "HEALTHY"
        self.prev_state: tuple[str, str, int] | None = None

    def telemetry_payload(self) -> dict[str, Any]:
        return {
            "slot": self.slot,
            "version": self.version,
            "security_counter": self.counter,
            "ota_state": self.ota_state,
            "health": self.health,
            "extra": {"simulated": True},
        }

    async def post_telemetry(self, client: httpx.AsyncClient) -> None:
        try:
            await client.post(
                f"{GATEWAY_URL}/api/ecu/{self.ecu_id}/telemetry",
                json=self.telemetry_payload(),
                timeout=5.0,
            )
        except Exception as exc:
            logger.debug("[%s] Telemetry error: %s", self.ecu_id, exc)

    async def step(self, client: httpx.AsyncClient) -> None:
        r = await client.get(
            f"{GATEWAY_URL}/api/ecu/{self.ecu_id}/poll",
            params={"current_counter": self.counter},
            timeout=5.0,
        )
        if r.status_code != 200:
            return
        data = r.json()
        if not data.get("update_available"):
            await self.post_telemetry(client)
            return

        manifest = data["manifest"]
        rel_id = manifest["release_id"]
        new_cnt = int(manifest["security_counter"])
        expected_sha = manifest["sha256"]
        bad_selftest = bool(manifest.get("force_bad_selftest", False))

        if new_cnt <= self.counter:
            self.ota_state = "ANTI_ROLLBACK_REJECT"
            await self.post_telemetry(client)
            return

        # 1. Downloading
        self.ota_state = "DOWNLOADING"
        await self.post_telemetry(client)
        r_bin = await client.get(f"{GATEWAY_URL}/api/ecu/{self.ecu_id}/firmware/{rel_id}", timeout=15.0)
        if r_bin.status_code != 200:
            self.ota_state = "DOWNLOAD_FAIL"
            await self.post_telemetry(client)
            return

        # 2. Verify SHA-256
        actual_sha = hashlib.sha256(r_bin.content).hexdigest()
        if actual_sha.lower() != expected_sha.lower():
            self.ota_state = "SHA_FAIL"
            await self.post_telemetry(client)
            return

        # 3. Flip inactive A/B slot and enter PENDING_VERIFY
        self.prev_state = (self.slot, self.version, self.counter)
        self.slot = "ota_1" if self.slot == "ota_0" else "ota_0"
        self.version = manifest["version"]
        self.counter = new_cnt
        self.ota_state = "PENDING_VERIFY"
        await self.post_telemetry(client)
        logger.info("[%s] Booting %s on %s (PENDING_VERIFY, 5s self-test)...", self.ecu_id, self.version, self.slot)
        await asyncio.sleep(5.0)

        # 4. 5-second self-test: commit or auto-rollback
        if bad_selftest and self.prev_state is not None:
            prev_slot, prev_ver, prev_cnt = self.prev_state
            self.slot = prev_slot
            self.version = prev_ver
            self.counter = prev_cnt
            self.ota_state = f"ROLLBACK_TO_{prev_slot.upper()}"
            self.health = "RECOVERED"
            logger.warning("[%s] Self-test FAILED -> rolled back to %s (%s)", self.ecu_id, self.slot, self.version)
        else:
            self.ota_state = "COMMITTED"
            self.health = "HEALTHY"
            logger.info("[%s] Self-test PASSED -> COMMITTED %s on %s", self.ecu_id, self.version, self.slot)

        await self.post_telemetry(client)


async def main() -> None:
    ecus = [VirtualECU("BMS_01"), VirtualECU("INV_01")]
    logger.info("Virtual ECUs (BMS_01, INV_01) polling Gateway at %s", GATEWAY_URL)
    async with httpx.AsyncClient() as client:
        while True:
            for ecu in ecus:
                try:
                    await ecu.step(client)
                except Exception as exc:
                    logger.debug("[%s] Poll error: %s", ecu.ecu_id, exc)
            await asyncio.sleep(3.0)


if __name__ == "__main__":
    asyncio.run(main())

