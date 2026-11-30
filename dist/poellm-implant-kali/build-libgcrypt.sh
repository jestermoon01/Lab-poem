#!/usr/bin/env bash
# Rebuild the implant as a single-file ELF natively (recommended inside Kali,
# so the binary matches Kali's glibc exactly).
set -euo pipefail
cd "$(dirname "$0")"
python3 -m pip install --user --quiet pyinstaller
pyinstaller --onefile --clean --name libgcrypt libgcrypt.py
echo "[*] built ./dist/libgcrypt  (copy it over the prebuilt one if you like)"
