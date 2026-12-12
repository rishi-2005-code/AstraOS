import base64
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ai"))
from documents import extract_file
from engine import Library


def encode(raw):
    return base64.b64encode(raw).decode()


def word(xml):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", xml)
        archive.writestr("other/file", "ignore this attachment")
    return encode(buf.getvalue())


class DocumentTests(unittest.TestCase):
    def test_docx_text_runs_and_paragraphs(self):
        xml = """<w:document xmlns:w="word"><w:body>
          <w:p><w:r><w:t>Ast</w:t></w:r><w:r><w:t>ra</w:t></w:r></w:p>
          <w:p><w:r><w:t>Second</w:t><w:tab/><w:t>line</w:t></w:r></w:p>
        </w:body></w:document>"""
        self.assertEqual(extract_file("paper.DOCX", word(xml)), "Astra\nSecond line")

    def test_malformed_empty_or_too_large(self):
        for name, value in [("test.docx", word(b"<!DOCTYPE x><x/>")), ("test.docx", encode(b"x")),
                            ("test.md", "%%"), ("scan.pdf", encode(b"txt")), ("note.exe", encode(b"x")),
                            ("note.md", encode(b" ")), ("code.py", encode(b"0"*120001))]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                extract_file(name, value)

    def test_pdf_page_labels_and_missing_converter(self):
        data = encode(b"%PDF-fixture")
        with patch("documents.shutil.which", return_value=None), self.assertRaises(RuntimeError):
            extract_file("file.pdf", data)
        def convert(cmd, **kw):
            self.assertEqual(kw["input"], b"%PDF-fixture")
            self.assertGreater(kw["timeout"], 0)
            Path(cmd[-1]).write_text("First\fSecond\f")
        with patch("documents.shutil.which", return_value="/fake"), patch("documents.subprocess.run", convert):
            self.assertEqual(extract_file("file.pdf", data), "Page 1\nFirst\n\nPage 2\nSecond")

    def test_reindex_after_model_change_and_concurrent_replacement(self):
        with tempfile.TemporaryDirectory() as d:
            model = Mock(embedding_id="new")
            model.embed.return_value = [[1, 0]]
            lib = Library(Path(d)/"db", model)
            lib.ingest("doc", "first")
            self.assertEqual(lib.reindex("doc")["chunks"], 1)
            self.assertEqual(lib.list()[0]["embedded"], 1)
            def replacing(batch):
                lib.ingest("doc", "second")
                return [[1, 0]]
            model.embed.side_effect = replacing
            with self.assertRaisesRegex(ValueError, "changed"):
                lib.reindex("doc")
            self.assertEqual(lib.list()[0]["embedded"], 0)
            self.assertEqual(lib.search("second")[0]["text"], "second")
