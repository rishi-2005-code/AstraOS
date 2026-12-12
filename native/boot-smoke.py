"""Run from the booted guest; no external network or model downloads."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIGIN = "http://127.0.0.1:18765"
def request(path, data=None):
    req = urllib.request.Request(ORIGIN + path,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Origin":ORIGIN,"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=5) as response:
        return response.read()

def main():
    with tempfile.TemporaryDirectory() as directory:
        proc = subprocess.Popen([sys.executable,str(ROOT/"ai/server.py"),"--port","18765",
                                 "--db",str(Path(directory)/"smoke.sqlite")])
        try:
            for _ in range(30):
                if proc.poll() is not None:
                    raise RuntimeError("AI backend exited")
                try:
                    if b"AstraOS" in request("/"):
                        break
                except OSError:
                    time.sleep(1)
            else:
                raise RuntimeError("Desktop failed to start")
            assert b"AstraAdvanced" in request("/ai/advanced.js")
            assert b"AstraAI" in request("/ai/assistant.js")
            assert b"astraIcon" in request("/ai/desktop.js")
            assert b".ai-work" in request("/ai/workspace.css")
            assert shutil.which("pdftotext"), "Poppler missing"
            assert json.loads(request("/api/providers"))["profiles"][0]["id"] == "ollama"
            request("/api/ingest",{"name":"boot-test","text":"Astra solar inverter test","semantic":False})
            response = json.loads(request("/api/search",{"question":"inverter","semantic":False}))
            assert response["sources"][0]["name"] == "boot-test"
            assert json.loads(request("/api/documents"))["documents"][0]["name"] == "boot-test"
            answer = json.loads(request("/api/ask", {
                "question": "inverter", "source": "boot-test", "extract": True}))
            assert answer["mode"] == "extract" and "inverter" in answer["answer"]
            assert "[S1]" in answer["answer"] and answer["sources"][0]["name"] == "boot-test"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("ASTRA_BOOT_SMOKE_FAIL", flush=True)
        raise
    print("ASTRA_BOOT_SMOKE_PASS", flush=True)
