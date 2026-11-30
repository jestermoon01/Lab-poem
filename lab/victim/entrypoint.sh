#!/bin/sh
set -eu
nohup python3 /app/gotenberg_mock.py >/var/log/gotenberg_mock.log 2>&1 &
nohup python3 /app/lite_mock.py     >/var/log/lite_mock.log     2>&1 &
exec tail -f /dev/null
