import base64
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from engine import Library, Ollama
from media import vision
from providers import Compatible, Profiles, local_endpoint


class ProfileTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {
            "ASTRA_OPENAI_BASE": "http://127.0.0.1:1234/v1",
            "ASTRA_OPENAI_KEY": "private-fixture",
            "ASTRA_OPENAI_MODEL": "writer",
            "ASTRA_OPENAI_EMBED_MODEL": "vec",
            "ASTRA_OPENAI_VISION_MODEL": "sight",
            "ASTRA_PROVIDER": "ollama",
        })
        env.start()
        self.addCleanup(env.stop)
        self.profiles = Profiles(Ollama(model="default", embedding_model="vec"))
        self.model = self.profiles.select({"provider": "openai"})

    def test_only_local_config(self):
        self.assertEqual(local_endpoint("http://localhost:1234/"), "http://127.0.0.1:1234/v1")
        self.assertEqual(local_endpoint("http://[::1]:8000/v1/"), "http://[::1]:8000/v1")
        for url in ["https://external.invalid:443", "http://127.0.0.1:12/?token=x",
                    "http://host@localhost:1234", "file:///tmp", "http://localhost:444/other"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                local_endpoint(url)

    def test_request_choices_are_isolated(self):
        chosen = self.profiles.select({"provider": "openai", "model": "coder"})
        self.assertEqual(chosen.model, "coder")
        self.assertEqual(self.model.model, "writer")
        self.assertEqual(self.profiles.select({}).model, "default")
        for data in [{"model": ""}, {"provider": "remote"}, {"model": []}]:
            with self.assertRaises(ValueError):
                self.profiles.select(data)

    def test_catalog_and_embeddings(self):
        self.model.request = lambda *a, **kw: {"data": [{"id": "writer"}]}
        self.profiles.models["ollama"].request = lambda *a, **kw: {"models": []}
        info = self.profiles.catalog()
        self.assertEqual(info["profiles"][1]["models"], ["writer"])
        self.assertNotIn("private-fixture", json.dumps(info))
        self.model.request = lambda *a: {"data": [
            {"index": 1, "embedding": [2]}, {"index": 0, "embedding": [4]}]}
        self.assertEqual(self.model.embed(["a", "b"]), [[4], [2]])
        for idx in (0, 3, False):
            self.model.request = lambda *a: {"data": [
                {"index": 0, "embedding": [2]}, {"index": idx, "embedding": [4]}]}
            with self.assertRaises(RuntimeError):
                self.model.embed(["a", "b"])

    def test_chat_and_vision(self):
        with patch.object(self.model, "request", return_value={"choices": [
                {"message": {"content": "ok"}}]}) as request:
            self.assertEqual(self.model.chat([]), "ok")
            self.assertEqual(request.call_args.args[0], "/chat/completions")
            image = base64.b64encode(b"\x89PNG\r\n\x1a\nimage").decode()
            self.assertEqual(vision(self.model, "what?", image)["model"], "sight")
            self.assertEqual(request.call_args.args[1]["messages"][1]["content"][1]
                             ["image_url"]["url"], "data:image/png;base64," + image)
        for bad in [None, {}, {"choices": []}, {"choices": [{"message": {"content": " "}}]}]:
            with patch.object(self.model, "request", return_value=bad), self.assertRaises(RuntimeError):
                self.model.chat([])

    def test_index_identity_includes_provider(self):
        with tempfile.TemporaryDirectory() as folder:
            library = Library(Path(folder) / "db", self.model)
            self.model.embed = lambda texts: [[1] for t in texts]
            library.ingest("first", "battery", True)
            local = self.profiles.select({})
            local.embed = lambda texts: self.fail("incompatible vectors must not be compared")
            self.assertEqual(library.bind(local).search("bicycle", True), [])
            self.assertEqual(library.search("bicycle", True)[0]["name"], "first")
