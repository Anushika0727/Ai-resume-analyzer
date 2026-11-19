"""Phase 2 tests: upload validation and resume text extraction.

Run from the backend folder:  python -m unittest discover -s tests -v
Tests that need PyMuPDF are skipped when it is not installed.
"""
import io
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import flask_cors  # noqa: F401
except ImportError:  # sandbox without flask-cors: CORS is not under test here
    stub = types.ModuleType("flask_cors")
    stub.CORS = lambda *a, **k: None
    sys.modules["flask_cors"] = stub

try:
    import fitz  # noqa: F401
    HAVE_FITZ = True
except ImportError:
    HAVE_FITZ = False

import docx
from app import create_app

RESUME_TEXT = "Jane Doe. Software engineer with experience in Python, React and SQL. Built REST APIs with Flask."


def make_docx(paragraphs=(RESUME_TEXT,), table_cells=None) -> bytes:
    d = docx.Document()
    for p in paragraphs:
        d.add_paragraph(p)
    if table_cells:
        t = d.add_table(rows=1, cols=len(table_cells))
        for i, c in enumerate(table_cells):
            t.rows[0].cells[i].text = c
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_pdf(text: str | None) -> bytes:
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    if text:
        y = 800
        for line in text.split(". "):
            c.drawString(72, y, line)
            y -= 20
    c.showPage()
    c.save()
    return buf.getvalue()


class Phase2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "UPLOAD_DIR": Path(self.tmp.name), "MAX_UPLOAD_MB": 1})
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def upload(self, name, data):
        return self.client.post(
            "/api/upload-resume", data={"resume": (io.BytesIO(data), name)}, content_type="multipart/form-data"
        )

    def assertNoTempFiles(self):
        self.assertEqual(list(Path(self.tmp.name).iterdir()), [], "temporary upload was not cleaned up")

    # ---- general
    def test_health(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["success"])

    def test_unknown_route_returns_json_404(self):
        r = self.client.get("/api/nope")
        self.assertEqual(r.status_code, 404)
        self.assertFalse(r.get_json()["success"])

    # ---- validation
    def test_missing_file(self):
        r = self.client.post("/api/upload-resume", data={}, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["code"], "missing_file")

    def test_invalid_format_txt(self):
        r = self.upload("resume.txt", b"plain text resume")
        self.assertEqual(r.status_code, 415)
        self.assertEqual(r.get_json()["code"], "unsupported_type")

    def test_empty_file(self):
        r = self.upload("resume.pdf", b"")
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.get_json()["code"], "empty_file")

    def test_extension_spoofing_rejected(self):
        r = self.upload("resume.pdf", b"This is not really a PDF at all")
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.get_json()["code"], "invalid_content")

    def test_too_large(self):
        r = self.upload("resume.pdf", b"%PDF-1.4" + b"0" * (1024 * 1024 + 10))
        self.assertEqual(r.status_code, 413)
        self.assertEqual(r.get_json()["code"], "file_too_large")

    def test_path_traversal_filename_is_sanitized(self):
        r = self.upload("../../evil.docx", make_docx())
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("/", r.get_json()["filename"])
        self.assertNoTempFiles()

    # ---- DOCX (real python-docx)
    def test_docx_extraction(self):
        r = self.upload("resume.docx", make_docx())
        body = r.get_json()
        self.assertEqual(r.status_code, 200, body)
        self.assertIn("Python", body["text"])
        self.assertEqual(body["file_type"], "docx")
        self.assertGreater(body["word_count"], 5)
        self.assertNoTempFiles()

    def test_docx_table_text_is_extracted(self):
        data = make_docx(paragraphs=["Jane Doe, engineer with several years of experience building web applications."],
                         table_cells=["Skills", "Docker, Kubernetes, AWS"])
        body = self.upload("resume.docx", data).get_json()
        self.assertIn("Kubernetes", body["text"])

    def test_corrupted_docx(self):
        r = self.upload("resume.docx", b"PK\x03\x04" + b"garbage" * 50)
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.get_json()["code"], "corrupted_docx")
        self.assertNoTempFiles()

    def test_empty_docx(self):
        r = self.upload("resume.docx", make_docx(paragraphs=("",)))
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.get_json()["code"], "no_text")

    # ---- PDF with real PyMuPDF
    @unittest.skipUnless(HAVE_FITZ, "PyMuPDF not installed")
    def test_pdf_extraction_real(self):
        r = self.upload("resume.pdf", make_pdf(RESUME_TEXT))
        body = r.get_json()
        self.assertEqual(r.status_code, 200, body)
        self.assertIn("Python", body["text"])
        self.assertEqual(body["pages"], 1)
        self.assertNoTempFiles()

    @unittest.skipUnless(HAVE_FITZ, "PyMuPDF not installed")
    def test_scanned_pdf_real(self):
        r = self.upload("scan.pdf", make_pdf(None))  # a page with no text layer
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.get_json()["code"], "no_text")
        self.assertIn("OCR", r.get_json()["error"])

    @unittest.skipUnless(HAVE_FITZ, "PyMuPDF not installed")
    def test_corrupted_pdf_real(self):
        r = self.upload("bad.pdf", b"%PDF-1.4\nthis is garbage that is not a pdf structure" * 5)
        self.assertEqual(r.status_code, 422)
        self.assertNoTempFiles()


@unittest.skipIf(HAVE_FITZ, "real PyMuPDF available; stand-in tests not needed")
class PdfControlFlowWithStandIn(unittest.TestCase):
    """Without PyMuPDF installed, check only OUR branching logic using a fake `fitz`.
    These do not prove PyMuPDF extracts real PDFs correctly."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "UPLOAD_DIR": Path(self.tmp.name)})
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def run_with(self, doc_factory):
        fake = types.ModuleType("fitz")
        fake.open = doc_factory
        with mock.patch.dict(sys.modules, {"fitz": fake}):
            return self.client.post(
                "/api/upload-resume",
                data={"resume": (io.BytesIO(b"%PDF-1.4 fake"), "r.pdf")},
                content_type="multipart/form-data",
            )

    class Doc:
        def __init__(self, text, needs_pass=False, pages=1):
            self.text, self.needs_pass, self.page_count = text, needs_pass, pages

        def __enter__(self): return self
        def __exit__(self, *a): return False
        def __iter__(self):
            return iter([types.SimpleNamespace(get_text=lambda _m: self.text)] * self.page_count)

    def test_text_pdf(self):
        r = self.run_with(lambda p: self.Doc(RESUME_TEXT))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["pages"], 1)

    def test_scanned_pdf_message(self):
        r = self.run_with(lambda p: self.Doc(""))
        self.assertEqual(r.status_code, 422)
        self.assertIn("OCR", r.get_json()["error"])

    def test_encrypted_pdf(self):
        r = self.run_with(lambda p: self.Doc("x", needs_pass=True))
        self.assertEqual(r.get_json()["code"], "encrypted_pdf")

    def test_open_failure_is_reported_as_corrupted(self):
        def boom(p): raise RuntimeError("cannot open")
        r = self.run_with(boom)
        self.assertEqual(r.get_json()["code"], "corrupted_pdf")


if __name__ == "__main__":
    unittest.main()
