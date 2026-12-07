import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ai"))
from engine import Ollama

class ModelResponseTests(unittest.TestCase):
    def test_status_invalid_shapes(self):
        model=Ollama()
        for response in (None, [], {}, {"models":None}):
            with patch.object(model,"request",return_value=response):
                self.assertFalse(model.status()["online"])
        with patch.object(model,"request",return_value={"models":[None,{},{"name":"demo"}]}):
            self.assertEqual(model.status()["models"],["demo"])
    def test_embedding_validation(self):
        model=Ollama()
        for response in ({},[],{"embeddings":[[1],[1,2]]},{"embeddings":[[True],[1]]},{"embeddings":[[float("nan")],[1]]}):
            with patch.object(model,"request",return_value=response):
                with self.assertRaises(RuntimeError):
                    model.embed(["a","b"])
        with patch.object(model,"request",return_value={"embeddings":[[1,2],[3,4]]}):
            self.assertEqual(model.embed(["a","b"]),[[1,2],[3,4]])
    def test_chat_validation(self):
        model=Ollama()
        for response in ([],{},{"message":{"content":123}},{"message":{"content":" "}}):
            with patch.object(model,"request",return_value=response):
                with self.assertRaises(RuntimeError):
                    model.chat([])
        with patch.object(model,"request",return_value={"message":{"content":"answer"}}):
            self.assertEqual(model.chat([]),"answer")
