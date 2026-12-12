"""Local model profiles. Request bodies select names, never URLs or credentials."""
import copy
import os
from urllib.parse import urlsplit

from engine import Ollama, validate_vectors


def local_endpoint(url):
    """Use a literal loopback address and an explicit port. Never follow redirects."""
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        raise ValueError("Invalid ASTRA_OPENAI_BASE") from None
    if (parsed.scheme not in ("http", "https") or not port
            or parsed.hostname not in ("127.0.0.1", "::1", "localhost")
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or parsed.path.rstrip("/") not in ("", "/v1")):
        raise ValueError("Use a local endpoint such as http://127.0.0.1:1234/v1")
    host = "[::1]" if parsed.hostname == "::1" else "127.0.0.1"
    return f"{parsed.scheme}://{host}:{port}/v1"


def model_name(name):
    if (not isinstance(name, str) or not name.strip() or len(name) > 240
            or any(ord(c) < 32 for c in name)):
        raise ValueError("Invalid model name")
    return name.strip()


class Compatible(Ollama):
    """OpenAI-style JSON inference on an explicitly configured local server."""

    label = "OpenAI compatible"
    provider = "openai"

    def __init__(self, url):
        super().__init__()
        self.base = local_endpoint(url)
        self.model = os.environ.get("ASTRA_OPENAI_MODEL", "").strip()
        self.embedding_model = os.environ.get("ASTRA_OPENAI_EMBED_MODEL", "").strip()
        self.vision_model = os.environ.get("ASTRA_OPENAI_VISION_MODEL", "").strip()
        self.key = os.environ.get("ASTRA_OPENAI_KEY", "")

    @property
    def embedding_id(self):
        # Distinguish providers, including identically named models on two ports.
        return f"{self.base}::{self.embedding_model}" if self.embedding_model else None

    def status(self):
        try:
            payload = self.request("/models", timeout=3)
            items = payload.get("data") if isinstance(payload, dict) else None
            if not isinstance(items, list):
                raise RuntimeError("Invalid model catalog")
            names = [row["id"] for row in items
                     if isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"].strip()]
            online = True
        except RuntimeError:
            names, online = [], False
        return {"online": online, "models": names, "chat_model": self.model,
                "embedding_model": self.embedding_model}

    def chat(self, messages, *, model=None):
        name = model or self.model
        if not name:
            raise RuntimeError("Select an installed model under Models.")
        data = self.request("/chat/completions", {
            "model": name, "messages": messages, "temperature": 0.2,
            "max_tokens": 600, "stream": False,
        })
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            content = None
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Invalid local chat completion")
        return content.strip()

    def describe(self, question, image, mime, instruction):
        name = self.vision_model or self.model
        response = self.chat([
            {"role": "system", "content": instruction},
            {"role": "user", "content": [
                {"type": "text", "text": question},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{image}"}},
            ]},
        ], model=name)
        return {"answer": response, "mode": "vision", "model": name, "sources": []}

    def embed(self, texts):
        if not texts:
            return []
        if not self.embedding_model:
            raise RuntimeError("Set ASTRA_OPENAI_EMBED_MODEL or disable hybrid retrieval.")
        data = self.request("/embeddings", {"model": self.embedding_model, "input": texts})
        rows = data.get("data") if isinstance(data, dict) else None
        if not isinstance(rows, list) or len(rows) != len(texts):
            raise RuntimeError("Invalid embedding response")
        vectors = [None] * len(texts)
        seen = set()
        for row in rows:
            index = row.get("index") if isinstance(row, dict) else None
            if type(index) is not int or not 0 <= index < len(texts) or index in seen:
                raise RuntimeError("Invalid embedding indices")
            seen.add(index)
            vectors[index] = row.get("embedding")
        return validate_vectors(vectors, len(texts))


class Profiles:
    def __init__(self, default):
        self.models = {"ollama": default}
        url = os.environ.get("ASTRA_OPENAI_BASE", "").strip()
        if url:
            self.models["openai"] = Compatible(url)
        self.default = os.environ.get("ASTRA_PROVIDER", "ollama").strip()
        if self.default not in self.models:
            raise ValueError("ASTRA_PROVIDER must name a configured local provider")

    def select(self, data):
        key = data.get("provider", self.default)
        if not isinstance(key, str) or key not in self.models:
            raise ValueError("Unknown local model provider")
        model = self.models[key]
        if "model" in data:
            # A selection in one tab must never change another request's model.
            model = copy.copy(model)
            model.model = model_name(data["model"])
        return model

    def catalog(self):
        rows = []
        for name, model in self.models.items():
            status = model.status()
            status.update(id=name, label=model.label, vision_model=model.vision_model)
            rows.append(status)
        return {"default": self.default, "profiles": rows}
