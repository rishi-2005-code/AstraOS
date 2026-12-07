#!/usr/bin/env bash
# Compatibility helper; Wine is not a security sandbox.
set -euo pipefail
[[ "$(id -u)" != 0 ]] || { echo "Never run Wine as root"; exit 1; }
[[ $# = 1 && -f "$1" && ! -L "$1" ]] || { echo "Usage: astra-wine /path/to/trusted.exe"; exit 1; }
file="$(realpath -- "$1")"
[[ "${file,,}" == *.exe ]] || { echo "Only .exe files are supported"; exit 1; }
command -v wine >/dev/null || { echo "Wine is not installed"; exit 1; }
echo "Wine programs can access your files. Only run software you trust; use an isolated VM for unknown programs."
printf 'Run %s ? [y/N] ' "$file"
read -r yes
[[ "$yes" = y || "$yes" = Y ]] || exit 0
export WINEPREFIX="$HOME/.astraos/wine-prefix"
exec wine "$file"
