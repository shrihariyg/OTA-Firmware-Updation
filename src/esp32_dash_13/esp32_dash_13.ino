#include <Arduino.h>
#include "config.h"
#include <WiFi.h>
#include <WiFiUdp.h>
#include <WebServer.h>
#include <HTTPClient.h>
#include <Update.h>
#include <Preferences.h>
#include <ArduinoJson.h>
#include <mbedtls/sha256.h>
#include <esp_ota_ops.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#if OLED_SH1106
#include <Adafruit_SH110X.h>
Adafruit_SH1106G display(128, 64, &Wire, -1);
#define OLED_COLOR SH110X_WHITE
#else
#include <Adafruit_SSD1306.h>
Adafruit_SSD1306 display(128, 64, &Wire, -1);
#define OLED_COLOR SSD1306_WHITE
#endif
#include <math.h>

Preferences prefs;
WebServer server(80);
WiFiUDP discoveryUdp;
String gatewayHost = GATEWAY_HOST;
String currentSlot = "ota_0";
uint32_t storedCounter = SECURITY_COUNTER;
String otaState = "IDLE";
String healthState = "HEALTHY";

String evGear = "PARK";
float simSoc = 85.0f;
float simSpeedKmh = 0.0f;
float simPowerKw = 0.0f;
String oledLine3 = "BOOTING...";
String oledLine4 = "INIT";

unsigned long lastPollMs = 0;
unsigned long lastBlinkMs = 0;
bool ledState = false;

static const char INDEX_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>INV_01 (1.3&quot; Dashboard) Status</title>
<style>
  body{font-family:system-ui,sans-serif;background:#0b101b;color:#e2e8f0;margin:0;padding:20px;display:flex;justify-content:center}
  .card{background:#121a2b;border:1px solid #263552;border-radius:12px;padding:18px;max-width:420px;width:100%}
  h2{margin:0 0 4px;font-size:18px;color:#38bdf8}
  .sub{font-size:12px;color:#94a3b8;margin-bottom:14px}
  .oled{background:#030712;border:2px solid #334155;border-radius:8px;padding:12px;font-family:monospace;color:#38f2ff;font-size:14px;line-height:1.5;margin-bottom:14px}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:13px}
  .box{background:#0f172a;border:1px solid #1e293b;border-radius:8px;padding:8px 10px}
  .lbl{font-size:11px;color:#94a3b8}.val{font-weight:700;margin-top:2px}
</style>
</head>
<body>
<div class="card">
  <h2 id="ecu">ESP32 INV_01 Dashboard</h2>
  <div class="sub" id="ip">Connecting...</div>
  <div class="oled">
    <div id="l1">ECU: INV_01</div>
    <div id="l2">SLOT: --</div>
    <div id="l3">--</div>
    <div id="l4">--</div>
  </div>
  <div class="grid">
    <div class="box"><div class="lbl">Gear / Speed</div><div class="val" id="spd">--</div></div>
    <div class="box"><div class="lbl">Battery / Power</div><div class="val" id="bat">--</div></div>
    <div class="box"><div class="lbl">Active Slot</div><div class="val" id="slot">--</div></div>
    <div class="box"><div class="lbl">Firmware</div><div class="val" id="ver">--</div></div>
    <div class="box"><div class="lbl">Anti-Rollback Cnt</div><div class="val" id="cnt">--</div></div>
    <div class="box"><div class="lbl">OTA State</div><div class="val" id="state">--</div></div>
  </div>
</div>
<script>
async function refresh(){
  try{
    const r=await fetch('/status');const d=await r.json();
    document.getElementById('ip').textContent='IP: '+d.ip;
    document.getElementById('l1').textContent=d.line1;
    document.getElementById('l2').textContent=d.line2;
    document.getElementById('l3').textContent=d.line3;
    document.getElementById('l4').textContent=d.line4;
    document.getElementById('spd').textContent=d.gear+' | '+d.speed_kmh.toFixed(0)+' km/h';
    document.getElementById('bat').textContent=d.soc_model.toFixed(0)+'% | '+d.power_kw.toFixed(1)+' kW';
    document.getElementById('slot').textContent=d.slot;
    document.getElementById('ver').textContent='v'+d.version;
    document.getElementById('cnt').textContent=d.security_counter;
    document.getElementById('state').textContent=d.ota_state;
  }catch(e){}
}
refresh();setInterval(refresh,1000);
</script>
</body>
</html>
)rawliteral";

void scanI2cBus() {
    Serial.printf("[I2C] Scanning SDA=%d SCL=%d...\n", OLED_SDA, OLED_SCL);
    int found = 0;
    for (uint8_t addr = 1; addr < 127; addr++) {
        Wire.beginTransmission(addr);
        if (Wire.endTransmission() == 0) {
            Serial.printf("[I2C] Found device at 0x%02X\n", addr);
            found++;
        }
    }
    if (found == 0) {
        Serial.println("[I2C] No I2C devices found! Check SDA/SCL pins & 3V3/GND.");
    }
}

void showBootSplash(const String& statusLine) {
    display.clearDisplay();
    display.setTextColor(OLED_COLOR);
    display.setTextSize(1);
    display.setCursor(0, 0);
    display.println("== FLASH OK / BOOT ==");
    display.setCursor(0, 14);
    display.printf("ECU : %s (1.3\" DASH)", ECU_ID);
    display.setCursor(0, 26);
    display.printf("FW  : v%s [%s]", FW_VERSION, currentSlot.c_str());
    display.setCursor(0, 38);
    display.printf("CNT : %u  LED:%dms", storedCounter, BLINK_MS);
    display.drawLine(0, 49, 127, 49, OLED_COLOR);
    display.setCursor(0, 53);
    display.println(statusLine);
    display.display();
}

void renderDashboard(const String& alertLine) {
    oledLine3 = alertLine;
    oledLine4 = "OTA: " + otaState;
    display.clearDisplay();
    display.setTextColor(OLED_COLOR);
    int socInt = constrain((int)roundf(simSoc), 0, 100);
    int spdInt = (int)roundf(simSpeedKmh);
    String gearChar = evGear.length() > 0 ? evGear.substring(0, 1) : "P";

#if UI_THEME == 2
    // v2: Inverted Header + Speed Progress Bar (1.3" 128x64)
    display.fillRect(0, 0, 128, 12, OLED_COLOR);
    display.setTextColor(0);
    display.setTextSize(1);
    display.setCursor(3, 2);
    display.printf("%s v%s [%s]", ECU_ID, FW_VERSION, currentSlot.c_str());
    display.setTextColor(OLED_COLOR);

    display.setCursor(2, 16);
    display.printf("GEAR:%s", gearChar.c_str());
    display.setCursor(76, 16);
    display.printf("BAT:%3d%%", socInt);

    display.setTextSize(2);
    display.setCursor(18, 27);
    display.printf("%3d", spdInt);
    display.setTextSize(1);
    display.setCursor(60, 34);
    display.print("km/h");

    // Horizontal Speedometer Bar (0..80 km/h)
    display.drawRect(2, 46, 124, 6, OLED_COLOR);
    int spdW = map(constrain(spdInt, 0, 80), 0, 80, 0, 120);
    if (spdW > 0) display.fillRect(4, 48, spdW, 2, OLED_COLOR);

    display.setCursor(2, 55);
    if (alertLine.length() > 0) {
        display.println(alertLine.substring(0, 21));
    } else {
        display.printf("%4.1fkW C:%u %s", simPowerKw, storedCounter, otaState.substring(0, 7).c_str());
    }
#elif UI_THEME == 3
    // v3: Sport HUD Frame + Big Speedometer (1.3" 128x64)
    display.drawRect(0, 0, 128, 64, OLED_COLOR);
    display.drawLine(68, 0, 68, 50, OLED_COLOR);
    display.drawLine(0, 50, 127, 50, OLED_COLOR);

    // Left: Big Speed
    display.setTextSize(3);
    display.setCursor(6, 10);
    display.printf("%3d", spdInt);
    display.setTextSize(1);
    display.setCursor(22, 38);
    display.print("KM/H");

    // Right: Telemetry Stack
    display.setCursor(73, 5);
    display.printf("GEAR: %s", gearChar.c_str());
    display.setCursor(73, 16);
    display.printf("SOC :%3d%%", socInt);
    display.setCursor(73, 27);
    display.printf("PWR :%3.0fkW", simPowerKw);
    display.setCursor(73, 38);
    display.printf("VER :%s", FW_VERSION);

    // Bottom Ticker
    display.setCursor(4, 53);
    if (alertLine.length() > 0) {
        display.println(alertLine.substring(0, 20));
    } else {
        display.printf("%s CNT:%u %s", currentSlot.c_str(), storedCounter, otaState.substring(0, 7).c_str());
    }
#else
    // v1: Classic Instrument Cluster (1.3" 128x64)
    display.setTextSize(1);
    display.setCursor(0, 0);
    display.printf("%s | %s v%s", ECU_ID, currentSlot.c_str(), FW_VERSION);
    display.drawLine(0, 10, 127, 10, OLED_COLOR);

    display.fillRect(0, 14, 16, 20, OLED_COLOR);
    display.setTextColor(0);
    display.setTextSize(2);
    display.setCursor(3, 17);
    display.print(gearChar);
    display.setTextColor(OLED_COLOR);

    display.setTextSize(2);
    display.setCursor(22, 16);
    display.printf("%3d", spdInt);
    display.setTextSize(1);
    display.setCursor(60, 24);
    display.print("km/h");

    display.drawRect(94, 14, 30, 12, OLED_COLOR);
    display.fillRect(124, 17, 3, 6, OLED_COLOR);
    int fillW = map(socInt, 0, 100, 0, 26);
    if (fillW > 0) display.fillRect(96, 16, fillW, 8, OLED_COLOR);
    display.setCursor(96, 28);
    display.printf("%3d%%", socInt);

    display.drawLine(0, 38, 127, 38, OLED_COLOR);
    display.setCursor(0, 42);
    display.printf("PWR:%4.1fkW  CNT:%u", simPowerKw, storedCounter);

    display.setCursor(0, 54);
    if (alertLine.length() > 0) {
        display.println(alertLine.substring(0, 21));
    } else {
        display.printf("OTA:%-9s %s", otaState.c_str(), healthState.substring(0, 6).c_str());
    }
#endif
    display.display();
}

void discoverGateway() {
    if (WiFi.status() != WL_CONNECTED) return;
    discoveryUdp.begin(9998);
    IPAddress bcast = WiFi.broadcastIP();
    for (int attempt = 0; attempt < 3; attempt++) {
        discoveryUdp.beginPacket(bcast, 9999);
        discoveryUdp.print("DISCOVER_GW");
        discoveryUdp.endPacket();
        unsigned long start = millis();
        while (millis() - start < 500) {
            int pktSize = discoveryUdp.parsePacket();
            if (pktSize > 0) {
                char buf[32] = {0};
                int n = discoveryUdp.read(buf, sizeof(buf) - 1);
                if (n > 0 && String(buf).indexOf("EV_OTA_GW") >= 0) {
                    gatewayHost = discoveryUdp.remoteIP().toString();
                    Serial.printf("[DISCOVERY] Found Gateway at %s\n", gatewayHost.c_str());
                    discoveryUdp.stop();
                    return;
                }
            }
            delay(20);
        }
    }
    discoveryUdp.stop();
    Serial.printf("[DISCOVERY] No UDP reply, using fallback %s\n", gatewayHost.c_str());
}

void setupWebServer() {
    server.on("/", HTTP_GET, []() {
        server.send_P(200, "text/html", INDEX_HTML);
    });
    server.on("/status", HTTP_GET, []() {
        JsonDocument doc;
        doc["ecu_id"] = ECU_ID;
        doc["slot"] = currentSlot;
        doc["version"] = FW_VERSION;
        doc["security_counter"] = storedCounter;
        doc["ota_state"] = otaState;
        doc["health"] = healthState;
        doc["gear"] = evGear;
        doc["speed_kmh"] = simSpeedKmh;
        doc["power_kw"] = simPowerKw;
        doc["soc_model"] = simSoc;
        doc["ip"] = WiFi.localIP().toString();
        doc["line1"] = String("ECU: ") + ECU_ID;
        doc["line2"] = String("SLOT:") + currentSlot + " v" + FW_VERSION;
        doc["line3"] = oledLine3;
        doc["line4"] = oledLine4;
        String out;
        serializeJson(doc, out);
        server.send(200, "application/json", out);
    });
    server.begin();
    Serial.printf("[%s] Hosted WebUI ready at http://%s/\n", ECU_ID, WiFi.localIP().toString().c_str());
}

void sendTelemetry(const String& state, const String& health) {
    if (WiFi.status() != WL_CONNECTED) return;
    HTTPClient http;
    String url = String("http://") + gatewayHost + ":" + GATEWAY_PORT + "/api/ecu/" + ECU_ID + "/telemetry";
    http.begin(url);
    http.addHeader("Content-Type", "application/json");

    JsonDocument doc;
    doc["slot"] = currentSlot;
    doc["version"] = FW_VERSION;
    doc["security_counter"] = storedCounter;
    doc["ota_state"] = state;
    doc["health"] = health;
    doc["extra"]["soc_model"] = simSoc;
    doc["extra"]["gear"] = evGear;
    doc["extra"]["speed_kmh"] = roundf(simSpeedKmh);
    doc["extra"]["ip"] = WiFi.localIP().toString();

    String body;
    serializeJson(doc, body);
    http.POST(body);
    http.end();
}

void runBootSelfTest() {
    const esp_partition_t* running = esp_ota_get_running_partition();
    if (running) currentSlot = String(running->label);

    esp_ota_img_states_t imgState;
    if (esp_ota_get_state_partition(running, &imgState) == ESP_OK && imgState == ESP_OTA_IMG_PENDING_VERIFY) {
        Serial.println("[BOOT] New firmware in PENDING_VERIFY state. Running 5s self-test...");
        renderDashboard("SELF-TEST RUNNING...");
        for (int i = 0; i < 50; i++) {
            server.handleClient();
            delay(100);
        }

        if (FORCE_BAD_SELFTEST) {
            Serial.println("[BOOT] Self-test FAILED! Triggering automatic A/B rollback...");
            renderDashboard("SELFTEST FAIL->ROLLBK");
            sendTelemetry("ROLLBACK_TRIGGERED", "FAULT");
            delay(1500);
            esp_ota_mark_app_invalid_rollback_and_reboot();
        } else {
            esp_ota_mark_app_valid_cancel_rollback();
            Serial.println("[BOOT] Self-test PASSED. Committed new firmware.");
            otaState = "COMMITTED";
            healthState = "HEALTHY";
        }
    }
}

bool performOtaUpdate(const String& releaseId, const String& expectedSha256, uint32_t newCounter, size_t expectedSize) {
    otaState = "DOWNLOADING";
    sendTelemetry(otaState, healthState);
    renderDashboard("OTA: DOWNLOADING...");

    HTTPClient http;
    String url = String("http://") + gatewayHost + ":" + GATEWAY_PORT + "/api/ecu/" + ECU_ID + "/firmware/" + releaseId;
    http.begin(url);
    int code = http.GET();
    if (code != 200) {
        Serial.printf("[OTA] HTTP GET failed: %d\n", code);
        http.end();
        otaState = "OTA_FAIL";
        return false;
    }

    int len = http.getSize();
    if (len <= 0 || (expectedSize > 0 && (size_t)len != expectedSize)) {
        Serial.printf("[OTA] Size mismatch: got %d, expected %u\n", len, (unsigned)expectedSize);
        http.end();
        otaState = "OTA_FAIL";
        return false;
    }

    if (!Update.begin(len)) {
        Serial.printf("[OTA] Update.begin failed: %s\n", Update.errorString());
        http.end();
        otaState = "OTA_FAIL";
        return false;
    }

    WiFiClient* stream = http.getStreamPtr();
    mbedtls_sha256_context shaCtx;
    mbedtls_sha256_init(&shaCtx);
    mbedtls_sha256_starts(&shaCtx, 0);

    uint8_t buf[1024];
    size_t written = 0;
    while (http.connected() && written < (size_t)len) {
        size_t avail = stream->available();
        if (avail > 0) {
            size_t toRead = min(avail, sizeof(buf));
            int readBytes = stream->readBytes(buf, toRead);
            if (readBytes > 0) {
                mbedtls_sha256_update(&shaCtx, buf, readBytes);
                if (Update.write(buf, readBytes) != (size_t)readBytes) {
                    Serial.println("[OTA] Flash write error");
                    Update.abort();
                    mbedtls_sha256_free(&shaCtx);
                    http.end();
                    return false;
                }
                written += readBytes;
            }
        }
        delay(1);
    }

    uint8_t hash[32];
    mbedtls_sha256_finish(&shaCtx, hash);
    mbedtls_sha256_free(&shaCtx);
    http.end();

    char hexHash[65];
    for (int i = 0; i < 32; i++) sprintf(hexHash + (i * 2), "%02x", hash[i]);
    hexHash[64] = '\0';

    if (!expectedSha256.equalsIgnoreCase(String(hexHash))) {
        Serial.printf("[OTA] SHA-256 MISMATCH! Expected %s, Got %s\n", expectedSha256.c_str(), hexHash);
        Update.abort();
        otaState = "SHA_FAIL";
        sendTelemetry(otaState, healthState);
        renderDashboard("ERR: SHA-256 FAIL!");
        return false;
    }

    if (!Update.end(true)) {
        Serial.printf("[OTA] Update.end failed: %s\n", Update.errorString());
        otaState = "OTA_FAIL";
        return false;
    }

    prefs.putUInt("sec_counter", newCounter);
    storedCounter = newCounter;

    otaState = "REBOOTING";
    sendTelemetry(otaState, healthState);
    renderDashboard("SHA OK! REBOOTING...");
    delay(800);
    WiFi.disconnect(true);
    delay(100);
    ESP.restart();
    return true;
}

void syncGatewayState() {
    if (WiFi.status() != WL_CONNECTED) return;
    HTTPClient http;
    String url = String("http://") + gatewayHost + ":" + GATEWAY_PORT + "/api/gateway/state";
    http.begin(url);
    int code = http.GET();
    if (code == 200) {
        JsonDocument doc;
        if (!deserializeJson(doc, http.getString())) {
            JsonObject ev = doc["ev_state"];
            if (!ev.isNull()) {
                evGear = ev["gear"] | "PARK";
                simSoc = ev["soc"] | simSoc;
            }
        }
    }
    http.end();
}

void pollGateway() {
    if (WiFi.status() != WL_CONNECTED) return;

    HTTPClient http;
    String url = String("http://") + gatewayHost + ":" + GATEWAY_PORT +
                 "/api/ecu/" + ECU_ID + "/poll?current_counter=" + String(storedCounter);
    http.begin(url);
    int code = http.GET();
    if (code == 200) {
        JsonDocument doc;
        DeserializationError err = deserializeJson(doc, http.getString());
        if (!err && doc["update_available"] == true) {
            JsonObject man = doc["manifest"];
            uint32_t newCounter = man["security_counter"] | 0;
            String releaseId = man["release_id"] | "";
            String sha256 = man["sha256"] | "";
            size_t sz = man["size_bytes"] | 0;

            if (newCounter <= storedCounter) {
                Serial.println("[OTA] Anti-rollback rejected older/same security_counter");
                sendTelemetry("ANTI_ROLLBACK_REJECT", healthState);
                renderDashboard("REJECT: DOWNGRADE!");
            } else {
                performOtaUpdate(releaseId, sha256, newCounter, sz);
            }
        }
    }
    http.end();
}

void setup() {
    Serial.begin(115200);
    delay(200);
    pinMode(LED_PIN, OUTPUT);
    Serial.printf("\n[BOOT] ECU=%s (1.3\" Dashboard, SH1106=%d)\n", ECU_ID, OLED_SH1106);

    Wire.begin(OLED_SDA, OLED_SCL);
    scanI2cBus();
#if OLED_SH1106
    if (display.begin(OLED_ADDR, true)) {
        Serial.println("[OLED] 1.3\" SH1106 initialized OK");
        display.setRotation(2);
        display.clearDisplay();
        display.display();
    } else {
        Serial.println("[OLED] 1.3\" SH1106 begin() FAILED!");
    }
#else
    if (display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
        Serial.println("[OLED] 1.3\" SSD1306 initialized OK");
        display.setRotation(2);
        display.clearDisplay();
        display.display();
    } else {
        Serial.println("[OLED] 1.3\" SSD1306 begin() FAILED!");
    }
#endif

    const esp_partition_t* running = esp_ota_get_running_partition();
    if (running) currentSlot = String(running->label);

    prefs.begin("ota_sec", false);
    storedCounter = prefs.getUInt("sec_counter", SECURITY_COUNTER);
    if (SECURITY_COUNTER > storedCounter) {
        storedCounter = SECURITY_COUNTER;
        prefs.putUInt("sec_counter", storedCounter);
    }

    showBootSplash("Connecting Wi-Fi...");

    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    Serial.printf("[%s] Connecting to Wi-Fi", ECU_ID);
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    Serial.printf("\n[%s] Connected! IP=%s\n", ECU_ID, WiFi.localIP().toString().c_str());
    showBootSplash("WiFi:" + WiFi.localIP().toString());
    discoverGateway();
    showBootSplash("GW:" + gatewayHost);
    delay(1200);

    setupWebServer();
    runBootSelfTest();
    sendTelemetry(otaState, healthState);
    renderDashboard("");
}

void loop() {
    server.handleClient();
    unsigned long now = millis();
    if (now - lastBlinkMs >= BLINK_MS) {
        lastBlinkMs = now;
        ledState = !ledState;
        digitalWrite(LED_PIN, ledState ? HIGH : LOW);
    }

    if (now - lastPollMs >= 3000) {
        lastPollMs = now;
        syncGatewayState();
        if (evGear == "DRIVE") {
            float target = 48.0f + 12.0f * sinf(now / 4000.0f);
            simSpeedKmh = simSpeedKmh * 0.6f + target * 0.4f;
            simPowerKw = 14.5f + 5.0f * cosf(now / 3000.0f);
            simSoc = max(10.0f, simSoc - 0.01f);
        } else {
            simSpeedKmh = 0.0f;
            simPowerKw = 0.0f;
        }
        pollGateway();
        sendTelemetry(otaState, healthState);
        renderDashboard("");
    }
}

