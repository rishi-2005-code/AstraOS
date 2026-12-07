"""Run from the booted guest; no external network or model downloads."""
import json
import os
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
            request("/api/ingest",{"name":"boot-test","text":"Astra solar inverter test","semantic":False})
            response = json.loads(request("/api/search",{"question":"inverter","semantic":False}))
            assert response["sources"][0]["name"] == "boot-test"
            assert json.loads(request("/api/documents"))["documents"][0]["name"] == "boot-test"
            print("ASTRA_BOOT_SMOKE_PASS",flush=True)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

if __name__ == "__main__":
    main()
