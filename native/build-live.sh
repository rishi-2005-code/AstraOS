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
build="$(mktemp -d "$root/.astra-build.XXXXXX")"
cd "$build"
lb config --distribution bookworm --architectures amd64 --binary-images iso-hybrid \
  --archive-areas "main contrib non-free-firmware" --debian-installer live \
  --bootappend-live "boot=live components username=astra hostname=astraos console=tty0 console=ttyS0,115200n8"
mkdir -p config/package-lists config/includes.chroot/opt/astraos/ai \
  config/includes.chroot/etc/xdg/autostart config/includes.chroot/usr/local/bin \
  config/includes.chroot/etc/systemd/system/multi-user.target.wants
cat > config/package-lists/astra.list.chroot <<'PACKAGES'
live-boot
live-config
live-config-systemd
linux-image-amd64
task-xfce-desktop
lightdm
chromium
python3
poppler-utils
galculator
wine
wine64
debian-installer-launcher
PACKAGES
install -m 0644 "$root/AstraOS.html" config/includes.chroot/opt/astraos/AstraOS.html
install -m 0644 "$root"/ai/*.py "$root"/ai/*.js "$root"/ai/*.css config/includes.chroot/opt/astraos/ai/
install -m 0755 "$root/native/start-desktop.sh" config/includes.chroot/usr/local/bin/astra-desktop
install -m 0755 "$root/native/run-windows-app.sh" config/includes.chroot/usr/local/bin/astra-wine
install -m 0644 "$root/native/astra.desktop" config/includes.chroot/etc/xdg/autostart/astra.desktop
install -m 0644 "$root/native/boot-smoke.py" config/includes.chroot/opt/astraos/boot-smoke.py
install -m 0644 "$root/native/astra-boot-smoke.service" config/includes.chroot/etc/systemd/system/astra-boot-smoke.service
ln -s ../astra-boot-smoke.service config/includes.chroot/etc/systemd/system/multi-user.target.wants/astra-boot-smoke.service
lb build
# live-build runs as root inside Docker. Publish only the finished image to
# the unprivileged VM test runner, keeping the chroot and its mounts private.
iso="$(find . -maxdepth 1 -type f -name '*.iso' -size +0c -print -quit)"
[[ -n "$iso" ]] || { echo "live-build produced no ISO" >&2; exit 1; }
output="$(mktemp -d "$root/astra-live.XXXXXX")"
mv -- "$iso" "$output/AstraOS-amd64.iso"
chmod 0644 "$output/AstraOS-amd64.iso"
chmod 0755 "$output"
printf '\nBuild finished. Test %s/AstraOS-amd64.iso in an isolated VM.\n' "$output"
