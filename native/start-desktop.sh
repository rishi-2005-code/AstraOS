#!/usr/bin/env bash
# Starts only as the logged-in user; no root browser or disabled sandbox.
set -euo pipefail
[[ "$(id -u)" != 0 ]] || { echo "Refusing to run desktop as root"; exit 1; }
root=/opt/astraos
[[ -r "$root/AstraOS.html" ]] || root="$(cd "$(dirname "$0")/.." && pwd)"
state="$HOME/.astraos"
mkdir -p "$state"
chmod 700 "$state"
# Hold a per-user lock for the lifetime of the browser and server.
exec 9>"$state/desktop.lock"
flock -n 9 || exit 0
python3 "$root/ai/server.py" >"$state/server.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
ready=0
for _ in $(seq 1 60); do
  kill -0 "$pid" 2>/dev/null || { echo "Astra server failed"; exit 1; }
  if python3 -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8765/api/status",timeout=5).close()' 2>/dev/null; then ready=1; break; fi
  sleep 1
done
[[ "$ready" = 1 ]] || { echo "Server did not become ready"; exit 1; }
chromium --app=http://127.0.0.1:8765 --user-data-dir="$state/chromium" --no-first-run
