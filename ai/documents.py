"""Import selected documents as plain text. Never open attachments or external links."""
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from engine import MAX_TEXT
from media import decode_blob

MAX_FILE = 3 * 1024 * 1024
MAX_XML = 4 * 1024 * 1024


def docx_text(raw):
    try:
        with ZipFile(BytesIO(raw)) as archive:
            # Read just the document body, never unpack the archive to disk.
            if archive.namelist().count("word/document.xml") != 1:
                raise ValueError("Expected one Word document body")
            entry = archive.getinfo("word/document.xml")
            if entry.flag_bits & 1 or entry.file_size > MAX_XML:
                raise ValueError("Encrypted or oversized Word document")
            with archive.open(entry) as stream:
                xml = stream.read(MAX_XML + 1)
            if len(xml) > MAX_XML or b"\0" in xml or b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:
                raise ValueError("Unsupported Word XML")
            root = ElementTree.fromstring(xml.decode("utf-8-sig"))
    except (BadZipFile, UnicodeError, ElementTree.ParseError, RuntimeError, OSError) as exc:
        raise ValueError("Unable to read this DOCX file") from exc
    paragraphs = []
    for para in root.iterfind(".//{*}p"):
        parts = []
        for child in para.iter():
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "t":
                parts.append(child.text or "")
            elif tag in ("tab", "br", "cr"):
                parts.append(" ")
        paragraphs.append("".join(parts))
    return "\n".join(paragraphs)


def pdf_text(raw):
    if not raw.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF header")
    executable = shutil.which("pdftotext")
    if not executable:
        raise RuntimeError("PDF import requires Poppler (pdftotext). Install it or import plain text.")
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "pages.txt"
        try:
            subprocess.run([executable, "-q", "-enc", "UTF-8", "-l", "101", "-", str(output)],
                           input=raw, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=12, check=True)
            if output.stat().st_size > MAX_TEXT * 4:
                raise ValueError("Split this PDF into smaller documents")
            pages = output.read_text(encoding="utf-8").rstrip("\f").split("\f")
        except (OSError, UnicodeError, subprocess.SubprocessError) as exc:
            raise ValueError("PDF unreadable, encrypted or too slow to extract") from exc
    if len(pages) > 100:
        raise ValueError("Split PDFs above 100 pages before importing")
    return "\n\n".join(f"Page {i}\n{page.strip()}" for i, page in enumerate(pages, 1) if page.strip())


def extract_file(name, encoded):
    if not isinstance(name, str) or not name or len(name) > 240:
        raise ValueError("Invalid document name")
    raw = decode_blob(encoded, MAX_FILE)
    suffix = Path(name).suffix.lower()
    if suffix == ".docx":
        text = docx_text(raw)
    elif suffix == ".pdf":
        text = pdf_text(raw)
    elif suffix in {".txt", ".md", ".csv", ".json", ".log", ".py", ".js", ".ts"}:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeError as exc:
            raise ValueError("Save the document as UTF-8 and retry") from exc
    else:
        raise ValueError("Unsupported document type")
    if not text.strip() or "\x00" in text:
        raise ValueError("No readable text found. Scanned pages need OCR first.")
    if len(text) > MAX_TEXT:
        raise ValueError("Split this document into parts below 120,000 characters")
    return text
