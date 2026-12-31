"""1.3-inch I2C OLED display driver (SH1106/SSD1306) with console fallback."""

from __future__ import annotations

import logging

logger = logging.getLogger("oled_1_3")


class GatewayOLED:
    """Drives the 1.3" 128x64 I2C OLED on Raspberry Pi (or logs to console on PC)."""

    def __init__(self, driver: str = "sh1106", i2c_port: int = 1, i2c_address: int = 0x3C) -> None:
        self.device = None
        self._last_snapshot = ""
        self.last_state: dict[str, object] = {
            "gear": "PARK",
            "soc": 85,
            "gw_status": "BOOTING",
            "ota_line": "IDLE",
            "progress": 0,
        }
        try:
            from luma.core.interface.serial import i2c
            from luma.oled.device import sh1106, ssd1306

            serial = i2c(port=i2c_port, address=i2c_address)
            self.device = sh1106(serial) if driver == "sh1106" else ssd1306(serial)
            logger.info("Initialized 1.3\" OLED (%s @ 0x%02X)", driver, i2c_address)
        except Exception as exc:
            logger.warning("OLED hardware unavailable (%s); using console fallback", exc)

    def render(self, gear: str, soc: int, gw_status: str, ota_line: str, progress: int = 0) -> None:
        self.last_state = {
            "gear": gear,
            "soc": soc,
            "gw_status": gw_status,
            "ota_line": ota_line,
            "progress": progress,
        }
        snapshot = f"{gear}|{soc}|{gw_status}|{ota_line}|{progress}"
        if snapshot == self._last_snapshot:
            return
        self._last_snapshot = snapshot

        if self.device is None:
            logger.info("[1.3\" OLED] EV:%s SoC:%d%% | %s | %s (%d%%)", gear, soc, gw_status, ota_line, progress)
            return

        from luma.core.render import canvas
        from PIL import ImageFont

        font = ImageFont.load_default()
        with canvas(self.device) as draw:
            draw.text((2, 2), f"EV: {gear:<5}  SoC: {soc:>3}%", font=font, fill="white")
            draw.line((0, 14, 127, 14), fill="white")
            draw.text((2, 18), f"GW: {gw_status[:18]}", font=font, fill="white")
            draw.text((2, 32), f"{ota_line[:21]}", font=font, fill="white")
            # Progress bar
            draw.rectangle((2, 48, 125, 59), outline="white", fill="black")
            fill_w = max(0, min(121, int(121 * (progress / 100.0))))
            if fill_w > 0:
                draw.rectangle((3, 49, 3 + fill_w, 58), fill="white")

