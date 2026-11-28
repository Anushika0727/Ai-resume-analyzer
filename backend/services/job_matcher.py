"""Resume-to-job matching & compatibility scoring engine.

Computes multi-factor compatibility using:
- Skills similarity (taxonomy overlap + TF-IDF cosine similarity)
- Education compatibility
- Experience compatibility
- Relevant project experience
- Mandatory eligibility requirements

Note: Compatibility and eligibility scores measure profile/resume alignment
with stated job requirements and NEVER represent guaranteed selection probabilities.
"""
import re
from typing import Any, Dict, List, Optional

import numpy as np

from services.nlp_engine import calculate_text_similarity, extract_skills_from_text

EXP_LEVEL_YEARS = {
    "student": 0,
    "fresher": 0,
    "internship": 0,
    "entry": 1,
    "junior": 1,
    "mid": 3,
    "senior": 5,
}


def _parse_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)", str(val))
    return float(m.group(1)) if m else None


def score_job_for_student(
    job: Dict[str, Any],
    resume: Optional[Dict[str, Any]],
    profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compare student's resume & profile with a job listing and return transparent scores."""
    profile = profile or {}
    resume = resume or {}

    # Combine student's known skills from resume + profile
    resume_skills = set(resume.get("extracted_skills") or [])
    profile_skills = set(profile.get("technical_skills") or [])
    student_skills = resume_skills.union(profile_skills)

    # Combine resume raw text or profile summary for TF-IDF similarity
    resume_text = (resume.get("raw_text") or "").strip()
    if not resume_text:
        parts = [
            profile.get("education", ""),
            profile.get("degree", ""),
            profile.get("specialization", ""),
            " ".join(profile.get("technical_skills") or []),
            " ".join(str(p) for p in (profile.get("projects") or [])),
            " ".join(str(i) for i in (profile.get("internships") or [])),
        ]
        resume_text = " ".join(p for p in parts if p).strip()

    job_desc = job.get("description") or job.get("title") or ""
    job_skills = set(job.get("required_skills") or extract_skills_from_text(f"{job.get('title', '')} {job_desc}"))

    matching_skills = sorted(list(student_skills.intersection(job_skills)))
    missing_skills = sorted(list(job_skills.difference(student_skills)))

    # 1. Skills similarity (0-100)
    text_sim = calculate_text_similarity(resume_text, f"{job.get('title', '')} {job_desc}") if resume_text else 0.0
    if job_skills:
        skill_overlap = (len(matching_skills) / len(job_skills)) * 100.0
        skills_similarity = round(float(np.clip(0.75 * skill_overlap + 0.25 * text_sim, 0.0, 100.0)), 1)
    else:
        skill_overlap = text_sim
        skills_similarity = round(text_sim, 1)

    resume_match_score = round(float(np.clip(0.65 * skill_overlap + 0.35 * text_sim, 0.0, 100.0)), 1)

    # 2. Education compatibility (0-100)
    elig = job.get("eligibility_requirements") or {}
    req_degrees = [d.lower() for d in (elig.get("required_degrees") or [])]
    student_edu_text = " ".join(
        [
            str(profile.get("education", "")),
            str(profile.get("degree", "")),
            str(profile.get("specialization", "")),
            " ".join(resume.get("extracted_education") or []),
        ]
    ).lower()

    if not req_degrees:
        education_compatibility = 90.0 if student_edu_text.strip() else 70.0
    else:
        matched_deg = any(d in student_edu_text for d in req_degrees)
        has_cs_or_eng = any(k in student_edu_text for k in ("computer", "software", "engineering", "b.tech", "b.s", "bca", "mca", "m.tech", "m.s", "bachelor", "master"))
        if matched_deg:
            education_compatibility = 100.0
        elif has_cs_or_eng:
            education_compatibility = 80.0
        elif student_edu_text.strip():
            education_compatibility = 55.0
        else:
            education_compatibility = 40.0

    # Check CGPA eligibility if stated
    cgpa_ok = True
    req_cgpa = _parse_float(elig.get("min_cgpa"))
    stu_cgpa = _parse_float(profile.get("cgpa"))
    if req_cgpa is not None and stu_cgpa is not None:
        # Handle 10-point vs 4-point scale conservatively
        if req_cgpa <= 4.0 and stu_cgpa > 4.0:
            stu_scaled = (stu_cgpa / 10.0) * 4.0
            cgpa_ok = stu_scaled >= req_cgpa
        else:
            cgpa_ok = stu_cgpa >= req_cgpa
        if not cgpa_ok:
            education_compatibility = min(education_compatibility, 45.0)

    # 3. Experience compatibility (0-100)
    student_lvl = str(profile.get("experience_level", "fresher")).lower()
    student_years = EXP_LEVEL_YEARS.get(student_lvl, 0)
    if resume.get("extracted_internships") or profile.get("internships"):
        student_years = max(student_years, 1)
    min_req_years = int(elig.get("min_years_experience") or 0)
    job_level = str(job.get("experience_level", "entry")).lower()

    if job.get("employment_type") == "internship" or job_level == "fresher":
        experience_compatibility = 100.0 if student_years <= 2 else 85.0
    elif min_req_years <= student_years:
        experience_compatibility = 100.0
    elif min_req_years - student_years == 1:
        experience_compatibility = 72.0
    elif min_req_years - student_years <= 2:
        experience_compatibility = 50.0
    else:
        experience_compatibility = 25.0

    # 4. Relevant project experience (0-100)
    projects_list = (resume.get("extracted_projects") or []) + (profile.get("projects") or [])
    projects_text = " ".join(str(p) for p in projects_list)
    if not projects_text.strip():
        project_relevance = 30.0
    else:
        proj_skills = extract_skills_from_text(projects_text)
        proj_overlap = len(proj_skills.intersection(job_skills))
        if job_skills and proj_overlap > 0:
            project_relevance = min(100.0, 55.0 + proj_overlap * 15.0)
        else:
            proj_sim = calculate_text_similarity(projects_text, job_desc)
            project_relevance = max(45.0, min(90.0, 45.0 + proj_sim))

    # 5. Mandatory Eligibility Score & Status
    eligibility_score = round(
        float(np.clip(0.45 * education_compatibility + 0.55 * experience_compatibility, 0.0, 100.0)),
        1,
    )
    if not cgpa_ok or experience_compatibility < 50.0:
        eligibility_status = "Needs Review (Experience/Academic Gap)"
    elif eligibility_score >= 75.0:
        eligibility_status = "Eligible"
    else:
        eligibility_status = "Partially Eligible"

    # Preferred role/location small alignment bonus inside compatibility
    pref_roles = [r.lower() for r in (profile.get("preferred_roles") or [])]
    role_bonus = 5.0 if any(r in (job.get("title") or "").lower() for r in pref_roles) else 0.0

    compatibility_score = round(
        float(
            np.clip(
                0.45 * skills_similarity
                + 0.15 * education_compatibility
                + 0.15 * experience_compatibility
                + 0.15 * project_relevance
                + 0.10 * eligibility_score
                + role_bonus,
                0.0,
                100.0,
            )
        ),
        1,
    )

    return {
        "job_id": job["id"],
        "resume_id": resume.get("id"),
        "compatibility_score": compatibility_score,
        "skills_similarity": round(skills_similarity, 1),
        "education_compatibility": round(education_compatibility, 1),
        "experience_compatibility": round(experience_compatibility, 1),
        "project_relevance": round(project_relevance, 1),
        "eligibility_score": eligibility_score,
        "eligibility_status": eligibility_status,
        "resume_match_score": resume_match_score,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "assessment_summary": {
            "required_skill_count": len(job_skills),
            "matched_skill_count": len(matching_skills),
            "min_years_required": min_req_years,
            "required_degrees": elig.get("required_degrees") or [],
            "disclaimer": "Compatibility and eligibility scores measure profile alignment with stated requirements and do not represent a guarantee or probability of selection.",
        },
    }


def refresh_and_score_jobs_for_user(
    db: Any,
    cfg: Dict[str, Any],
    user_id: str,
    fetch_live: bool = True,
    query: str = "",
    location: str = "",
) -> Dict[str, Any]:
    """Optionally fetch live jobs from legitimate providers, persist them, and score against user's resume/profile."""
    from services.job_providers import fetch_live_jobs

    profile = db.get_profile(user_id) or {}
    resume = db.get_latest_resume(user_id)

    search_query = query.strip()
    if not search_query:
        pref_roles = profile.get("preferred_roles") or []
        if pref_roles:
            search_query = str(pref_roles[0])
        elif resume and resume.get("extracted_skills"):
            search_query = " ".join(resume["extracted_skills"][:2])
        else:
            search_query = "software developer"

    provider_status: List[Dict[str, Any]] = []
    if fetch_live:
        live_res = fetch_live_jobs(cfg, query=search_query, location=location, limit_per_provider=25)
        provider_status = live_res["provider_status"]
        for raw_job in live_res["jobs"]:
            db.upsert_job(raw_job)

    stored_jobs = db.list_jobs(limit=120)
    for job in stored_jobs:
        scored = score_job_for_student(job, resume, profile)
        db.save_job_recommendation(user_id, scored)

    recommendations = db.get_user_recommendations(user_id, limit=120)
    return {
        "recommendations": recommendations,
        "provider_status": provider_status,
        "search_query": search_query,
        "has_resume": bool(resume),
    }
