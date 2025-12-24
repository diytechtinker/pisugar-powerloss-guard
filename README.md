# PiSugar Power-Loss Guard (PiSugar 3)

A small Linux daemon for Raspberry Pi + PiSugar 3 that:

1. Detects when **external power is unplugged**
2. Samples battery percentage **6 times**
3. If **4 or more** samples are **above 10%**, it does **nothing**
4. Otherwise, it **shuts down the Raspberry Pi safely**

This prevents filesystem corruption when power is lost and the battery is too low or unstable.

---

## Requirements

- Raspberry Pi
- PiSugar 3
- `pisugar-server` running
- systemd (default on Raspberry Pi OS)

The daemon communicates with PiSugar via:

```
/tmp/pisugar-server.sock
```

---

## Repository structure

```
pisugar-powerloss-guard/
├─ README.md
├─ src/
│  └─ pisugar_powerloss_guard.py
├─ systemd/
│  └─ pisugar-powerloss-guard.service
└─ scripts/
   ├─ install.sh
   └─ uninstall.sh
```

---

## Script install (recommended)

From the repository root:

```bash
chmod +x scripts/install.sh
./scripts/install.sh
```

This will:

- install the daemon to `/usr/local/sbin`
- install the systemd service
- enable and start the service automatically

### View logs

```bash
sudo journalctl -u pisugar-powerloss-guard.service -f
```

---

## Uninstall (script)

```bash
chmod +x scripts/uninstall.sh
./scripts/uninstall.sh
```

This removes the daemon and systemd service cleanly.

---

## Manual install (step-by-step)

### 1) Install the daemon script

```bash
sudo install -m 0755 src/pisugar_powerloss_guard.py \
  /usr/local/sbin/pisugar_powerloss_guard.py
```

### 2) Install the systemd service file

```bash
sudo install -m 0644 systemd/pisugar-powerloss-guard.service \
  /etc/systemd/system/pisugar-powerloss-guard.service
```

### 3) Enable and start the service

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now pisugar-powerloss-guard.service
```

### 4) Verify status and logs

```bash
sudo systemctl status pisugar-powerloss-guard.service
sudo journalctl -u pisugar-powerloss-guard.service -f
```

---

## Configuration

Edit the daemon script:

- `src/pisugar_powerloss_guard.py`

Key settings:

```python
BATTERY_THRESHOLD_PERCENT = 10
SAMPLES = 6
MIN_GOOD_SAMPLES = 4
SAMPLE_INTERVAL_SEC = 10
```

After changes:

```bash
sudo systemctl restart pisugar-powerloss-guard.service
```

---

## How it works

```
External power unplugged
        ↓
Wait debounce period
        ↓
Take 6 battery readings
        ↓
If ≥ 4 readings > 10%
        → do nothing
Else
        → shutdown Raspberry Pi
```

---

## Troubleshooting

### Socket not found

If you see:

```
Socket /tmp/pisugar-server.sock not found
```

Make sure `pisugar-server` is installed and running:

```bash
ps aux | grep pisugar
```

### Safe testing

To test without waiting for real discharge:

1) Temporarily set in `src/pisugar_powerloss_guard.py`:

```python
BATTERY_THRESHOLD_PERCENT = 90
```

2) Restart service:

```bash
sudo systemctl restart pisugar-powerloss-guard.service
```

3) Unplug external power and watch logs:

```bash
sudo journalctl -u pisugar-powerloss-guard.service -f
```

---

## License

MIT
