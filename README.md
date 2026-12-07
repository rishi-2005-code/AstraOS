# AstraOS 0.2 — AI Edition

AstraOS is an independent Windows-inspired desktop prototype with an AI-native browser desktop and an experimental, separate Linux framebuffer desktop.

## Run Astra Intelligence (macOS, Linux or Windows)

Install Python 3.10+ and [Ollama](https://ollama.com/). The AI backend uses Python's standard library only.

```bash
git clone https://github.com/rishi-2005-code/AstraOS.git
cd AstraOS
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
python3 ai/server.py
```

Start Ollama separately if it is not already running (`ollama serve`). Open **http://127.0.0.1:8765**, launch **Astra Intelligence** from Start or the taskbar, and import a text document. Select hybrid vector search before indexing if you want embeddings. Ask a question in RAG mode; expand the retrieved evidence to verify the citations. Keyword search and indexing work even when Ollama is offline (leave hybrid unchecked). General chat does not use the document library. The assistant does not execute host commands.

Configuration: set `ASTRA_CHAT_MODEL` or `ASTRA_EMBED_MODEL` before starting the server to use different installed Ollama models. Re-index existing documents after changing the embedding model. Use `--db /path/to/knowledge.sqlite3` to override the default database at `~/.astraos/knowledge.sqlite3`. The database is plaintext, not encrypted; deleting a document removes its active indexed chunks, but is not secure erasure. The local model can still hallucinate, and citation IDs alone do not guarantee factual entailment. Document instructions are treated as untrusted data, but this is not a guarantee against prompt injection. Do not expose this server publicly: it assumes a trusted local user, binds only to IPv4 loopback and has no multi-user authentication.

### Verify

```bash
python3 -m unittest discover -s tests -v
node --check ai/assistant.js
```

Tests use a fake model, so they require no model downloads. A real Ollama installation is required to evaluate generation and embeddings end-to-end. The native Linux boot prototype does not currently run the AI backend; AI features run in the browser desktop. PDF and DOCX parsing, actual OS-level automation, voice control and Windows app compatibility are future work.

## Original desktop and native prototype (v0.1)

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
