"""Application Tracking System (ATS) routes for students."""
from flask import Blueprint, current_app, g, jsonify, request

from utils.auth import require_auth
from utils.errors import ApiError

bp = Blueprint("applications", __name__)

VALID_STATUSES = {
    "Interested",
    "Applied",
    "Assessment",
    "Interview Scheduled",
    "Selected",
    "Rejected",
}


@bp.get("/api/applications")
@require_auth
def list_applications():
    db = current_app.config["DB"]
    status = request.args.get("status", "").strip()
    if status and status != "All" and status not in VALID_STATUSES:
        raise ApiError("Invalid application status filter.", 400, "invalid_status")
    items = db.list_applications(g.current_user["id"], status=status if status and status != "All" else None)
    return jsonify({"success": True, "applications": items, "statuses": sorted(list(VALID_STATUSES))})


@bp.post("/api/applications")
@require_auth
def create_application():
    db = current_app.config["DB"]
    user = g.current_user
    data = request.get_json(silent=True) or {}

    job_id = data.get("job_id")
    company = str(data.get("company", "")).strip()
    job_role = str(data.get("job_role", "")).strip()
    location = str(data.get("location", "")).strip()
    salary_text = str(data.get("salary_text", "")).strip()
    apply_url = str(data.get("apply_url", "")).strip()

    if job_id:
        job = db.get_job(job_id)
        if not job:
            raise ApiError("Job listing not found.", 404, "job_not_found")
        company = company or job["company"]
        job_role = job_role or job["title"]
        location = location or job.get("location", "")
        salary_text = salary_text or job.get("salary_text", "")
        apply_url = apply_url or job.get("apply_url", "")

    if not company or not job_role:
        raise ApiError("Company and job role are required.", 400, "missing_fields")

    status = str(data.get("status", "Interested")).strip() or "Interested"
    if status not in VALID_STATUSES:
        raise ApiError(f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}.", 400, "invalid_status")

    created = db.create_application(
        user["id"],
        {
            "job_id": job_id,
            "company": company,
            "job_role": job_role,
            "location": location,
            "salary_text": salary_text,
            "apply_url": apply_url,
            "status": status,
            "application_date": str(data.get("application_date", "")).strip(),
            "interview_date": str(data.get("interview_date", "")).strip(),
            "notes": str(data.get("notes", "")).strip(),
        },
    )
    return jsonify({"success": True, "application": created}), 201


@bp.patch("/api/applications/<app_id>")
@require_auth
def update_application(app_id: str):
    db = current_app.config["DB"]
    data = request.get_json(silent=True) or {}
    if "status" in data:
        status = str(data["status"]).strip()
        if status not in VALID_STATUSES:
            raise ApiError(f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}.", 400, "invalid_status")
    updated = db.update_application(app_id, g.current_user["id"], data)
    if not updated:
        raise ApiError("Application record not found.", 404, "not_found")
    return jsonify({"success": True, "application": updated})


@bp.delete("/api/applications/<app_id>")
@require_auth
def delete_application(app_id: str):
    db = current_app.config["DB"]
    if not db.delete_application(app_id, g.current_user["id"]):
        raise ApiError("Application record not found.", 404, "not_found")
    return jsonify({"success": True, "message": "Application removed."})
