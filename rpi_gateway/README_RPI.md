# Raspberry Pi Vehicle Gateway (`rpi_gateway`)

Copy this entire `rpi_gateway` folder to your Raspberry Pi, then run:

```bash
cd rpi_gateway
chmod +x start.sh
./start.sh http://<YOUR_PC_LAN_IP>:8000
```

`start.sh` automatically creates `.venv`, installs dependencies (`requirements.txt`), prints the Raspberry Pi's LAN IP (use that as `GATEWAY_HOST` in your ESP32 `config.h`), and starts the gateway on port `8080`.

