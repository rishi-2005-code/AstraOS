# AstraOS 0.3 — AI Command Center

AstraOS is a Windows-inspired desktop prototype with a local AI backend and an experimental Debian live/installer build configuration.

## Quick start

Install Python 3.10+ and Ollama. On macOS, Linux or Windows (use python instead of python3 if needed):

```bash
git clone https://github.com/rishi-2005-code/AstraOS.git
cd AstraOS
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
ollama pull gemma3:4b
python3 ai/server.py
```

Start Ollama separately if it is not running. Open http://127.0.0.1:8765. Astra Intelligence provides general chat, document search and RAG; Astra Command Center provides the advanced features below. The optional vision model consumes additional disk and RAM; pull it only if needed.

| Feature | How to use |
| --- | --- |
| Multi-agent RAG | Import documents in Astra Intelligence, then choose Research documents in Command Center. Planner, retriever, writer and reviewer run in a bounded sequence. |
| Vision | Select PNG/JPEG (2 MiB limit), enter a question, click Analyze image. Model configurable via ASTRA_VISION_MODEL. |
| JARVIS voice | Install optional local speech support below; record or upload audio and review the transcript before submitting. Speak last answer uses a local system voice when available. |
| Security center | Inspect a file or URL without executing or visiting it; optional local LLM explanation uses only indicators. Not antivirus. |
| System actions | Ask for a supported action or choose manually, then confirm its exact description. Supports OS and disk info and launching an installed calculator. No arbitrary shell or elevated privileges. |
| Smart home | Configure Home Assistant light entities as below. Confirm status/on/off individually. |
| Windows compatibility | In the experimental native Linux build, use astra-wine with a trusted .exe. Wine compatibility varies; it is not a sandbox. |

### Offline voice configuration

Use a Python virtual environment, then install the optional dependency with `python3 -m pip install -r requirements-voice.txt`. Obtain a CTranslate2 Whisper model (for example Systran/faster-whisper-small from Hugging Face) into a local directory, then set `ASTRA_WHISPER_DIR=/absolute/path/to/model` before starting the server. No automatic model download occurs during transcription. Browser microphone access requires permission. Chromium WebM or uploaded WAV/Ogg are supported; Safari's MP4 recording is not supported. Recording stops after 25 seconds. Voice is push-to-talk, not always listening.

### Home Assistant (optional)

Configure the server environment, not the browser:

```bash
export ASTRA_HA_URL=http://192.168.1.20:8123
export ASTRA_HA_LIGHTS=light.office,light.bedroom
read -rs ASTRA_HA_TOKEN; export ASTRA_HA_TOKEN
python3 ai/server.py
```

Replace the example private IPv4 address and light entities with your own. The token is a Home Assistant access token; use a dedicated minimally privileged account where possible, never commit the token. Prefer HTTPS with a valid certificate or a trusted isolated LAN. Only configured light entities and status/on/off operations are accepted. The integration is disabled when no URL/token is configured. Actions use expiring single-use confirmations; the local API assumes a trusted user, not a multi-user or adversarial security boundary.

### Experimental native Linux edition

In a disposable Debian 12 amd64 build VM, install live-build, debootstrap and the usual build prerequisites. Run `sudo bash native/build-live.sh` in a clone. It creates a new build directory, requests a Debian hybrid ISO and live installer, and includes XFCE, Chromium, Python, Wine and AstraOS. The XFCE session autostarts the local backend and browser app as the logged-in user, with the Chromium sandbox enabled. The build does not bundle Ollama or model weights. Install Ollama in the guest separately from its official instructions, then pull the models above; keyword search and security triage are available without Ollama. Boot the resulting ISO in a disposable VM before attempting installation; the installer can erase the selected guest disk. Do not test on your host drive. Apple Silicon users need x86-64 emulation for this build. The ISO has not been built or booted in the development environment.

Reference: https://manpages.debian.org/bookworm/live-build/lb_config.1.en.html and https://live-team.pages.debian.net/live-manual/html/live-manual/customizing-installer.en.html.

### Verification and boundaries

```bash
python3 -m unittest discover -s tests -v
node --check ai/assistant.js
node --check ai/advanced.js
```

Tests use fake models and fake devices. Actual microphone, real LLM inference, smart lights, Wine apps and native ISO installation require separate testing. RAG citations and model review cannot guarantee correctness; the scanner is heuristic. The plaintext SQLite database and model files are local, not encrypted. No automatic shell, filesystem modifications, financial actions, surveillance, or unrestricted IoT automation are provided. Never expose the loopback API publicly.

## Previous architecture and documentation

### AstraOS 0.2 AI engine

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

Tests use a fake model, so they require no model downloads. A real Ollama installation is required to evaluate generation and embeddings end-to-end. The original framebuffer boot prototype does not run the AI backend; the separate experimental Debian live-build configuration above integrates the browser desktop and AI backend. PDF and DOCX parsing remain future work.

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
