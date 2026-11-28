"""Resume upload, structured extraction, ATS audit, and saved resume history routes."""
from flask import Blueprint, current_app, g, jsonify, request

from services.job_matcher import refresh_and_score_jobs_for_user
from services.resume_analyzer import analyze_standalone_resume
from services.resume_parser import parse_resume
from utils.auth import get_optional_user, require_auth
from utils.errors import ApiError

bp = Blueprint("resume", __name__)


@bp.post("/api/upload-resume")
def upload_resume():
    """Validate a resume and return its extracted text (preserved existing endpoint)."""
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


@bp.post("/api/resumes/analyze")
@require_auth
def analyze_and_save_resume():
    """Upload PDF/DOCX resume, extract full structured profile + ATS audit, save to DB, and match jobs."""
    cfg = current_app.config
    db = cfg["DB"]
    user = g.current_user

    file = request.files.get("resume")
    parsed = parse_resume(
        file,
        cfg["UPLOAD_DIR"],
        cfg["ALLOWED_EXTENSIONS"],
        cfg["MAX_UPLOAD_MB"],
        cfg["MIN_RESUME_CHARS"],
    )

    target_role = request.form.get("target_role", "").strip()
    company = request.form.get("company", "").strip()
    job_description = request.form.get("job_description", "").strip()
    skip_live_jobs = request.form.get("skip_live_jobs", "false").lower() == "true"

    if not target_role:
        profile = db.get_profile(user["id"]) or {}
        pref_roles = profile.get("preferred_roles") or []
        if pref_roles:
            target_role = str(pref_roles[0])

    result = analyze_standalone_resume(
        raw_text=parsed.text,
        filename=parsed.filename,
        file_type=parsed.file_type,
        pages=parsed.pages,
        word_count=parsed.word_count,
        target_role=target_role,
        jd_text=job_description,
        company=company,
    )

    saved_resume = db.save_resume(user["id"], result["resume"])

    saved_analysis = None
    if result["jd_analysis"]:
        jd_payload = dict(result["jd_analysis"])
        jd_payload["user_id"] = user["id"]
        jd_payload["resume_id"] = saved_resume["id"]
        saved_analysis = db.save_analysis(jd_payload)

    # Automatically discover and score relevant jobs after successful resume analysis
    job_match_info = {"recommendations": [], "provider_status": []}
    try:
        job_match_info = refresh_and_score_jobs_for_user(
            db=db,
            cfg=cfg,
            user_id=user["id"],
            fetch_live=not skip_live_jobs,
            query=target_role,
        )
    except Exception:
        current_app.logger.exception("Auto job matching failed after resume analysis")

    return jsonify(
        {
            "success": True,
            "resume": saved_resume,
            "structured": result["structured"],
            "analysis": saved_analysis,
            "recommended_jobs_count": len(job_match_info.get("recommendations", [])),
            "recommended_jobs_preview": job_match_info.get("recommendations", [])[:6],
            "provider_status": job_match_info.get("provider_status", []),
        }
    ), 201


@bp.get("/api/resumes")
@require_auth
def list_resumes():
    db = current_app.config["DB"]
    resumes = db.list_resumes(g.current_user["id"])
    return jsonify({"success": True, "resumes": resumes})


@bp.get("/api/resumes/<resume_id>")
@require_auth
def get_resume(resume_id: str):
    db = current_app.config["DB"]
    item = db.get_resume(resume_id, user_id=g.current_user["id"])
    if not item:
        raise ApiError("Resume not found.", 404, "not_found")
    return jsonify({"success": True, "resume": item})


@bp.delete("/api/resumes/<resume_id>")
@require_auth
def delete_resume(resume_id: str):
    db = current_app.config["DB"]
    if not db.delete_resume(resume_id, user_id=g.current_user["id"]):
        raise ApiError("Resume not found.", 404, "not_found")
    return jsonify({"success": True, "message": "Resume deleted."})
