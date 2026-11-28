"""Student profile routes."""
from flask import Blueprint, current_app, g, jsonify, request

from utils.auth import require_auth
from utils.errors import ApiError

bp = Blueprint("profile", __name__)

VALID_EXPERIENCE_LEVELS = {"student", "fresher", "internship", "entry", "junior", "mid", "senior"}


def _normalize_str_list(val) -> list[str]:
    if val is None:
        return []
    if isinstance(val, str):
        return [x.strip() for x in val.split(",") if x.strip()]
    if isinstance(val, list):
        out = []
        for item in val:
            if isinstance(item, dict):
                out.append(item)
            elif str(item).strip():
                out.append(str(item).strip())
        return out
    return []


@bp.get("/api/profile")
@require_auth
def get_profile():
    db = current_app.config["DB"]
    user = g.current_user
    profile = db.get_profile(user["id"])
    if not profile:
        profile = db.upsert_profile(user["id"], {"full_name": user["full_name"], "email": user["email"]})
    return jsonify({"success": True, "profile": profile})


@bp.route("/api/profile", methods=["PUT", "PATCH"])
@require_auth
def update_profile():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        raise ApiError("Invalid JSON payload.", 400, "invalid_payload")

    user = g.current_user
    db = current_app.config["DB"]

    payload = {}
    for field in (
        "full_name",
        "email",
        "phone",
        "education",
        "degree",
        "specialization",
        "graduation_year",
        "cgpa",
        "preferred_salary",
    ):
        if field in data:
            payload[field] = str(data[field] or "").strip()

    if "full_name" in payload and len(payload["full_name"]) < 2:
        raise ApiError("Full name must be at least 2 characters.", 400, "invalid_name")

    if "experience_level" in data:
        lvl = str(data["experience_level"] or "fresher").strip().lower()
        if lvl not in VALID_EXPERIENCE_LEVELS:
            raise ApiError("Invalid experience level.", 400, "invalid_experience_level")
        payload["experience_level"] = lvl

    for list_field in (
        "technical_skills",
        "soft_skills",
        "projects",
        "internships",
        "certifications",
        "preferred_roles",
        "preferred_locations",
    ):
        if list_field in data:
            payload[list_field] = _normalize_str_list(data[list_field])

    updated = db.upsert_profile(user["id"], payload)
    return jsonify({"success": True, "profile": updated})


@bp.post("/api/profile/sync-from-resume")
@require_auth
def sync_profile_from_resume():
    """Merge extracted fields from the student's latest (or specified) resume into their profile."""
    data = request.get_json(silent=True) or {}
    user = g.current_user
    db = current_app.config["DB"]
    resume_id = data.get("resume_id")
    resume = db.get_resume(resume_id, user_id=user["id"]) if resume_id else db.get_latest_resume(user["id"])
    if not resume:
        raise ApiError("No uploaded resume found to sync from.", 404, "resume_not_found")

    existing = db.get_profile(user["id"]) or {}
    merged_tech = sorted(
        list(set(existing.get("technical_skills", [])).union(set(resume.get("extracted_skills", []))))
    )
    payload = {
        "phone": existing.get("phone") or resume.get("extracted_phone", ""),
        "education": existing.get("education") or "; ".join(resume.get("extracted_education", [])[:2]),
        "technical_skills": merged_tech,
        "projects": existing.get("projects") or resume.get("extracted_projects", [])[:6],
        "internships": existing.get("internships") or resume.get("extracted_internships", [])[:6],
        "certifications": existing.get("certifications") or resume.get("extracted_certifications", [])[:6],
    }
    updated = db.upsert_profile(user["id"], payload)
    return jsonify({"success": True, "profile": updated})
