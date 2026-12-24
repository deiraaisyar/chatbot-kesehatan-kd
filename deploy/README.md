# Raspberry Pi deployment

Target: Raspberry Pi 4 (8 GB), Raspberry Pi OS Lite 64-bit, offline demo.
The API serves the dashboard at `/` and exposes the v1 contract under `/v1`.

## 1. Copy the project

```bash
sudo adduser --disabled-password --gecos "" health
sudo mkdir -p /opt/health
sudo chown -R health:health /opt/health
# copy the repository contents into /opt/health
```

Updating a Pi that was deployed with the older `models/` + `data/final/` layout: follow the one-time migration in [`../docs/setup.md`](../docs/setup.md) (section 8) before pulling.

Updating a Pi that was deployed with the older `models/` + `data/final/` layout: do the one-time migration in [`../docs/setup.md`](../docs/setup.md), section 8, before pulling.

The expected layout:

```text
/opt/health/app/
/opt/health/dashboard/dist/
/opt/health/risk_model/models/   (*.onnx, meta.json, risk_levels.json)
/opt/health/slm/models/qwen3.5-0.8b-q4_k_m.gguf
/opt/health/venv/
/opt/health/bin/llama-server
```

## 2. Python runtime

```bash
sudo -u health python3 -m venv /opt/health/venv
sudo -u health /opt/health/venv/bin/pip install -U pip
sudo -u health /opt/health/venv/bin/pip install -r /opt/health/requirements.txt
```

## 3. Chat model

Download on a laptop, then copy the verified GGUF to the Pi:

```powershell
.\scripts\fetch_chat_model.ps1
scp .\slm\models\qwen3.5-0.8b-q4_k_m.gguf health@<pi-ip>:/tmp/
```

On the Pi:

```bash
sudo mv /tmp/qwen3.5-0.8b-q4_k_m.gguf /opt/health/slm/models/
sudo chown health:health /opt/health/slm/models/qwen3.5-0.8b-q4_k_m.gguf
sha256sum /opt/health/slm/models/qwen3.5-0.8b-q4_k_m.gguf
```

Expected Hugging Face LFS SHA-256 (not the HTTP ETag):

```text
7c495d2225537a77fa2eb76966b869ec5c2c3c968c62e7c49705e77b6fca2d65
```

Build llama.cpp on the Pi (or copy a matching arm64 binary). Qwen3.5 needs a recent
version; the Pi test used commit `7013832`:

```bash
cd /opt/health
sudo -u health git clone https://github.com/ggerganov/llama.cpp
cd llama.cpp
sudo -u health cmake -B build -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
sudo -u health cmake --build build --config Release -j4
sudo install -d -o health -g health /opt/health/bin
sudo install -m 755 build/bin/llama-server /opt/health/bin/
sudo cp -a build/bin/*.so* /opt/health/bin/
sudo chown -h health:health /opt/health/bin/*.so*
```

## 4. Environment

```bash
sudo mkdir -p /etc/health
sudo cp /opt/health/deploy/api.env.example /etc/health/api.env
sudo nano /etc/health/api.env      # set HEALTH_API_TOKEN
sudo chown root:health /etc/health
sudo chmod 750 /etc/health
sudo chmod 600 /etc/health/api.env
```

`api.env.example` sets `CHAT_MULTI_TURN=1` for the multi-turn trained students
in [`slm/`](../slm/).

## 5. systemd

```bash
sudo cp /opt/health/deploy/llama.service /etc/systemd/system/
sudo cp /opt/health/deploy/health-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now llama.service
sudo systemctl enable --now health-api.service
sudo systemctl status llama.service health-api.service
```

Logs:

```bash
journalctl -u llama -f
journalctl -u health-api -f
```

## 6. Network

The API binds `0.0.0.0:8000`; llama-server binds `127.0.0.1:8080`.

Connect the Pi to the demo Wi-Fi (Bookworm uses NetworkManager):

```bash
nmcli device wifi list
sudo nmcli device wifi connect "YOUR_SSID" password "YOUR_PASSWORD" name healthnet
ip -4 addr show wlan0
```

Use a DHCP reservation or a static address so the dashboard URL does not change.
Disable Wi-Fi power saving, verify client-to-client traffic, and allow only the
demo subnet through UFW:

```bash
sudo nmcli connection modify healthnet wifi.powersave 2
sudo nmcli connection up healthnet
iw dev wlan0 get power_save

# From the Pi, confirm the laptop is reachable (AP isolation test):
ping -c 4 <laptop-ip>

ip -4 addr show wlan0
sudo ufw allow from <demo-subnet>/24 to any port 22 proto tcp
sudo ufw allow from <demo-subnet>/24 to any port 8000 proto tcp
sudo ufw status
```

If the laptop and Pi can both reach the internet but cannot ping each other,
the Wi-Fi has AP/client isolation. Use a travel router or direct Ethernet.

### Preparing for a different Wi-Fi network

Add a second NetworkManager profile **without activating it** while the Pi is
still on the current network:

```bash
sudo nmcli connection add type wifi \
  con-name "newhome" ifname wlan0 ssid "NEW_SSID"
sudo nmcli connection modify "newhome" \
  wifi-sec.key-mgmt wpa-psk wifi-sec.psk "NEW_PASSWORD"
sudo nmcli connection modify "newhome" \
  connection.autoconnect yes connection.autoconnect-priority 10
```

Keep the current `healthnet` profile as a fallback. For a hidden SSID add
`802-11-wireless.hidden yes`; for WPA3-only use `wifi-sec.key-mgmt sae`.

If the new network is not visible yet, that is fine: NetworkManager stores the
profile and uses it when the SSID appears. If the new location uses a captive
portal or WPA-Enterprise, use a travel router or phone hotspot instead.

### Network-change firewall hook

Moving the Pi to a different LAN changes its subnet. The normal UFW rules are
subnet-specific, so SSH and port 8000 can become unreachable even though Wi-Fi
connected. Install the dispatcher hook once:

```bash
sudo install -m 755 /opt/health/deploy/90-ufw-lan \
  /etc/NetworkManager/dispatcher.d/90-ufw-lan
sudo /etc/NetworkManager/dispatcher.d/90-ufw-lan wlan0 up
```

On every Wi-Fi/Ethernet connection, the hook adds UFW rules for the current
subnet only:

```text
allow 22/tcp from <current-subnet>
allow 8000/tcp from <current-subnet>
```

Old subnet rules are not removed automatically. After moving, review and clean
them up:

```bash
sudo ufw status numbered
```

This hook does not bypass Wi-Fi AP/client isolation. If the laptop and Pi
cannot ping each other on the new network, use a travel router or Ethernet.

## 7. Verify

From the demo laptop:

```bash
curl http://<pi-ip>:8000/v1/health
```

Open `http://<pi-ip>:8000/`, go to **Pengaturan**, select **Raspberry Pi**,
enter the same origin and bearer token, and press **Tes koneksi**.

Run one assessment and one chat. Confirm:

- risk levels and percentages match the card;
- red-flag cards show the emergency banner;
- chat answers contain no invented numbers;
- the fallback notice appears if the model fails the guard;
- a follow-up question uses the earlier answers, and the dashboard closes the input after five answers in one session.

## 8. Startup after reboot

After the first deployment, the normal workflow is documented in
[`../docs/setup.md`](../docs/setup.md). In short:

```bash
systemctl is-active health-api llama
curl http://127.0.0.1:8080/health
curl http://127.0.0.1:8000/v1/health
```

The services are enabled and should start automatically. The dashboard is
served at `http://<pi-ip>:8000/`. The bearer token remains in
`/etc/health/api.env`.

For service restarts, code/model updates, network changes, and troubleshooting,
use `docs/setup.md`.

## 9. Useful checks

```bash
curl http://127.0.0.1:8080/health
journalctl -u health-api -n 100 --no-pager
vcgencmd measure_temp
vcgencmd get_throttled
```

If `/v1/health` says `down`, the risk models failed to load. Check
`registry_error` in the logs and the ONNX files in `/opt/health/models`.
If chat is unavailable, check `llama.service` and the GGUF path.
