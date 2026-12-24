"""Check the public offline citation exercise against real local storage."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai"))
from engine import Library


class OfflineCitations(unittest.TestCase):
    def test_evidence_lifecycle(self):
        fixture = ROOT / "docs/fixtures/citation-source-alpha.txt"
        text = fixture.read_text(encoding="utf-8").strip()
        model = Mock()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "index.db"
            library = Library(path, model)
            library.ingest(fixture.name, text)
            self.assertEqual(len(text.split("\n\n")), 2)
            for term, sentence in zip(("juniper-alpha-42", "cedar-beta-07"), text.split("\n\n")):
                result = library.ask(term, extract=True)
                self.assertIn(term, sentence)
                self.assertEqual(result["answer"], f"• {sentence} [S1]")
                self.assertEqual(result["sources"][0]["name"], fixture.name)
            self.assertEqual(library.search("willow-gamma-99"), [])

            library.ingest(fixture.name, "Replacement orchid.")
            reopened = Library(path, model)
            self.assertEqual(reopened.search("Juniper"), [])
            self.assertEqual(reopened.search("orchid")[0]["text"], "Replacement orchid.")
            reopened.delete(fixture.name)
            self.assertEqual(Library(path, model).search("orchid"), [])
        model.chat.assert_not_called()
        model.embed.assert_not_called()
