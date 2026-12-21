"""Offline search behavior and index integrity."""
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from engine import Library, cosine, lexical_scores, validate_vectors, words


class SearchTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.model = Mock(embedding_id="local", model="writer")
        self.lib = Library(Path(directory.name) / "db", self.model)

    def test_devanagari_vowel_signs_distinguish_terms(self):
        self.lib.ingest("notes", "दिन में ऊर्जा उत्पादन")
        self.assertEqual(words("ऊर्जा, दिन"), ["ऊर्जा", "दिन"])
        self.assertEqual(self.lib.search("दीन"), [])
        self.assertIn("दिन", self.lib.search("दिन")[0]["text"])

    def test_compatible_forms_match_without_changing_evidence(self):
        text = "Café ＡＢＣ３ solar_kw"
        self.lib.ingest("reading", text)
        for term in ("cafe\u0301", "abc3", "SOLAR_KW"):
            self.assertEqual(self.lib.search(term)[0]["text"], text)
