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

    def test_sparse_bm25_preserves_length_and_document_frequency(self):
        # Two of three passages contain motor. The mean length is two.
        scores = lexical_scores("motor motor", ["motor motor", "motor has four poles", ""])
        weight = math.log(1 + 1.5 / 2.5)
        self.assertAlmostEqual(scores[0], weight * 4.4 / 3.2)
        self.assertAlmostEqual(scores[1], weight * 2.2 / 3.1)
        self.assertEqual(scores[2], 0)
        self.assertEqual(lexical_scores("x", []), [])
        self.assertEqual(lexical_scores("?!", ["x", ""]), [0, 0])

    def test_search_is_independent_of_query_order(self):
        corpus = ["motor solar inverter", "inverter motor motor", "solar"]
        self.assertEqual(lexical_scores("motor solar inverter", corpus),
                         lexical_scores("inverter motor solar motor", corpus))

    def test_cosine_remains_bounded_at_extreme_scales(self):
        for scale in (1e-300, 1e308):
            self.assertAlmostEqual(cosine([scale, scale], [1, 1]), 1)
            self.assertAlmostEqual(cosine([scale, scale], [-scale, -scale]), -1)
            self.assertAlmostEqual(cosine([scale, scale], [scale, -scale]), 0)

    def test_zero_embeddings_do_not_replace_working_documents(self):
        self.lib.ingest("power", "previous version")
        self.model.embed.return_value = [[0, 0]]
        with self.assertRaises(RuntimeError):
            self.lib.ingest("power", "replacement", semantic=True)
        self.assertTrue(self.lib.search("previous"))
        with self.assertRaises(RuntimeError):
            validate_vectors([[True, 0]], 1)
