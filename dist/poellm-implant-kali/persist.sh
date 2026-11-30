#!/usr/bin/env bash
# Install the lab as a systemd service so it survives being killed AND reboots.
#
#   sudo ./persist.sh install      # enable + start now; Restart=always
#   sudo ./persist.sh uninstall    # stop + disable + remove
#   systemctl status podamn-lab    # inspect
#   journalctl -u podamn-lab -f    # follow logs
set -euo pipefail

PKG="$(cd "$(dirname "$0")" && pwd)"
UNIT=/etc/systemd/system/podamn-lab.service
SVC=podamn-lab

case "${1:-install}" in
  install)
    mkdir -p "$PKG/logs"
    sudo tee "$UNIT" >/dev/null <<EOF
[Unit]
Description=podamn lab (PoeLLM stand-in implant + drop box + C2)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
Environment=INTERVAL=5
WorkingDirectory=$PKG
ExecStartPre=-/sbin/ip addr add 92.119.165.74/32 dev lo
ExecStart=$PKG/run-in-kali.sh supervise
Restart=always
RestartSec=3
KillMode=control-group
StandardOutput=append:$PKG/logs/service.log
StandardError=append:$PKG/logs/service.log

[Install]
WantedBy=multi-user.target
EOF
    sudo systemctl daemon-reload
    sudo systemctl enable --now "$SVC"
    echo "[*] installed and started: $SVC"
    echo "[*] it restarts on kill and on reboot (Restart=always)"
    sudo systemctl --no-pager --lines=0 status "$SVC" || true
    ;;

  uninstall)
    sudo systemctl disable --now "$SVC" 2>/dev/null || true
    sudo rm -f "$UNIT"
    sudo systemctl daemon-reload
    echo "[*] uninstalled: $SVC"
    ;;

  *)
    echo "usage: $0 {install|uninstall}"; exit 2;;
esac
