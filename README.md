# AstraOS 0.4

AstraOS is a desktop prototype with a local AI assistant. Search a file, check a citation, ask about a selection in Notepad, and save an answer alongside your notes. The desktop runs in a browser on macOS, Linux and Windows. A separate experimental Debian image starts the same desktop in a Linux session.

![AstraOS showing a cited answer extracted from sample solar lab notes without a running language model](docs/intelligence.png)

## Start on your computer

Install Python 3.10 or newer. The desktop and basic search use the Python standard library. No model download or API key is required to try them.

```bash
git clone https://github.com/rishi-2005-code/AstraOS.git
cd AstraOS
python3 ai/server.py --open
```

On macOS you can also double-click **Start-AstraOS.command** in the cloned folder, or run `bash Start-AstraOS.command`. On Windows use `py ai/server.py --open`. If you already have a clean clone, run `git pull --ff-only` inside it to update.

The desktop opens at [127.0.0.1:8765](http://127.0.0.1:8765). Keep the terminal open. Press **Ctrl+C** there to shut down the service. If the port is occupied, pass `--port 8766`. Browser storage is separate for each port. Opening the HTML file directly provides a desktop preview with no AI backend.

## Try it without a model

1. Press **⌘K** on macOS or **Ctrl+K** on Linux or Windows. You can also open **Astra Intelligence** from the taskbar.
2. Choose **Import a file**. Select a PDF, DOCX, Markdown or text file and confirm the local import. Alternatively, go to **Library → Desktop notes** and attach a sample note.
3. Select **Excerpts** and ask a question using terms from the text. Expand a source such as **[S1]** to verify the answer. Use **Overview** on an indexed file to sample its contents without needing a matching keyword.
4. Click the notebook icon beside the answer to save a new Markdown document in the browser's **Documents** folder. The download icon exports the entire conversation with evidence. Markdown exports preserve questions, answers and source text in literal blocks so embedded images and HTML stay inactive when rendered.

In Notepad, **⌘F** or **Ctrl+F** finds literal text. **Enter** and **Shift+Enter** cycle through matches. Press **Escape** to keep the match selected, then choose **Ask Astra** to attach it.

A dot beside the Notepad title marks unsaved edits. Use **⌘S** or **Ctrl+S** to save. Notepad asks before discarding edits when closing or switching files.

For temporary context, select text in **Notepad** and choose **Ask Astra**. An empty selection attaches the entire note, up to 12,000 characters. **Ask Astra** in File Explorer works on the saved version. Neither route adds the text to the index. Choose **Index** in the library to keep a searchable copy.

### Choose how Astra answers

| Mode | What it uses |
| --- | --- |
| Chat | Your message and up to four recent chat turns for that model in the current conversation. Documents and attached notes stay out of general chat. |
| Ask files | Evidence from one selected document, the whole library, or an attached note. If generation fails, Astra shows cited excerpts. |
| Overview | Up to eight passages distributed across a selected file, including the beginning and end. A notice reports partial coverage. |
| Research | A local model plans searches, combines results, drafts an answer and checks it against the retrieved evidence. The selected document limits every search. |
| Search | Keyword matches, optionally combined with embeddings when **Hybrid** is enabled. Surround the entire query with straight double quotes to match a literal phrase within a passage, ignoring case and extra whitespace. Quoted search skips embeddings. |
| Excerpts | Up to three verbatim passages with source IDs. This mode skips model and embedding calls. |

When a model gives a document answer without a matching source label, the desktop shows direct excerpts first. Expand **Review uncited model draft** to inspect the original response. Copy, save, export and voice playback use the excerpts in this case. A matching label only establishes that the passage exists. Always verify that it supports the claim.

**Enter** sends a question. **Shift+Enter** adds a line. **Cancel** stops waiting for an answer. A model server may finish an outstanding request. A question typed in Start, or a transcript sent from Command Center, opens as an editable draft.

## Connect a local model

### Ollama

Start [Ollama](https://ollama.com/) on the same computer. Download the models you need. The first command installs the default chat model. The other two are optional for embeddings and vision.

```bash
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
ollama pull gemma3:4b
```

Open **Models → Refresh**, select a chat-capable model and click **Use model**. The choice lasts for the browser tab and also applies to Command Center. Choose **Chat** to start a conversation. Use `ASTRA_CHAT_MODEL`, `ASTRA_EMBED_MODEL` and `ASTRA_VISION_MODEL` to override the defaults before starting the server.

### OpenAI-compatible servers on your computer

Start a compatible local server such as LM Studio or llama.cpp. Use the port shown by that server. For example, on macOS or Linux run

```bash
ASTRA_OPENAI_BASE=http://127.0.0.1:1234/v1 python3 ai/server.py --open
```

Select **Models → OpenAI compatible**. The adapter uses the model catalog, non-streaming chat completions and optional embeddings endpoints under `/v1`. The server must support the requested feature. Image analysis requires a multimodal model that accepts image data URLs.

| Optional environment variable | Purpose |
| --- | --- |
| `ASTRA_PROVIDER=openai` | Start with the configured compatible server. The default is `ollama`. |
| `ASTRA_OPENAI_MODEL` | Set the default chat model ID. |
| `ASTRA_OPENAI_EMBED_MODEL` | Specify the embedding model ID for indexing and hybrid retrieval. |
| `ASTRA_OPENAI_VISION_MODEL` | Use a separate vision model. Otherwise image requests use the selected chat model. |
| `ASTRA_OPENAI_KEY` | Supply a bearer token only if required by your local server. Keep it out of Git and browser settings. |

Only local endpoints with an explicit port are accepted. The browser can select configured providers and models. Server URLs and credentials stay on the backend. Use a trusted local inference service and verify its own network and logging settings before sharing private material.

### Files and indexing

- Import PDF, DOCX or UTF-8 files with the extensions `.txt`, `.md`, `.csv`, `.json`, `.log`, `.py`, `.js` or `.ts`. Upload limits are 3 MiB and 120,000 characters. PDF import supports up to 100 pages of selectable text. Scans need OCR first.
- PDF import uses Poppler's `pdftotext`. On macOS with Homebrew, run `brew install poppler`. On Debian or Ubuntu, install `poppler-utils`. Other formats work independently of Poppler.
- Select **Index with embeddings** before an import to enable semantic matching. To change embedding models, use the circular arrow next to the file in **Library**. This recomputes vectors from stored text. When compatible embeddings are unavailable Astra can still search by keyword.
- Importing under the same name replaces the previous index entry after confirmation. Deleting an entry removes active indexed passages. The original file and earlier conversation excerpts remain.

### What is saved

Conversations live in the Intelligence window until it closes or reloads. Up to ten threads and forty exchanges per thread are retained. Saving an answer explicitly includes its evidence. Browser notes and preferences use local storage. Download important files before clearing site data.

The text index and optional vectors use a plaintext SQLite database at `~/.astraos/knowledge.sqlite3`. Override it with `--db /path/to/knowledge.sqlite3`. Removal is not secure erasure. Keep the loopback service private. It assumes a single trusted user. Check generated claims against the evidence, especially for untrusted documents.

## Command Center

- **Vision** accepts a PNG or JPEG up to 2 MiB. Select an image, enter a question and choose **Analyze image**.
- **Voice** supports push-to-talk and audio upload. Install `python3 -m pip install -r requirements-voice.txt` in a virtual environment. Set `ASTRA_WHISPER_DIR` to a local CTranslate2 Whisper model directory. Microphone recording stops after 25 seconds. Use WebM, WAV or Ogg. Safari MP4 input is unsupported. Review the transcript before sending it. Speech playback uses an available local browser voice.
- **Security center** displays static file and URL indicators. It does not open the URL or execute the uploaded file. Treat the results as preliminary checks.
- **System control** can show OS and disk information or open an installed calculator. Review and confirm the exact proposed action. There is no general shell execution.

### Optional smart lights

Set the Home Assistant address and allowed light entities in the server environment. Replace the example values. In Bash, read the token privately before launching AstraOS.

```bash
export ASTRA_HA_URL=http://192.168.1.20:8123
export ASTRA_HA_LIGHTS=light.office,light.bedroom
read -rs ASTRA_HA_TOKEN
export ASTRA_HA_TOKEN
python3 ai/server.py --open
```

Use a dedicated account with limited permissions and a trusted network. Prefer HTTPS with a valid certificate. Each status, on or off action needs a single-use confirmation that expires. This integration stays disabled without credentials.

## Experimental Debian desktop

In a disposable Debian 12 amd64 build VM with live-build and debootstrap installed, run `sudo bash native/build-live.sh`. The build writes the finished image under `astra-live.*/AstraOS-amd64.iso`. A separate private build directory contains the live-build workspace. The image includes XFCE, Chromium, Python, Poppler, Wine and the desktop. The logged-in user session starts the backend and Chromium. Install model software and weights separately.

Test the image in a disposable VM. The installer can erase the selected disk. Apple Silicon requires x86-64 emulation for this build. Use `astra-wine` only for trusted Windows executables. Wine compatibility varies and does not isolate untrusted programs.

The [image workflow](https://github.com/rishi-2005-code/AstraOS/actions/workflows/native-iso.yml) boots the live filesystem in QEMU and checks the guest's desktop assets, model catalog, file indexing and cited excerpts. This automated check does not exercise a disk installation or real hardware.

## Development checks

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q ai
for file in ai/*.js; do node --check "$file" || exit 1; done
for file in native/*.sh Start-AstraOS.command; do bash -n "$file" || exit 1; done
```

For the optional browser test, install Playwright in a development environment. The test uses a temporary database and a local model protocol fixture.

```bash
python3 -m pip install playwright
python3 -m playwright install chromium
python3 tests/desktop_smoke.py
```

Set `CHROMIUM_BIN` to test with an existing Chromium executable. These checks verify integration behavior. Model quality, physical devices, speech hardware and Windows applications require separate testing.

## Original framebuffer prototype

The separate v0.1 archive includes an x86-64 Linux kernel, initramfs and a small C desktop. Its RAM-backed files reset when the VM exits. The AI workspace runs in the browser and Debian editions. The Git checkout includes the framebuffer sources. The old kernel, initramfs and object file are distributed separately.

For that archive, install QEMU (`brew install qemu` on macOS or `qemu-system-x86` on Linux) and run `bash boot-astra.sh` in the extracted directory. Use **F1–F6** for its apps and **Super** for Start. The provided launcher attaches no disk or network. To open the rescue shell run `ASTRA_KERNEL_ARGS=astra.shell=1 bash boot-astra.sh`.

## Source and licensing

`source/desktop.c`, `source/glyphs.h`, `source/init` and `AstraOS.html` are the custom prototype source. The separately packaged build includes `source/desktop.o` for relinking. Compile on Linux x86-64 with `gcc -static -O2 -Wall -Wextra source/desktop.c -lm -o desktop`. The framebuffer app uses Linux input and framebuffer interfaces; `./desktop --preview` writes `native-preview.ppm` without booting. The kernel is Debian `linux-image-6.12.107+deb13-amd64` version 6.12.107-1; corresponding Debian Linux source: https://sources.debian.org/src/linux/6.12.107-1/ and signed package source https://sources.debian.org/src/linux-signed-amd64/6.12.107%2B1/. BusyBox source: https://sources.debian.org/src/busybox/1%3A1.37.0-6/. glibc source: https://sources.debian.org/src/glibc/2.41-12%2Bdeb13u3/. License and copyright notices for the bundled binaries are included in the separately packaged build under `source/`; bundled components remain under their original licenses. Glyph bitmaps were rasterized from DejaVu Sans Mono; no font file is distributed. Microsoft Windows is not included or affiliated with this project.
