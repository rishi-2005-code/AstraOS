"""Serve AstraOS and its private AI API on IPv4 loopback only."""
import argparse
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore, Thread
from engine import Library, Ollama
from agents import research
from providers import Profiles
from media import Speech, vision
from documents import extract_file
from security import scan_url, scan_file, explain
from actions import Actions

ROOT = Path(__file__).resolve().parent.parent
MAX_REQUEST = 6_000_000
STATIC = {"/ai/workspace.css":("ai/workspace.css","text/css; charset=utf-8"),
          "/ai/desktop.js":("ai/desktop.js","text/javascript; charset=utf-8"),
          "/":("AstraOS.html","text/html; charset=utf-8"),
          "/AstraOS.html":("AstraOS.html","text/html; charset=utf-8"),
          "/ai/assistant.js":("ai/assistant.js","text/javascript; charset=utf-8"),
          "/ai/advanced.js":("ai/advanced.js","text/javascript; charset=utf-8")}

def handler(library, port):
    host = f"127.0.0.1:{port}"
    origin = f"http://{host}"
    slots = BoundedSemaphore(2)
    profiles = Profiles(library.model)
    actions = Actions()
    speech = Speech()
    class Handler(BaseHTTPRequestHandler):
        timeout = 15

        def send_response_headers(self, status, mime, length):
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(length))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; "
                "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
            self.end_headers()

        def reply(self, status, obj):
            data = json.dumps(obj,ensure_ascii=False).encode("utf-8")
            self.send_response_headers(status,"application/json; charset=utf-8",len(data))
            self.wfile.write(data)

        def trusted(self, write=False):
            if self.headers.get("Host") != host:
                self.reply(403,{"error":"Invalid host. Open "+origin})
                return False
            request_origin = self.headers.get("Origin")
            if (write and request_origin != origin) or (request_origin and request_origin != origin):
                self.reply(403,{"error":"Cross-origin request rejected"})
                return False
            if self.headers.get("Sec-Fetch-Site") in ("cross-site","same-site"):
                self.reply(403,{"error":"Cross-site request rejected"})
                return False
            return True

        def do_GET(self):
            if not self.trusted():
                return
            if self.path in STATIC:
                path,mime = STATIC[self.path]
                try:
                    data = (ROOT/path).read_bytes()
                except OSError:
                    return self.reply(404,{"error":"Asset missing"})
                self.send_response_headers(200,mime,len(data))
                self.wfile.write(data)
            elif self.path == "/api/status":
                self.reply(200,profiles.select({}).status())
            elif self.path == "/api/providers":
                self.reply(200, profiles.catalog())
            elif self.path == "/api/actions":
                self.reply(200,actions.choices())
            elif self.path == "/api/documents":
                self.reply(200,{"documents":library.list()})
            else:
                self.reply(404,{"error":"Not found"})

        def do_POST(self):
            if not self.trusted(write=True):
                return
            if self.path not in ("/api/ingest","/api/reindex","/api/delete","/api/search","/api/ask","/api/agent","/api/vision","/api/speech","/api/scan-url","/api/scan-file","/api/action-plan","/api/action-propose","/api/action-execute","/api/action-cancel","/api/scan-explain"):
                return self.reply(404,{"error":"Not found"})
            if self.headers.get_content_type() != "application/json":
                return self.reply(415,{"error":"Use application/json"})
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get_all("Transfer-Encoding") or len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,9}", lengths[0]):
                self.close_connection = True
                return self.reply(400,{"error":"Invalid or ambiguous request framing"})
            try:
                length = int(lengths[0])
                if not 0 < length <= MAX_REQUEST:
                    return self.reply(413,{"error":"Request size exceeds limit"})
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValueError("Incomplete request")
                data = json.loads(raw)
                if not isinstance(data,dict):
                    raise ValueError("Expected JSON object")
            except TimeoutError:
                self.close_connection = True
                return self.reply(408,{"error":"Request body timed out"})
            except (ValueError,UnicodeError):
                return self.reply(400,{"error":"Invalid request JSON"})
            if not slots.acquire(blocking=False):
                return self.reply(429,{"error":"AI service busy; retry shortly"})
            try:
                workspace = library.bind(profiles.select(data), data.get("source"))
                if self.path == "/api/ingest":
                    if "file" in data and "text" in data:
                        raise ValueError("Choose either file or text")
                    name = data.get("name")
                    text = extract_file(name, data["file"]) if "file" in data else data.get("text")
                    result = workspace.ingest(name, text, data.get("semantic", False))
                elif self.path == "/api/reindex":
                    result = workspace.reindex(data.get("name"))
                elif self.path == "/api/delete":
                    result = workspace.delete(data.get("name"))
                elif self.path == "/api/search":
                    query = data.get("question")
                    phrase = False
                    if isinstance(query, str):
                        query = query.strip()
                        if len(query) >= 2 and query[0] == query[-1] == '"':
                            query = query[1:-1]
                            phrase = True
                    result = {"sources": workspace.search(query, data.get("semantic", False), phrase=phrase)}
                elif self.path == "/api/agent":
                    result = research(workspace,data.get("question"),data.get("semantic",False))
                elif self.path == "/api/vision":
                    result = vision(workspace.model,data.get("question"),data.get("image"))
                elif self.path == "/api/speech":
                    result = speech.transcribe(data.get("audio"))
                elif self.path == "/api/scan-url":
                    result = scan_url(data.get("url"))
                elif self.path == "/api/scan-file":
                    result = scan_file(data.get("name"),data.get("data"))
                elif self.path == "/api/scan-explain":
                    result = explain(workspace.model,data.get("report"))
                elif self.path == "/api/action-plan":
                    result = actions.plan(workspace.model,data.get("question"))
                elif self.path == "/api/action-propose":
                    result = actions.propose(data.get("action"),data.get("entity"))
                elif self.path == "/api/action-cancel":
                    result = actions.cancel(data.get("token"))
                elif self.path == "/api/action-execute":
                    result = actions.execute(data.get("token"))
                else:
                    result = workspace.ask(
                        data.get("question"), data.get("semantic", False), data.get("grounded", True),
                        history=data.get("history"), note=data.get("note"),
                        extract=data.get("extract", False), overview=data.get("overview", False))
                if workspace.retrieval_notice:
                    result["retrieval_notice"] = workspace.retrieval_notice
                self.reply(200,result)
            except ValueError as exc:
                self.reply(400,{"error":str(exc)})
            except RuntimeError as exc:
                self.reply(503,{"error":str(exc)})
            except (KeyError,TypeError):
                self.reply(503,{"error":"Invalid local service response"})
            except Exception:
                self.reply(500,{"error":"Local AI service error"})
            finally:
                slots.release()

        def log_message(self, format, *args):
            pass  # Never write document contents or questions into access logs.
    return Handler

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open", action="store_true", help="Open the desktop in the default browser")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--db", default=os.environ.get("ASTRA_DB"))
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    os.umask(0o077)
    # A systemd DynamicUser can have neither HOME nor a passwd entry.
    # Honor an explicit database without trying to resolve the fallback path.
    if not args.db:
        try:
            args.db = Path.home() / ".astraos" / "knowledge.sqlite3"
        except RuntimeError:
            parser.error("No home directory. Choose a writable database path with --db or ASTRA_DB.")
    lib = Library(args.db, Ollama())
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), handler(lib, args.port))
    except OSError as exc:
        parser.error(f"Unable to start on port {args.port} ({exc}). Try --port {args.port + 1 if args.port < 65535 else 8765}.")
    url = f"http://127.0.0.1:{args.port}"
    print(f"AstraOS AI desktop: {url}", flush=True)
    if args.open:
        import webbrowser
        # Some browser controllers block until their window is closed.
        Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
