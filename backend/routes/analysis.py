"""Analysis and report routes."""
from flask import Blueprint, Response, current_app, jsonify, request

from services.nlp_engine import analyze_resume_and_job
from services.pdf_generator import generate_pdf_report
from services.resume_parser import parse_resume
from utils.errors import ApiError

bp = Blueprint("analysis", __name__)


@bp.post("/api/analyze")
def analyze():
    """Analyze a resume against a job description.
    
    Accepts multipart/form-data with:
      - resume: file (PDF/DOCX)
      - job_title: str
      - company: str (optional)
      - job_description: str
    OR application/json with:
      - resume_text: str
      - resume_filename: str (optional)
      - job_title: str
      - company: str (optional)
      - job_description: str
    """
    cfg = current_app.config
    db = cfg["DB"]

    job_title = ""
    company = ""
    job_description = ""
    resume_text = ""
    resume_filename = "resume"

    if request.is_json:
        data = request.get_json() or {}
        job_title = str(data.get("job_title", "")).strip()
        company = str(data.get("company", "")).strip()
        job_description = str(data.get("job_description", "")).strip()
        resume_text = str(data.get("resume_text", "")).strip()
        resume_filename = str(data.get("resume_filename", "resume.txt")).strip()
    else:
        job_title = request.form.get("job_title", "").strip()
        company = request.form.get("company", "").strip()
        job_description = request.form.get("job_description", "").strip()

        file = request.files.get("resume")
        if not file:
            raise ApiError("Please upload a resume file (PDF or DOCX).", 400, "missing_resume")

        parsed = parse_resume(
            file,
            cfg["UPLOAD_DIR"],
            cfg["ALLOWED_EXTENSIONS"],
            cfg["MAX_UPLOAD_MB"],
            cfg["MIN_RESUME_CHARS"],
        )
        resume_text = parsed.text
        resume_filename = parsed.filename

    if not job_title:
        raise ApiError("Job title is required.", 400, "missing_job_title")

    if not job_description or len(job_description) < 30:
        raise ApiError(
            "Please provide a complete job description (at least 30 characters).",
            400,
            "job_description_too_short",
        )

    if not resume_text or len(resume_text) < cfg["MIN_RESUME_CHARS"]:
        raise ApiError(
            f"Resume text must contain at least {cfg['MIN_RESUME_CHARS']} characters of readable text.",
            400,
            "resume_too_short",
        )

    # Execute ML / NLP analysis
    result = analyze_resume_and_job(
        resume_text=resume_text,
        jd_text=job_description,
        job_title=job_title,
        company=company,
        resume_filename=resume_filename,
    )

    # Persist in SQLite
    saved = db.save_analysis(result)

    return jsonify({"success": True, "analysis": saved}), 201


@bp.get("/api/analysis-history")
def get_history():
    """Retrieve previous analyses ordered newest first."""
    db = current_app.config["DB"]
    limit = request.args.get("limit", 50, type=int)
    analyses = db.get_history(limit=limit)
    return jsonify({"success": True, "analyses": analyses})


@bp.get("/api/analysis/<analysis_id>")
def get_analysis(analysis_id: str):
    """Retrieve a single analysis report by its ID."""
    db = current_app.config["DB"]
    item = db.get_analysis(analysis_id)
    if not item:
        raise ApiError("Analysis not found.", 404, "not_found")
    return jsonify({"success": True, "analysis": item})


@bp.delete("/api/analysis/<analysis_id>")
def delete_analysis(analysis_id: str):
    """Delete an analysis report."""
    db = current_app.config["DB"]
    deleted = db.delete_analysis(analysis_id)
    if not deleted:
        raise ApiError("Analysis not found.", 404, "not_found")
    return jsonify({"success": True, "message": "Analysis deleted."})


@bp.get("/api/analysis/<analysis_id>/report")
def download_pdf_report(analysis_id: str):
    """Generate and download a professional PDF report."""
    db = current_app.config["DB"]
    item = db.get_analysis(analysis_id)
    if not item:
        raise ApiError("Analysis not found.", 404, "not_found")

    pdf_bytes = generate_pdf_report(item)
    safe_name = f"skillscope-report-{analysis_id[:8]}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=\"{safe_name}\"",
            "Cache-Control": "no-cache",
        },
    )


@bp.get("/api/stats")
def get_stats():
    """Retrieve aggregate statistics for the dashboard."""
    db = current_app.config["DB"]
    stats = db.get_stats()
    return jsonify({"success": True, "stats": stats})
