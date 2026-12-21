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

    def test_partial_coverage_keeps_keyword_matches_and_reports_scope(self):
        self.model.embed.return_value = [[1, 0]]
        self.lib.ingest("solar", "panels", semantic=True)
        self.lib.ingest("backup", "reserve battery")
        hits = self.lib.search("battery", semantic=True)
        self.assertEqual({s["name"] for s in hits}, {"solar", "backup"})
        self.assertIn("1 of 2", self.lib.retrieval_notice)
        scoped = self.lib.bind(self.model, "solar")
        self.assertEqual(scoped.search("generation", True)[0]["name"], "solar")
        self.assertIsNone(scoped.retrieval_notice)

    def test_incompatible_or_disabled_vectors_never_leave_sqlite(self):
        self.lib.ingest("solar", "panels")
        # Invalid UTF-8 would make SQLite raise if this column were fetched.
        with self.lib.connect() as db:
            db.execute("UPDATE chunks SET vector=CAST(x'FF' AS TEXT), embedding_model='other'")
        for semantic in [True, False]:
            self.assertEqual(self.lib.search("panels", semantic)[0]["name"], "solar")
        self.model.embed.assert_not_called()

    def test_delayed_import_cannot_resurrect_a_deleted_file(self):
        self.lib.ingest("draft", "old")
        def delete_during_inference(batch):
            self.lib.delete("draft")
            return [[1]]
        self.model.embed.side_effect = delete_during_inference
        with self.assertRaisesRegex(ValueError, "changed during import"):
            self.lib.ingest("draft", "stale", True)
        self.assertEqual(self.lib.list(), [])

    def test_slow_first_import_must_not_overwrite_a_faster_import(self):
        def save_during_inference(batch):
            self.lib.ingest("draft", "newer")
            return [[1]]
        self.model.embed.side_effect = save_during_inference
        with self.assertRaisesRegex(ValueError, "changed during import"):
            self.lib.ingest("draft", "stale", True)
        self.assertEqual(self.lib.search("newer")[0]["text"], "newer")
        self.assertFalse(self.lib.search("stale"))

    def test_literal_search_respects_punctuation_spacing_and_scope(self):
        self.lib.ingest("manual", "C++  motor\ndriver")
        self.lib.ingest("other", "motor C++ driver")
        hits = self.lib.search("c++ motor driver", semantic=True, phrase=True)
        self.assertEqual([r["name"] for r in hits], ["manual"])
        self.assertFalse(self.lib.bind(self.model, "other").search("c++ motor", phrase=True))
        self.assertFalse(self.lib.search("C# motor", phrase=True))
        self.model.embed.assert_not_called()
