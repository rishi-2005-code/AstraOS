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
