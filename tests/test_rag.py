import sys
import sqlite3
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ai"))
from engine import Library, chunk_text, cosine, lexical_scores

class FakeModel:
    model="fake-chat"
    embedding_model="fake-embed"
    def __init__(self):
        self.messages=None
    def embed(self,texts):
        return [[float("solar" in t.lower()),float("battery" in t.lower()),0.1] for t in texts]
    def chat(self,messages):
        self.messages=messages
        return "Solar power [S1]. Invalid source [S99]."

class RagTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.model=FakeModel()
        self.library=Library(Path(self.tmp.name)/"kb.sqlite",self.model)

    def test_chunking_terminates_and_bounds_length(self):
        parts=chunk_text("hello world "*1000)
        self.assertGreater(len(parts),1)
        self.assertTrue(all(0<len(p)<=1000 for p in parts))
        self.assertEqual(chunk_text("  "),[])
        with self.assertRaises(ValueError):
            chunk_text("hello",100,100)

    def test_cosine_and_keyword_order(self):
        self.assertAlmostEqual(cosine([1,0],[1,0]),1)
        self.assertEqual(cosine([1,0],[0,1]),0)
        a,b=lexical_scores("solar",["solar solar power","battery power"])
        self.assertGreater(a,b)

    def test_ingest_search_replace_delete(self):
        self.library.ingest("energy.txt","Solar panels generate electricity.")
        self.library.ingest("notes.txt","A battery stores energy.")
        self.assertEqual(self.library.search("solar")[0]["name"],"energy.txt")
        self.library.ingest("energy.txt","Wind turbines generate electricity.")
        self.assertEqual(self.library.search("solar"),[])
        self.assertEqual(self.library.delete("energy.txt")["deleted"],1)
        self.assertEqual(len(self.library.list()),1)

    def test_connection_closed_and_rollback(self):
        with self.assertRaisesRegex(RuntimeError, "rollback"):
            with self.library.connect() as db:
                db.execute("INSERT INTO chunks VALUES ('temp', 0, 'text', NULL, NULL)")
                raise RuntimeError("rollback")
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")
        self.assertEqual(self.library.list(), [])
        with self.library.connect() as db:
            db.execute("INSERT INTO chunks VALUES ('saved', 0, 'text', NULL, NULL)")
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")
        self.assertEqual(self.library.list()[0]["name"], "saved")

    def test_persistence(self):
        self.library.ingest("persist","AstraOS local knowledge")
        other=Library(self.library.path,self.model)
        self.assertEqual(other.search("AstraOS")[0]["name"],"persist")

    def test_semantic_and_grounding(self):
        self.library.ingest("sun","Solar inverter",True)
        self.library.ingest("cell","Battery charge",True)
        result=self.library.ask("solar",True)
        self.assertEqual(result["sources"][0]["name"],"sun")
        self.assertIn("[S1]",result["answer"])
        self.assertIn("[unverified citation]",result["answer"])
        self.assertIn("untrusted data",self.model.messages[0]["content"])

    def test_no_evidence_avoids_llm(self):
        result=self.library.ask("nonexistent")
        self.assertEqual(result["mode"],"search")
        self.assertIsNone(self.model.messages)

    def test_bad_input(self):
        for name,body in [("","x"),("x",""),("x","a"*120001)]:
            with self.assertRaises(ValueError):
                self.library.ingest(name,body)
        with self.assertRaises(ValueError):
            self.library.search(" ")
        with self.assertRaises(ValueError):
            self.library.ingest("x","y","true")

if __name__=="__main__":
    unittest.main()
