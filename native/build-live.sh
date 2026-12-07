#!/usr/bin/env bash
# Run inside a disposable Debian 12 amd64 VM with live-build installed.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
  echo "Build in a Debian amd64 Linux VM, not directly on macOS." >&2; exit 1
fi
if [[ "$(id -u)" != 0 ]]; then
  echo "Run as root in a disposable build VM: sudo bash native/build-live.sh" >&2; exit 1
fi
command -v lb >/dev/null || { echo "Install live-build first."; exit 1; }
build="$(mktemp -d "$root/astra-live.XXXXXX")"
cd "$build"
lb config --distribution bookworm --architectures amd64 --binary-images iso-hybrid \
  --archive-areas "main contrib non-free-firmware" --debian-installer live \
  --bootappend-live "boot=live components username=astra hostname=astraos"
mkdir -p config/package-lists config/includes.chroot/opt/astraos/ai \
  config/includes.chroot/etc/xdg/autostart config/includes.chroot/usr/local/bin
cat > config/package-lists/astra.list.chroot <<'PACKAGES'
live-boot
live-config
live-config-systemd
linux-image-amd64
task-xfce-desktop
lightdm
chromium
python3
galculator
wine
wine64
debian-installer-launcher
PACKAGES
install -m 0644 "$root/AstraOS.html" config/includes.chroot/opt/astraos/AstraOS.html
install -m 0644 "$root"/ai/*.py "$root"/ai/*.js config/includes.chroot/opt/astraos/ai/
install -m 0755 "$root/native/start-desktop.sh" config/includes.chroot/usr/local/bin/astra-desktop
install -m 0755 "$root/native/run-windows-app.sh" config/includes.chroot/usr/local/bin/astra-wine
install -m 0644 "$root/native/astra.desktop" config/includes.chroot/etc/xdg/autostart/astra.desktop
lb build
printf '\nBuild finished. Inspect ISO in %s before testing in an isolated VM.\n' "$build"
