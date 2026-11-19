"""Resume text extraction for PDF (PyMuPDF) and DOCX (python-docx) files."""
import uuid
from dataclasses import dataclass
from pathlib import Path

from werkzeug.datastructures import FileStorage

from utils.errors import ApiError
from utils.validation import validate_resume_upload


@dataclass
class ParsedResume:
    filename: str
    file_type: str
    text: str
    pages: int | None  # None for DOCX, which has no fixed page count

    @property
    def word_count(self) -> int:
        return len(self.text.split())


def _extract_pdf(path: Path) -> tuple[str, int]:
    import fitz  # PyMuPDF

    try:
        doc = fitz.open(path)
    except Exception as exc:
        raise ApiError("This PDF could not be opened. It may be corrupted.", 422, "corrupted_pdf") from exc

    with doc:
        if doc.needs_pass:
            raise ApiError("This PDF is password protected. Remove the password and upload it again.", 422, "encrypted_pdf")
        if doc.page_count == 0:
            raise ApiError("This PDF has no pages.", 422, "empty_pdf")
        try:
            parts = [page.get_text("text") for page in doc]
        except Exception as exc:
            raise ApiError("Text could not be read from this PDF. It may be corrupted.", 422, "corrupted_pdf") from exc
        return "\n".join(parts), doc.page_count


def _extract_docx(path: Path) -> tuple[str, None]:
    import docx
    from docx.opc.exceptions import PackageNotFoundError

    try:
        document = docx.Document(str(path))
    except (PackageNotFoundError, KeyError, ValueError) as exc:
        raise ApiError("This DOCX could not be opened. It may be corrupted.", 422, "corrupted_docx") from exc
    except Exception as exc:  # e.g. zipfile.BadZipFile
        raise ApiError("This DOCX could not be opened. It may be corrupted.", 422, "corrupted_docx") from exc

    lines = [p.text for p in document.paragraphs]
    # Resumes often put skills in tables, which document.paragraphs does not include.
    for table in document.tables:
        for row in table.rows:
            seen = set()
            for cell in row.cells:
                if id(cell._tc) not in seen:  # merged cells repeat; skip duplicates
                    seen.add(id(cell._tc))
                    lines.append(cell.text)
    return "\n".join(lines), None


def parse_resume(file: FileStorage, upload_dir: Path, allowed: set[str], max_mb: int, min_chars: int) -> ParsedResume:
    """Validate, save to a temporary file, extract text, and always delete the temp file."""
    safe_name, ext = validate_resume_upload(file, allowed, max_mb)

    upload_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = upload_dir / f"{uuid.uuid4().hex}.{ext}"  # never trust the client's filename on disk
    try:
        file.save(tmp_path)
        text, pages = _extract_pdf(tmp_path) if ext == "pdf" else _extract_docx(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    text = text.replace("\x00", "").strip()
    if len(text) < min_chars:
        if ext == "pdf":
            raise ApiError(
                "No readable text was found. This PDF looks like a scanned image, and OCR is not supported yet. "
                "Export your resume as a text-based PDF or upload a DOCX instead.",
                422,
                "no_text",
            )
        raise ApiError("No readable text was found in this document.", 422, "no_text")

    return ParsedResume(filename=safe_name, file_type=ext, text=text, pages=pages)
