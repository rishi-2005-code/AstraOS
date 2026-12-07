import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ai"))
from server import handler
from engine import Library

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        lib=Library(Path(self.tmp.name)/"test.sqlite",object())
        self.server=ThreadingHTTPServer(("127.0.0.1",0),None)
        self.port=self.server.server_port
        with patch.dict("os.environ",{"ASTRA_HA_URL":"","ASTRA_HA_TOKEN":"","ASTRA_HA_LIGHTS":""}):
            self.server.RequestHandlerClass=handler(lib,self.port)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join,2) # shutdown runs before join
        self.addCleanup(self.server.shutdown)
    def send(self, headers, body=b"{}"):
        conn=http.client.HTTPConnection("127.0.0.1",self.port,timeout=3)
        try:
            conn.putrequest("POST","/api/search")
            conn.putheader("Origin",f"http://127.0.0.1:{self.port}")
            conn.putheader("Content-Type","application/json")
            for name,value in headers:
                conn.putheader(name,value)
            conn.endheaders(body)
            res=conn.getresponse()
            return res.status,json.loads(res.read())
        finally:
            conn.close()
    def test_ambiguous_framing(self):
        for headers in [[],[("Content-Length","2"),("Content-Length","2")],
                        [("Content-Length","2"),("Transfer-Encoding","chunked")],
                        [("Content-Length","+2")]]:
            with self.subTest(headers=headers):
                status,body=self.send(headers)
                self.assertEqual(status,400)
                self.assertIn("framing",body["error"])
    def test_normal_json(self):
        body=b'{"question":"hello"}'
        self.assertEqual(self.send([("Content-Length",str(len(body)))],body),(200,{"sources":[]}))
