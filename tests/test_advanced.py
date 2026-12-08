import base64
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ai"))
from actions import Actions, Home
from agents import research
from engine import Library
from media import decode_blob, vision
from security import scan_url, scan_file

class Fake:
    model="test"
    embedding_model="embed"
    def __init__(self):
        self.calls=[]
    def chat(self,messages):
        self.calls.append(messages)
        return ['["photovoltaic panels", "solar energy"]','Solar energy [S1].','Solar energy [S1] [S99].'][len(self.calls)-1]
    def request(self,path,payload):
        self.payload=payload
        return {"message":{"content":"image answer"}}

class FakeHome:
    def __init__(self): self.calls=[]
    def choices(self): return ["light.office"]
    def light(self,entity,action):
        self.calls.append((entity,action));return {"entity":entity,"requested":action}

class AdvancedTests(unittest.TestCase):
    def test_agent_research(self):
        with tempfile.TemporaryDirectory() as d:
            model=Fake()
            library=Library(Path(d)/"db.sqlite",model)
            library.ingest("solar","Photovoltaic panels produce electricity from solar energy.")
            result=research(library,"solar")
            self.assertEqual(result["trace"],["Planner","Retriever","Writer","Reviewer"])
            self.assertIn("[unverified citation]",result["answer"])
            self.assertEqual(len(model.calls),3)
            self.assertEqual(result["sources"][0]["name"],"solar")

    def test_optional_agent_failures_keep_evidence_and_mark_unreviewed(self):
        with tempfile.TemporaryDirectory() as d:
            model=Fake()
            library=Library(Path(d)/"db.sqlite",model)
            library.ingest("solar","Solar inverters convert DC to AC.")
            replies=iter([RuntimeError("planner unavailable"),"Draft [S1] [S99]",RuntimeError("reviewer unavailable")])
            def chat(messages):
                result=next(replies)
                if isinstance(result,Exception):
                    raise result
                return result
            model.chat=chat
            result=research(library,"solar")
            self.assertIn("Planner fallback",result["trace"])
            self.assertIn("Reviewer unavailable",result["trace"])
            self.assertIn("unreviewed",result["notice"])
            self.assertIn("[unverified citation]",result["answer"])
            self.assertEqual(result["sources"][0]["name"],"solar")

    def test_equivalent_agent_queries_are_not_repeated(self):
        with tempfile.TemporaryDirectory() as d:
            model=Fake()
            library=Library(Path(d)/"db.sqlite",model)
            library.ingest("solar","Solar inverters convert DC.")
            replies=iter(['[" SOLAR  inverter ", "battery"]',"Draft [S1]","Reviewed [S1]"])
            model.chat=lambda _:next(replies)
            with patch.object(library,"search",wraps=library.search) as search:
                result=research(library,"solar inverter")
            self.assertEqual([c.args[0] for c in search.call_args_list],["solar inverter","battery"])
            self.assertIn("[S1]",result["answer"])

    def test_empty_writer_cannot_be_presented_as_answer(self):
        with tempfile.TemporaryDirectory() as d:
            model=Fake()
            library=Library(Path(d)/"db.sqlite",model)
            library.ingest("solar","Solar energy")
            replies=iter(["[]"," "])
            model.chat=lambda _:next(replies)
            with self.assertRaisesRegex(RuntimeError,"Invalid agent response"):
                research(library,"solar")

    def test_confirmation_single_use_and_expiration(self):
        home=FakeHome();now=[1]
        actions=Actions(home,clock=lambda:now[0])
        p=actions.propose("on","light.office")
        self.assertEqual(home.calls,[])
        actions.execute(p["token"])
        self.assertEqual(home.calls,[("light.office","on")])
        with self.assertRaises(ValueError): actions.execute(p["token"])
        p=actions.propose("off","light.office");now[0]=62
        with self.assertRaises(ValueError): actions.execute(p["token"])

    def test_cancel_revokes_confirmation_and_releases_capacity(self):
        home=FakeHome()
        actions=Actions(home)
        for _ in range(40):
            token=actions.propose("on","light.office")["token"]
            self.assertTrue(actions.cancel(token)["cancelled"])
            self.assertFalse(actions.cancel(token)["cancelled"])
            with self.assertRaises(ValueError):
                actions.execute(token)
        self.assertEqual(home.calls,[])

    def test_invalid_action_types(self):
        actions=Actions(FakeHome())
        for action,entity in [([],None),({},None),("on",[]),(None,None)]:
            with self.assertRaises(ValueError):
                actions.propose(action,entity)

    def test_action_allowlist(self):
        actions=Actions(FakeHome())
        for action,entity in [("shell",None),("on","switch.heater"),("off","light.unlisted"),("system_info","light.office")]:
            with self.assertRaises(ValueError): actions.propose(action,entity)
        result=actions.execute(actions.propose("system_info")["token"])
        self.assertIn("architecture",result)

    def test_home_rejects_public_endpoint(self):
        with patch.dict(os.environ,{"ASTRA_HA_URL":"https://8.8.8.8","ASTRA_HA_TOKEN":"fake"},clear=True):
            with self.assertRaises(ValueError): Home()

    def test_security(self):
        result=scan_url("http://user@127.0.0.1/login")
        self.assertGreaterEqual(len(result["flags"]),3)
        with self.assertRaises(ValueError): scan_url("file:///etc/passwd")
        r=scan_file("report.pdf.exe",base64.b64encode(b"MZtest").decode())
        self.assertIn("Deceptive double extension",r["flags"])
        self.assertEqual(len(r["sha256"]),64)
        self.assertIn("not antivirus",r["notice"])

    def test_security_misleading_names_and_urls(self):
        for url in (r"https://example.test\@other.test/", "https://example.test:0/", "https://example.test/\u200b"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                scan_url(url)
        for name in ("report.pdf.exe. ", "report.pdf\uff0eexe", "script.js"):
            with self.subTest(name=name):
                self.assertIn("Executable or script extension",scan_file(name,base64.b64encode(b"test").decode())["flags"])
        result=scan_file("report\u202e.txt",base64.b64encode(b"MZtest").decode())
        self.assertIn("Filename contains hidden formatting or control characters",result["flags"])
        self.assertIn("Executable content with an unexpected filename extension",result["flags"])

    def test_media(self):
        with self.assertRaises(ValueError): decode_blob("%%%!",100)
        with self.assertRaises(ValueError): decode_blob("YWFh",2)
        model=Fake()
        image=base64.b64encode(b"\x89PNG\r\n\x1a\n"+"test".encode()).decode()
        r=vision(model,"what is this?",image)
        self.assertEqual(r["answer"],"image answer")
        self.assertEqual(model.payload["messages"][1]["images"],[image])
        with self.assertRaises(ValueError): vision(model,"what is this?","YQ==")

if __name__=="__main__": unittest.main()
