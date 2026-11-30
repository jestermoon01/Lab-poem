#!/usr/bin/env bash
# Pull what the C2 exfiltrated out of Kali in one step.
#
# The companion C2 saves every exfil as exfil-<ts>.tgz in this folder.
# This helper lists them, unpacks the newest into ./received/, or serves
# ./received/ over HTTP so you can download it from your host browser.
#
#   ./pull-exfil.sh            unpack the newest exfil-*.tgz -> ./received/
#   ./pull-exfil.sh list       list the archives (no unpack)
#   ./pull-exfil.sh all        unpack every archive -> ./received/
#   ./pull-exfil.sh serve [p]  serve ./received/ over HTTP (default 8000)
set -euo pipefail
cd "$(dirname "$0")"

DEST=./received
mkdir -p "$DEST"

archives() {
  shopt -s nullglob
  local a=(exfil-*.tgz)
  shopt -u nullglob
  printf '%s\n' "${a[@]}"
}

newest() {
  local a; a="$(archives)"
  [ -n "$a" ] || return 1
  ls -1t $a 2>/dev/null | head -n1
}

need_one() {
  archives | grep -q . || {
    echo "no exfil-*.tgz here yet - run:  ./libgcrypt --exfil <dir>" >&2
    exit 1
  }
}

extract() {   # $@ = archive paths
  for a in "$@"; do
    tar -xzf "$a" -C "$DEST"
    echo "[+] $a -> $DEST/"
  done
}

case "${1:-newest}" in
  list)
    need_one; ls -lh exfil-*.tgz
    ;;

  all)
    need_one
    extract $(archives)
    echo "[*] contents of $DEST:"
    ls -l "$DEST"
    ;;

  serve)
    port="${2:-8000}"
    ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
    echo "[*] serving $DEST on :$port"
    echo "[*] from your host open:  http://${ip:-<kali-ip>}:$port/"
    cd "$DEST" && exec python3 -m http.server "$port"
    ;;

  newest|'')
    need_one
    extract "$(newest)"
    echo "[*] contents of $DEST:"
    ls -l "$DEST"
    ;;

  *)
    echo "usage: $0 {newest|list|all|serve [port]}" >&2; exit 2
    ;;
esac
