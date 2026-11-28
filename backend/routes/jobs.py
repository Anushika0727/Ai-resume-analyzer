"""Smart Job Recommendation and Job Search routes (real external job APIs only)."""
from flask import Blueprint, current_app, g, jsonify, request

from services.job_matcher import refresh_and_score_jobs_for_user, score_job_for_student
from services.readiness_engine import compute_readiness_assessment
from utils.auth import require_auth
from utils.errors import ApiError

bp = Blueprint("jobs", __name__)


def _apply_job_filters(recs: list[dict], args) -> list[dict]:
    high_match = args.get("high_match", "").lower() == "true"
    emp_type = (args.get("employment_type") or "").strip().lower()
    exp_level = (args.get("experience_level") or "").strip().lower()
    remote_only = args.get("remote", "").lower() == "true"
    location = (args.get("location") or "").strip().lower()
    category = (args.get("category") or "").strip().lower()
    q = (args.get("q") or "").strip().lower()

    out = []
    for r in recs:
        if high_match and float(r.get("compatibility_score", 0)) < 65.0:
            continue
        if emp_type and emp_type != "all":
            if emp_type == "fresher":
                if r.get("experience_level") != "fresher" and "fresher" not in (r.get("title") or "").lower():
                    continue
            elif r.get("employment_type") != emp_type:
                continue
        if exp_level and exp_level != "all" and r.get("experience_level") != exp_level:
            continue
        if remote_only and not r.get("is_remote"):
            continue
        if location and location not in (r.get("location") or "").lower():
            continue
        if category and category not in (r.get("category") or "").lower():
            continue
        if q:
            hay = f"{r.get('title', '')} {r.get('company', '')} {r.get('description', '')} {' '.join(r.get('required_skills') or [])}".lower()
            if q not in hay:
                continue
        out.append(r)
    return out


@bp.get("/api/jobs/recommendations")
@require_auth
def get_job_recommendations():
    """Return personalized recommended jobs sorted descending by compatibility score."""
    cfg = current_app.config
    db = cfg["DB"]
    user = g.current_user

    refresh = request.args.get("refresh", "false").lower() == "true"
    query = request.args.get("q", "").strip()
    location = request.args.get("location", "").strip()

    existing = db.get_user_recommendations(user["id"], limit=120)
    provider_status = []
    if refresh or not existing:
        res = refresh_and_score_jobs_for_user(
            db=db,
            cfg=cfg,
            user_id=user["id"],
            fetch_live=True,
            query=query,
            location=location,
        )
        existing = res["recommendations"]
        provider_status = res["provider_status"]

    filtered = _apply_job_filters(existing, request.args)
    return jsonify(
        {
            "success": True,
            "jobs": filtered,
            "total_unfiltered": len(existing),
            "provider_status": provider_status,
            "disclaimer": "Compatibility scores measure profile and resume alignment and do not represent guaranteed selection probabilities.",
        }
    )


@bp.post("/api/jobs/search")
@require_auth
def search_jobs():
    """Search live legitimate job APIs and re-score against student's resume & profile."""
    cfg = current_app.config
    db = cfg["DB"]
    user = g.current_user
    data = request.get_json(silent=True) or {}
    query = str(data.get("query", "")).strip()
    location = str(data.get("location", "")).strip()

    res = refresh_and_score_jobs_for_user(
        db=db,
        cfg=cfg,
        user_id=user["id"],
        fetch_live=True,
        query=query,
        location=location,
    )

    recs = res["recommendations"]
    if query:
        ql = query.lower()
        # Keep matching jobs at the top, preserving compatibility order
        matched = [
            r for r in recs
            if ql in f"{r.get('title', '')} {r.get('company', '')} {r.get('description', '')} {' '.join(r.get('required_skills') or [])}".lower()
        ]
        if matched:
            recs = matched

    return jsonify(
        {
            "success": True,
            "jobs": recs,
            "search_query": res["search_query"],
            "provider_status": res["provider_status"],
        }
    )


@bp.get("/api/jobs/<job_id>")
@require_auth
def get_job_detail(job_id: str):
    """Retrieve full job details, student compatibility breakdown, and 3-score readiness assessment."""
    db = current_app.config["DB"]
    user = g.current_user
    job = db.get_job(job_id)
    if not job:
        raise ApiError("Job listing not found.", 404, "job_not_found")

    rec = db.get_user_recommendation_for_job(user["id"], job_id)
    if not rec:
        resume = db.get_latest_resume(user["id"])
        profile = db.get_profile(user["id"])
        scored = score_job_for_student(job, resume, profile)
        db.save_job_recommendation(user["id"], scored)
        rec = db.get_user_recommendation_for_job(user["id"], job_id)

    readiness = compute_readiness_assessment(db, user["id"], job_id=job_id)
    return jsonify({"success": True, "job": rec or job, "readiness": readiness})


@bp.get("/api/jobs/providers")
@require_auth
def get_provider_info():
    cfg = current_app.config
    providers = [
        {
            "name": "Adzuna",
            "configured": bool(cfg.get("ADZUNA_APP_ID") and cfg.get("ADZUNA_APP_KEY")),
            "country": cfg.get("ADZUNA_COUNTRY", "in"),
            "requires_key": True,
        },
        {"name": "Remotive", "configured": True, "requires_key": False},
        {"name": "Arbeitnow", "configured": True, "requires_key": False},
        {"name": "The Muse", "configured": True, "requires_key": False},
    ]
    return jsonify({"success": True, "providers": providers})
