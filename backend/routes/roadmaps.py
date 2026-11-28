"""Personalized preparation roadmap and task-tracking routes."""
from flask import Blueprint, current_app, g, jsonify, request

from services.roadmap_engine import generate_personalized_roadmap
from utils.auth import require_auth
from utils.errors import ApiError

bp = Blueprint("roadmaps", __name__)


@bp.post("/api/roadmaps/generate")
@require_auth
def create_roadmap():
    """Generate and persist a 4-, 8-, or 12-week personalized preparation roadmap."""
    db = current_app.config["DB"]
    user = g.current_user
    data = request.get_json(silent=True) or {}

    job_id = data.get("job_id")
    analysis_id = data.get("analysis_id")
    duration_raw = data.get("duration_weeks")
    duration_weeks = int(duration_raw) if str(duration_raw or "").isdigit() else None
    if duration_weeks is not None and duration_weeks not in (4, 8, 12):
        raise ApiError("Roadmap duration must be 4, 8, or 12 weeks.", 400, "invalid_duration")

    profile = db.get_profile(user["id"]) or {}
    resume = db.get_latest_resume(user["id"])

    student_skills = sorted(
        list(
            set(profile.get("technical_skills") or []).union(
                set(resume.get("extracted_skills") or []) if resume else set()
            )
        )
    )

    job_title = str(data.get("job_title", "")).strip()
    company = str(data.get("company", "")).strip()
    jd_text = str(data.get("job_description", "")).strip()

    if job_id:
        job = db.get_job(job_id)
        if not job:
            raise ApiError("Selected job was not found.", 404, "job_not_found")
        job_title = job["title"]
        company = job["company"]
        jd_text = f"{job['description']}\nRequired skills: {', '.join(job.get('required_skills') or [])}"
    elif analysis_id:
        analysis = db.get_analysis(analysis_id, user_id=user["id"])
        if not analysis:
            raise ApiError("Analysis not found.", 404, "analysis_not_found")
        job_title = analysis["job_title"]
        company = analysis.get("company", "")
        jd_text = analysis["job_description"]
        if not student_skills:
            student_skills = list(
                set(analysis.get("matching_skills") or []).union(set(analysis.get("additional_skills") or []))
            )

    if not job_title:
        raise ApiError("Job title or job_id is required to generate a roadmap.", 400, "missing_job_title")
    if not jd_text:
        jd_text = job_title

    generated = generate_personalized_roadmap(
        job_title=job_title,
        jd_text=jd_text,
        student_skills=student_skills,
        company=company,
        duration_weeks=duration_weeks,
        job_id=job_id,
        resume_id=resume["id"] if resume else None,
        analysis_id=analysis_id,
    )

    saved = db.create_preparation_roadmap(user["id"], generated["roadmap"], generated["tasks"])
    return jsonify({"success": True, "roadmap": saved}), 201


@bp.get("/api/roadmaps")
@require_auth
def list_roadmaps():
    db = current_app.config["DB"]
    roadmaps = db.list_preparation_roadmaps(g.current_user["id"])
    return jsonify({"success": True, "roadmaps": roadmaps})


@bp.get("/api/roadmaps/<roadmap_id>")
@require_auth
def get_roadmap(roadmap_id: str):
    db = current_app.config["DB"]
    roadmap = db.get_preparation_roadmap(roadmap_id, g.current_user["id"])
    if not roadmap:
        raise ApiError("Preparation roadmap not found.", 404, "not_found")
    return jsonify({"success": True, "roadmap": roadmap})


@bp.post("/api/roadmaps/<roadmap_id>/regenerate")
@require_auth
def regenerate_roadmap(roadmap_id: str):
    db = current_app.config["DB"]
    user = g.current_user
    existing = db.get_preparation_roadmap(roadmap_id, user["id"])
    if not existing:
        raise ApiError("Preparation roadmap not found.", 404, "not_found")

    data = request.get_json(silent=True) or {}
    duration_raw = data.get("duration_weeks", existing.get("duration_weeks"))
    duration_weeks = int(duration_raw) if str(duration_raw or "").isdigit() else None
    if duration_weeks is not None and duration_weeks not in (4, 8, 12):
        raise ApiError("Roadmap duration must be 4, 8, or 12 weeks.", 400, "invalid_duration")

    profile = db.get_profile(user["id"]) or {}
    resume = db.get_latest_resume(user["id"])
    student_skills = sorted(
        list(
            set(profile.get("technical_skills") or []).union(
                set(resume.get("extracted_skills") or []) if resume else set()
            )
        )
    )

    jd_text = existing["job_title"]
    if existing.get("job_id"):
        job = db.get_job(existing["job_id"])
        if job:
            jd_text = f"{job['description']}\nRequired skills: {', '.join(job.get('required_skills') or [])}"
    elif existing.get("analysis_id"):
        an = db.get_analysis(existing["analysis_id"], user_id=user["id"])
        if an:
            jd_text = an["job_description"]
    elif existing.get("missing_skills"):
        jd_text = f"{existing['job_title']}\nSkills: {', '.join(existing['missing_skills'])}"

    generated = generate_personalized_roadmap(
        job_title=existing["job_title"],
        jd_text=jd_text,
        student_skills=student_skills,
        company=existing.get("company", ""),
        duration_weeks=duration_weeks,
        job_id=existing.get("job_id"),
        resume_id=resume["id"] if resume else existing.get("resume_id"),
        analysis_id=existing.get("analysis_id"),
    )
    updated = db.replace_preparation_roadmap_contents(roadmap_id, user["id"], generated["roadmap"], generated["tasks"])
    return jsonify({"success": True, "roadmap": updated})


@bp.patch("/api/roadmaps/<roadmap_id>/tasks/<task_id>")
@require_auth
def toggle_task(roadmap_id: str, task_id: str):
    db = current_app.config["DB"]
    data = request.get_json(silent=True) or {}
    if "is_completed" not in data:
        raise ApiError("'is_completed' boolean is required.", 400, "missing_field")
    updated = db.toggle_roadmap_task(
        roadmap_id=roadmap_id,
        task_id=task_id,
        user_id=g.current_user["id"],
        is_completed=bool(data["is_completed"]),
    )
    if not updated:
        raise ApiError("Roadmap task not found.", 404, "not_found")
    return jsonify({"success": True, "roadmap": updated})


@bp.delete("/api/roadmaps/<roadmap_id>")
@require_auth
def delete_roadmap(roadmap_id: str):
    db = current_app.config["DB"]
    if not db.delete_preparation_roadmap(roadmap_id, g.current_user["id"]):
        raise ApiError("Preparation roadmap not found.", 404, "not_found")
    return jsonify({"success": True, "message": "Preparation roadmap deleted."})
