# AstraOS 0.1

Independent Windows-inspired desktop project, with two separate implementations.

## Browser desktop (recommended for a first look)

Open `AstraOS.html` in Chrome, Safari or Firefox. No install, internet, accounts or API keys needed. If your browser restricts local file storage, use `python3 -m http.server 8000` from this folder and open http://localhost:8000/AstraOS.html. Files and preferences use browser localStorage; export important notes with Download. It cannot run Windows apps, access your host disk freely, or execute shell commands. The web launcher opens external pages in your real browser. Browser shutdown only hides the simulated desktop.

## Native Linux boot prototype

**Repository distribution:** The browser edition is ready to use from this repository. The native source is provided separately in `source/`; the prebuilt Linux kernel, initramfs, object file and preview images are not included in this Git checkout. To run the native prototype, use the separately packaged AstraOS-v0.1.zip build or provide compatible boot files in `boot/`.

In the separately packaged native build, the `boot/` folder contains a Debian Linux x86-64 kernel and a custom initial RAM filesystem with a compiled C graphical desktop. It is not an ISO or Windows clone. It boots directly in QEMU, without touching or installing onto the host disk. No network adapter or guest disk is attached by the provided launch script. The native desktop includes independent movable windows, taskbar, Start menu, simple file explorer, notepad with two real RAM-backed documents, calculator, settings and a restricted terminal. It is deliberately a small prototype: files reset on reboot, no native Windows software compatibility, no web browser, no Wi-Fi, no audio, no package manager and no hardware installer. It uses QEMU standard VGA and PS/2 keyboard/mouse. F1–F6 launch the six apps; Windows/Super toggles Start; click Save to write the native note. The VM is x86-64; Apple Silicon hosts emulate x86 using TCG, not hardware virtualization.

On macOS with Homebrew already installed:

```sh
brew install qemu
cd /path/to/AstraOS
bash boot-astra.sh
```

On Linux install your distribution's `qemu-system-x86` package, then use the same script. Use a fresh extracted copy if downloading through a browser. To open the Linux rescue shell instead of the desktop:

```sh
ASTRA_KERNEL_ARGS=astra.shell=1 bash boot-astra.sh
```

QEMU's window close button stops the VM; Start > Power off requests guest shutdown. Don't use this image as a production OS or store important data in it.

## Verification

- Browser JavaScript app interactions checked in Chromium with an in-memory storage shim because the execution environment blocks file/localhost navigation. The real browser's localStorage persistence across reloads was not independently verified.
- Native C desktop compiled with GCC `-Wall -Wextra` and rendered its desktop to a PPM preview; kernel and gzip/cpio initramfs verified. Full VM boot and real input/framebuffer behavior are not verified because QEMU is unavailable in the build environment.

## Source and licensing

`source/desktop.c`, `source/glyphs.h`, `source/init` and `AstraOS.html` are the custom prototype source. The separately packaged build includes `source/desktop.o` for relinking. Compile on Linux x86-64 with `gcc -static -O2 -Wall -Wextra source/desktop.c -lm -o desktop`. The framebuffer app uses Linux input and framebuffer interfaces; `./desktop --preview` writes `native-preview.ppm` without booting. The kernel is Debian `linux-image-6.12.107+deb13-amd64` version 6.12.107-1; corresponding Debian Linux source: https://sources.debian.org/src/linux/6.12.107-1/ and signed package source https://sources.debian.org/src/linux-signed-amd64/6.12.107%2B1/. BusyBox source: https://sources.debian.org/src/busybox/1%3A1.37.0-6/. glibc source: https://sources.debian.org/src/glibc/2.41-12%2Bdeb13u3/. License and copyright notices for the bundled binaries are included in the separately packaged build under `source/`; bundled components remain under their original licenses. Glyph bitmaps were rasterized from DejaVu Sans Mono; no font file is distributed. Microsoft Windows is not included or affiliated with this project.
