#!/usr/bin/env bash
set -euo pipefail

DAEMON_DST="/usr/local/sbin/pisugar_powerloss_guard.py"
SERVICE_DST="/etc/systemd/system/pisugar-powerloss-guard.service"

echo "Stopping and disabling service..."
sudo systemctl disable --now pisugar-powerloss-guard.service || true

echo "Removing files..."
sudo rm -f "$SERVICE_DST"
sudo rm -f "$DAEMON_DST"

echo "Reloading systemd..."
sudo systemctl daemon-reload

echo "Done."
