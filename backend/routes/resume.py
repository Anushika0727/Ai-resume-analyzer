from flask import Blueprint, current_app, jsonify, request

from services.resume_parser import parse_resume

bp = Blueprint("resume", __name__)


@bp.post("/api/upload-resume")
def upload_resume():
    """Validate a resume and return its extracted text."""
    cfg = current_app.config
    parsed = parse_resume(
        request.files.get("resume"),
        cfg["UPLOAD_DIR"],
        cfg["ALLOWED_EXTENSIONS"],
        cfg["MAX_UPLOAD_MB"],
        cfg["MIN_RESUME_CHARS"],
    )
    return jsonify(
        {
            "success": True,
            "filename": parsed.filename,
            "file_type": parsed.file_type,
            "pages": parsed.pages,
            "word_count": parsed.word_count,
            "text": parsed.text,
        }
    )
