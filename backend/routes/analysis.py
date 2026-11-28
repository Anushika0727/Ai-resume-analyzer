"""Analysis and report routes (preserved backward compatibility + strict user isolation)."""
from flask import Blueprint, Response, current_app, g, jsonify, request

from services.job_matcher import refresh_and_score_jobs_for_user
from services.nlp_engine import analyze_resume_and_job
from services.pdf_generator import generate_pdf_report
from services.resume_analyzer import evaluate_resume_quality, extract_structured_resume
from services.resume_parser import parse_resume
from utils.auth import get_optional_user, require_auth
from utils.errors import ApiError

bp = Blueprint("analysis", __name__)


@bp.post("/api/analyze")
def analyze():
    """Analyze a resume against a job description.

    Preserves the existing contract while saving structured resume history and user ownership
    when authenticated.
    """
    cfg = current_app.config
    db = cfg["DB"]
    user = get_optional_user()

    job_title = ""
    company = ""
    job_description = ""
    resume_text = ""
    resume_filename = "resume"
    file_type = "txt"
    pages = None
    word_count = 0

    if request.is_json:
        data = request.get_json() or {}
        job_title = str(data.get("job_title", "")).strip()
        company = str(data.get("company", "")).strip()
        job_description = str(data.get("job_description", "")).strip()
        resume_text = str(data.get("resume_text", "")).strip()
        resume_filename = str(data.get("resume_filename", "resume.txt")).strip()
        word_count = len(resume_text.split())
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
        file_type = parsed.file_type
        pages = parsed.pages
        word_count = parsed.word_count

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

    # Extract structured resume fields + ATS audit
    structured = extract_structured_resume(resume_text)
    quality = evaluate_resume_quality(resume_text, structured, word_count, target_role=job_title)
    result["resume_score"] = quality["resume_score"]
    result["ats_recommendations"] = quality["ats_recommendations"]
    result["extracted_sections"] = structured

    if user:
        saved_resume = db.save_resume(
            user["id"],
            {
                "filename": resume_filename,
                "file_type": file_type,
                "pages": pages,
                "word_count": word_count,
                "raw_text": resume_text,
                "extracted_name": structured["name"],
                "extracted_email": structured["email"],
                "extracted_phone": structured["phone"],
                "extracted_education": structured["education"],
                "extracted_skills": structured["skills"],
                "extracted_projects": structured["projects"],
                "extracted_experience": structured["experience"],
                "extracted_internships": structured["internships"],
                "extracted_certifications": structured["certifications"],
                "resume_score": quality["resume_score"],
                "strong_points": quality["strong_points"],
                "missing_skills": result["missing_skills"],
                "improvement_suggestions": quality["improvement_suggestions"],
                "ats_recommendations": quality["ats_recommendations"],
            },
        )
        result["user_id"] = user["id"]
        result["resume_id"] = saved_resume["id"]

    saved = db.save_analysis(result)

    if user and request.form.get("auto_match_jobs", "true").lower() == "true":
        try:
            refresh_and_score_jobs_for_user(
                db=db,
                cfg=cfg,
                user_id=user["id"],
                fetch_live=request.form.get("skip_live_jobs", "false").lower() != "true",
                query=job_title,
            )
        except Exception:
            current_app.logger.exception("Auto job matching failed during /api/analyze")

    return jsonify({"success": True, "analysis": saved}), 201


@bp.get("/api/analysis-history")
@require_auth
def get_history():
    """Retrieve authenticated student's previous analyses ordered newest first."""
    db = current_app.config["DB"]
    limit = request.args.get("limit", 50, type=int)
    analyses = db.get_history(limit=limit, user_id=g.current_user["id"])
    return jsonify({"success": True, "analyses": analyses})


def _authorize_analysis_item(db, analysis_id: str):
    item = db.get_analysis(analysis_id)
    if not item:
        raise ApiError("Analysis not found.", 404, "not_found")
    owner_id = item.get("user_id")
    user = get_optional_user()
    if owner_id is not None:
        if not user:
            raise ApiError("Authentication required to view this analysis.", 401, "unauthorized")
        if owner_id != user["id"]:
            raise ApiError("You do not have permission to access this analysis.", 403, "forbidden")
    return item


@bp.get("/api/analysis/<analysis_id>")
def get_analysis(analysis_id: str):
    """Retrieve a single analysis report by its ID (enforcing user isolation)."""
    db = current_app.config["DB"]
    item = _authorize_analysis_item(db, analysis_id)
    return jsonify({"success": True, "analysis": item})


@bp.delete("/api/analysis/<analysis_id>")
def delete_analysis(analysis_id: str):
    """Delete an analysis report (enforcing user isolation)."""
    db = current_app.config["DB"]
    item = _authorize_analysis_item(db, analysis_id)
    deleted = db.delete_analysis(analysis_id, user_id=item.get("user_id"))
    if not deleted:
        raise ApiError("Analysis not found.", 404, "not_found")
    return jsonify({"success": True, "message": "Analysis deleted."})


@bp.get("/api/analysis/<analysis_id>/report")
def download_pdf_report(analysis_id: str):
    """Generate and download a professional PDF report."""
    db = current_app.config["DB"]
    item = _authorize_analysis_item(db, analysis_id)
    pdf_bytes = generate_pdf_report(item)
    safe_name = f"skillscope-report-{analysis_id[:8]}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"',
            "Cache-Control": "no-cache",
        },
    )


@bp.get("/api/stats")
@require_auth
def get_stats():
    """Retrieve aggregate statistics for the authenticated student's dashboard."""
    db = current_app.config["DB"]
    stats = db.get_stats(user_id=g.current_user["id"])
    return jsonify({"success": True, "stats": stats})
