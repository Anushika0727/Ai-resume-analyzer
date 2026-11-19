"""Upload validation: extension, emptiness, size and file signature (magic bytes)."""
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from utils.errors import ApiError

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"  # DOCX files are zip archives


def get_extension(filename: str) -> str:
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""


def validate_resume_upload(file: FileStorage | None, allowed: set[str], max_mb: int) -> tuple[str, str]:
    """Validate an uploaded resume. Returns (safe_filename, extension) or raises ApiError."""
    if file is None or not file.filename:
        raise ApiError("No resume was uploaded. Attach a PDF or DOCX file in the 'resume' field.", 400, "missing_file")

    safe_name = secure_filename(file.filename) or "resume"
    ext = get_extension(file.filename)
    if ext not in allowed:
        raise ApiError("Unsupported file type. Upload a PDF or DOCX resume.", 415, "unsupported_type")

    head = file.stream.read(8)
    file.stream.seek(0, 2)
    size = file.stream.tell()
    file.stream.seek(0)

    if size == 0:
        raise ApiError("The uploaded file is empty.", 422, "empty_file")
    if size > max_mb * 1024 * 1024:
        raise ApiError(f"The file is larger than the {max_mb} MB limit.", 413, "file_too_large")

    # The extension can be faked, so check that the content matches the claimed type.
    expected = PDF_MAGIC if ext == "pdf" else ZIP_MAGIC
    if not head.startswith(expected):
        raise ApiError(
            f"This file is not a valid {ext.upper()} document. It may be corrupted or have the wrong extension.",
            422,
            "invalid_content",
        )
    return safe_name, ext
