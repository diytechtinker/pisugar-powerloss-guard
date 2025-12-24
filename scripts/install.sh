#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

DAEMON_SRC="$REPO_ROOT/src/pisugar_powerloss_guard.py"
DAEMON_DST="/usr/local/sbin/pisugar_powerloss_guard.py"

SERVICE_SRC="$REPO_ROOT/systemd/pisugar-powerloss-guard.service"
SERVICE_DST="/etc/systemd/system/pisugar-powerloss-guard.service"

echo "Installing daemon to: $DAEMON_DST"
sudo install -m 0755 "$DAEMON_SRC" "$DAEMON_DST"

echo "Installing systemd unit to: $SERVICE_DST"
sudo install -m 0644 "$SERVICE_SRC" "$SERVICE_DST"

echo "Reloading systemd, enabling and starting service..."
sudo systemctl daemon-reload
sudo systemctl enable --now pisugar-powerloss-guard.service

echo
echo "Done."
echo "Check logs with:"
echo "  sudo journalctl -u pisugar-powerloss-guard.service -f"
