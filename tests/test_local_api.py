"""Exercise the desktop HTTP routes against an isolated model protocol fixture."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.request import build_opener, ProxyHandler, Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from engine import Library, Ollama
from server import handler


class Offline(Ollama):
    def request(self, *args, **kwargs):
        raise RuntimeError("Offline for the test")


class Fixture(BaseHTTPRequestHandler):
    def reply(self, body):
        buf = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(buf)))
        self.end_headers()
        self.wfile.write(buf)

    def do_GET(self):
        if self.path != "/v1/models":
            return self.send_error(404)
        self.reply({"data": [{"id": "writer"}, {"id": "coder"}]})

    def do_POST(self):
        if self.headers.get("Authorization") != "Bearer test-only":
            return self.send_error(401)
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, data))
        if self.path == "/v1/embeddings":
            self.reply({"data": [{"index": i, "embedding": [1.0, 0.5]}
                                 for i in reversed(range(len(data["input"])))]})
        elif self.path == "/v1/chat/completions":
            answer = "Fixture answer [S1]" if "passages" in data["messages"][-1]["content"] else "Chat reply"
            if "uncited test" in data["messages"][-1]["content"]:
                answer = "Unverified model response"
            self.reply({"choices": [{"message": {"content": answer}}]})
        else:
            self.send_error(404)

    def log_message(self, *args):
        pass


@contextmanager
def running(server):
    with server:
        worker = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join(timeout=2)


@contextmanager
def desktop():
    loopback = ("127.0.0.1", 0)
    fixture = ThreadingHTTPServer(loopback, Fixture)
    fixture.calls = []
    with TemporaryDirectory() as directory, running(fixture) as endpoint:
        env = {
            "ASTRA_OPENAI_BASE": endpoint, "ASTRA_OPENAI_KEY": "test-only",
            "ASTRA_OPENAI_MODEL": "writer", "ASTRA_OPENAI_EMBED_MODEL": "vec",
            "ASTRA_OPENAI_VISION_MODEL": "vision", "ASTRA_PROVIDER": "ollama",
            "ASTRA_HA_URL": "", "ASTRA_HA_TOKEN": "", "ASTRA_HA_LIGHTS": "",
        }
        api = ThreadingHTTPServer(loopback, None)
        with patch.dict("os.environ", env):
            library = Library(Path(directory) / "db", Offline())
            api.RequestHandlerClass = handler(library, api.server_port)
        with running(api) as origin:
            yield origin, fixture.calls


class LocalApiTests(unittest.TestCase):
    def test_provider_selection_and_grounded_requests(self):
        with desktop() as (url, calls):
            def request(path, data=None):
                req = Request(url + "/api/" + path, headers={"Content-Type": "application/json",
                                                             "Origin": url},
                              data=json.dumps(data).encode() if data is not None else None)
                with build_opener(ProxyHandler({})).open(req, timeout=4) as response:
                    return json.load(response)

            catalog = request("providers")
            self.assertEqual(catalog["profiles"][1]["models"], ["writer", "coder"])
            self.assertNotIn("test-only", json.dumps(catalog))
            profile = {"provider": "openai", "model": "coder"}
            request("ingest", {"name": "paper", "text": "Motor rating. " * 100})
            request("ingest", {"name": "unrelated", "text": "Private 99"})
            request("reindex", {**profile, "name": "paper"})
            answer = request("ask", {**profile, "question": "power?", "source": "paper", "semantic": True})
            self.assertEqual(answer["answer"], "Fixture answer [S1]")
            self.assertEqual([data["model"] for _, data in calls], ["vec", "vec", "coder"])
            self.assertNotIn("Private 99", repr(calls))
            overview = request("ask", {"source": "paper", "question": "Overview", "overview": True,
                                       "extract": True})
            self.assertEqual(overview["mode"], "extract")
            self.assertEqual(len(calls), 3)
            for phrase, matched in [('"motor rating."', True), ('"rating motor"', False)]:
                result = request("search", {**profile, "question": phrase, "semantic": True})
                self.assertEqual(bool(result["sources"]), matched)
            self.assertEqual(len(calls), 3)

    def test_note_attachment_never_indexes_or_calls_model_in_excerpt_mode(self):
        with desktop() as (url, calls):
            body = {"question": "torque", "provider": "openai", "extract": True,
                    "note": {"name": "draft", "text": "Torque is 5 Nm."}}
            opener = build_opener(ProxyHandler({}))
            req = Request(url + "/api/ask", data=json.dumps(body).encode(),
                          headers={"Content-Type": "application/json", "Origin": url})
            with opener.open(req, timeout=4) as response:
                self.assertIn("5 Nm", json.load(response)["answer"])
            with opener.open(url + "/api/documents", timeout=4) as response:
                self.assertEqual(json.load(response)["documents"], [])
            self.assertEqual(calls, [])
