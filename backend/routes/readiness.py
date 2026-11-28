"""Job Readiness Assessment and Dashboard Overview routes."""
from collections import Counter

from flask import Blueprint, current_app, g, jsonify, request

from services.readiness_engine import compute_readiness_assessment
from utils.auth import require_auth

bp = Blueprint("readiness", __name__)


@bp.get("/api/readiness")
@require_auth
def get_readiness():
    db = current_app.config["DB"]
    job_id = request.args.get("job_id")
    roadmap_id = request.args.get("roadmap_id")
    assessment = compute_readiness_assessment(
        db=db,
        user_id=g.current_user["id"],
        job_id=job_id,
        roadmap_id=roadmap_id,
    )
    return jsonify({"success": True, "assessment": assessment})


@bp.get("/api/dashboard")
@require_auth
def get_dashboard_summary():
    """Aggregate student-scoped widgets for the main Career Companion dashboard."""
    db = current_app.config["DB"]
    uid = g.current_user["id"]

    profile = db.get_profile(uid) or {}
    latest_resume = db.get_latest_resume(uid)
    analyses = db.get_history(limit=20, user_id=uid)
    recommendations = db.get_user_recommendations(uid, limit=50)
    roadmaps = db.list_preparation_roadmaps(uid)
    applications = db.list_applications(uid)

    resume_score = float(latest_resume["resume_score"]) if latest_resume else (
        float(analyses[0]["overall_score"]) if analyses else 0.0
    )
    high_match_jobs = [r for r in recommendations if float(r.get("compatibility_score", 0)) >= 65.0]

    # Skills to improve (frequency across top recommended jobs or latest resume)
    gap_counter: Counter = Counter()
    for r in recommendations[:10]:
        for s in r.get("missing_skills") or []:
            gap_counter[s] += 1
    if not gap_counter and latest_resume:
        for s in latest_resume.get("missing_skills") or []:
            gap_counter[s] += 1
    skills_to_improve = [s for s, _ in gap_counter.most_common(8)]

    # Preparation completion %
    total_tasks = sum(r["progress"]["total_tasks"] for r in roadmaps)
    completed_tasks = sum(r["progress"]["completed_tasks"] for r in roadmaps)
    prep_pct = round((completed_tasks / total_tasks) * 100.0, 1) if total_tasks else 0.0

    submitted_statuses = {"Applied", "Assessment", "Interview Scheduled", "Selected"}
    applications_submitted = sum(1 for a in applications if a.get("status") in submitted_statuses)
    upcoming_interviews = [
        a for a in applications
        if a.get("status") == "Interview Scheduled" or (a.get("interview_date") and a.get("status") not in ("Rejected", "Selected"))
    ]

    readiness = compute_readiness_assessment(db, uid)

    return jsonify(
        {
            "success": True,
            "dashboard": {
                "resume_score": round(resume_score, 1),
                "has_resume": bool(latest_resume),
                "recommended_jobs_count": len(recommendations),
                "high_match_count": len(high_match_jobs),
                "skills_to_improve": skills_to_improve,
                "preparation_completion_pct": prep_pct,
                "active_roadmaps_count": len(roadmaps),
                "applications_submitted": applications_submitted,
                "total_applications": len(applications),
                "upcoming_interviews_count": len(upcoming_interviews),
                "upcoming_interviews": upcoming_interviews[:5],
                "top_recommendations": recommendations[:4],
                "recent_analyses": analyses[:6],
                "readiness": readiness,
                "profile_complete_pct": _profile_completeness(profile),
            },
        }
    )


def _profile_completeness(profile: dict) -> int:
    fields = [
        profile.get("full_name"),
        profile.get("email"),
        profile.get("degree"),
        profile.get("graduation_year"),
        profile.get("technical_skills"),
        profile.get("projects") or profile.get("internships"),
        profile.get("preferred_roles"),
        profile.get("preferred_locations"),
    ]
    filled = sum(1 for f in fields if f)
    return int(round((filled / len(fields)) * 100))
