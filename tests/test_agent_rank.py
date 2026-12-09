import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ai"))
from agents import research

class Library:
    class Model:
        model="test"
        def __init__(self): self.replies=iter(["[]","Draft [S1]","Reviewed [S1]"])
        def chat(self,_): return next(self.replies)
    def __init__(self): self.model=self.Model()
    def search(self,*args,**kwargs):
        a={"name":"a","chunk":0,"text":"first"}
        b={"name":"b","chunk":0,"text":"second"}
        return [a,b,b,b]

class RankTests(unittest.TestCase):
    def test_duplicate_chunks_cannot_inflate_rank(self):
        result=research(Library(),"question")
        self.assertEqual([s["name"] for s in result["sources"]],["a","b"])
        self.assertEqual(result["sources"][1]["score"],round(1/62,5))
