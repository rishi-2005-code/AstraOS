#!/usr/bin/env bash
set -euo pipefail
iso="$1"
log="$2"
[[ -f "$iso" ]]
# Extract kernel/initrd from the actual ISO, then boot its live filesystem.
tmp="$(mktemp -d)"
pid=""
cleanup() {
  if [[ -n "$pid" ]]; then
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  fi
  # xorriso preserves the read-only permissions of the ISO directories.
  find "$tmp" -type d -exec chmod u+w {} +
  rm -rf -- "$tmp"
}
trap cleanup EXIT
xorriso -osirrox on -indev "$iso" -extract /live "$tmp/live" >/dev/null
kernel="$(find "$tmp/live" -maxdepth 1 -name 'vmlinuz*' -type f | head -1)"
initrd="$(find "$tmp/live" -maxdepth 1 -name 'initrd*' -type f | head -1)"
[[ -n "$kernel" && -n "$initrd" ]]
qemu-system-x86_64 -accel tcg -m 3072 -smp 2 -display none -serial "file:$log" \
  -no-reboot -nic none -cdrom "$iso" -kernel "$kernel" -initrd "$initrd" \
  -append 'boot=live components username=astra hostname=astraos console=ttyS0,115200n8 astra.smoke=1' &
pid=$!
for _ in $(seq 1 360); do
  if grep -aFq 'ASTRA_BOOT_SMOKE_FAIL' "$log" 2>/dev/null; then
    echo "Guest API check failed" >&2
    tail -100 "$log" >&2
    exit 1
  fi
  if grep -aFq 'ASTRA_BOOT_SMOKE_PASS' "$log" 2>/dev/null; then echo "Guest AI retrieval smoke passed"; exit 0; fi
  kill -0 "$pid" 2>/dev/null || { echo "Guest exited before smoke marker"; exit 1; }
  sleep 2
done
echo "Guest did not report success in 12 minutes" >&2
tail -100 "$log" || true
exit 1
