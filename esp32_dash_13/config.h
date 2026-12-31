#pragma once

// ============================================================================
// ESP32 #2 (Node MCU): INV_01 + 1.3" SH1106 EV Dashboard OLED
// ============================================================================
#define ECU_ID              "INV_01"

// Wi-Fi & Raspberry Pi Gateway settings
#define WIFI_SSID           "Talwar"
#define WIFI_PASSWORD       "talwar252"
#define GATEWAY_HOST        "192.168.137.200"   // Raspberry Pi IP on Talwar hotspot
#define GATEWAY_PORT        8080

// Firmware Metadata (bump these when exporting v2.0.0 .bin for OTA)
#define FW_VERSION          "1.0.0"
#define SECURITY_COUNTER    1
#define UI_THEME            1   // 1 = v1 Classic, 2 = v2 Speed Bar, 3 = v3 Sport HUD
#define BLINK_MS            1000
#define FORCE_BAD_SELFTEST  0

// Display Driver (1 = 1.3" SH1106, set 0 if your 1.3" is SSD1306)
#define OLED_SH1106         1

// Hardware Pins
#define LED_PIN             2
#define OLED_SDA            21
#define OLED_SCL            22
#define OLED_ADDR           0x3C

