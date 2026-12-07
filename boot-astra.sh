#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v qemu-system-x86_64 >/dev/null; then
  echo 'Install QEMU first (on macOS with Homebrew: brew install qemu).'
  exit 1
fi
exec qemu-system-x86_64 -machine pc -accel tcg -cpu max -m 1024 -smp 2 -vga std -nic none -kernel boot/vmlinuz -initrd boot/initramfs.cpio.gz -append "rdinit=/init console=tty0 loglevel=3 ${ASTRA_KERNEL_ARGS:-}"
