#!/usr/bin/env python3
import socket
import time
import logging
import subprocess
import re
from typing import Optional

# PiSugar server socket (default for pisugar-server)
SOCK_PATH = "/tmp/pisugar-server.sock"

# Policy
BATTERY_THRESHOLD_PERCENT = 10          # "over 10%"
SAMPLES = 6                             # "do 6 checks"
MIN_GOOD_SAMPLES = 4                    # "if 4 of them have value over 10% dont do anything"
SAMPLE_INTERVAL_SEC = 10                # seconds between samples after power loss

# Monitoring loop
POLL_POWER_INTERVAL_SEC = 2             # seconds between checking plug status
POWER_LOSS_DEBOUNCE_SEC = 3             # require unplugged state this long before sampling

LOG_TAG = "pisugar_powerloss_guard"


def send_pisugar_cmd(cmd: str, timeout: float = 2.0) -> str:
    """Send a command to pisugar-server via its Unix domain socket and return raw response."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        s.connect(SOCK_PATH)
        s.sendall((cmd.strip() + "\n").encode("utf-8"))
        s.shutdown(socket.SHUT_WR)

        data = b""
        while True:
            try:
                chunk = s.recv(4096)
            except socket.timeout:
                break
            if not chunk:
                break
            data += chunk

    return data.decode("utf-8", errors="replace").strip()


def parse_bool(resp: str) -> Optional[bool]:
    m = re.search(r":\s*(true|false)\s*$", resp, re.IGNORECASE)
    if not m:
        return None
    return m.group(1).lower() == "true"


def parse_number(resp: str) -> Optional[float]:
    m = re.search(r":\s*([-+]?\d+(\.\d+)?)\s*$", resp)
    if not m:
        return None
    return float(m.group(1))


def is_external_power_plugged() -> Optional[bool]:
    # PiSugar 3 “new model” flag
    resp = send_pisugar_cmd("get battery_power_plugged")
    return parse_bool(resp)


def get_battery_percent() -> Optional[float]:
    resp = send_pisugar_cmd("get battery")
    return parse_number(resp)


def log(msg: str) -> None:
    # systemd/journald will capture stdout/stderr
    print(f"{LOG_TAG}: {msg}", flush=True)


def shutdown_now() -> None:
    log("Triggering shutdown via systemctl poweroff")
    subprocess.run(["/usr/bin/systemctl", "poweroff"], check=False)


def main() -> None:
    log(f"Starting. Using PiSugar socket: {SOCK_PATH}")

    last_plugged: Optional[bool] = None
    power_lost_since: Optional[float] = None

    while True:
        # Query power plugged state
        try:
            plugged = is_external_power_plugged()
        except FileNotFoundError:
            log(f"ERROR: Socket {SOCK_PATH} not found. Is pisugar-server running?")
            time.sleep(5)
            continue
        except Exception as e:
            log(f"ERROR: Failed to query battery_power_plugged: {e}")
            time.sleep(5)
            continue

        if plugged is None:
            log("ERROR: Could not parse battery_power_plugged response.")
            time.sleep(5)
            continue

        # Track transitions
        if last_plugged != plugged:
            log(f"Power state changed: plugged={plugged}")
            last_plugged = plugged

        # Debounced power loss detection
        if plugged:
            power_lost_since = None
        else:
            if power_lost_since is None:
                power_lost_since = time.monotonic()

        if power_lost_since is not None and (time.monotonic() - power_lost_since) >= POWER_LOSS_DEBOUNCE_SEC:
            log(f"External power loss detected. Taking {SAMPLES} battery samples...")

            good = 0
            for i in range(SAMPLES):
                pct: Optional[float]
                try:
                    pct = get_battery_percent()
                except Exception as e:
                    log(f"ERROR: Failed to query battery percent: {e}")
                    pct = None

                if pct is not None and pct > BATTERY_THRESHOLD_PERCENT:
                    good += 1

                pct_str = "?" if pct is None else f"{pct:.0f}"
                log(f"Sample {i+1}/{SAMPLES}: battery={pct_str}% (good={good}, need={MIN_GOOD_SAMPLES})")

                if i < SAMPLES - 1:
                    time.sleep(SAMPLE_INTERVAL_SEC)

            if good >= MIN_GOOD_SAMPLES:
                log(f"Battery OK after power loss ({good}/{SAMPLES} samples > {BATTERY_THRESHOLD_PERCENT}%). Not shutting down.")
                power_lost_since = None  # reset so we don't immediately re-sample
            else:
                log(f"Battery LOW/unstable after power loss ({good}/{SAMPLES} samples > {BATTERY_THRESHOLD_PERCENT}%). Shutting down.")
                shutdown_now()
                return

        time.sleep(POLL_POWER_INTERVAL_SEC)


if __name__ == "__main__":
    # journald captures this; no need for syslog handler
    logging.basicConfig(level=logging.INFO)
    main()
