"""Keep the displayed excerpt specific to the question."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from context import excerpts


class ExcerptBoundaries(unittest.TestCase):
    def extract(self, query, body):
        return excerpts(query, [{"text": body, "id": "S3"}])

    def test_no_whitespace_between_sentences(self):
        for query, body, expected in [
            ("ऊर्जा", "कल बारिश थी।ऊर्जा बढ़ी।मौसम साफ था।", "ऊर्जा बढ़ी।"),
            ("東京", "大阪。東京！？札幌。", "東京！？"),
            ("power", "Power is 3.14 W. Other facts.", "Power is 3.14 W."),
        ]:
            with self.subTest(query=query):
                self.assertEqual(self.extract(query, body), f"• {expected} [S3]")

    def test_tail_match_stays_visible_with_original_spelling_and_source_id(self):
        body = "reading " * 92 + "ＣＡＦÉ target " + "more " * 80
        result = self.extract("café", body)
        self.assertIn("ＣＡＦÉ target", result)
        self.assertTrue(result.startswith("• …"))
        self.assertTrue(result.endswith("… [S3]"))
        self.assertIn(result[3:-6], body)

    def test_initial_match_and_summary_keep_the_opening(self):
        body = "first " + "middle " * 120
        for query in ("first", "summarise"):
            self.assertEqual(self.extract(query, body), "• " + body[:500] + "… [S3]")
