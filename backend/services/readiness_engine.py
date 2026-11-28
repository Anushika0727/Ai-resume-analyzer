"""Job Readiness Assessment engine computing three transparent scores.

A. Resume Match Score
B. Eligibility Score
C. Preparation Readiness Score

Explicitly never presents any score as a selection probability.
"""
from typing import Any, Dict, List, Optional

import numpy as np

from services.job_matcher import score_job_for_student


def compute_readiness_assessment(
    db: Any,
    user_id: str,
    job_id: Optional[str] = None,
    roadmap_id: Optional[str] = None,
) -> Dict[str, Any]:
    profile = db.get_profile(user_id) or {}
    resume = db.get_latest_resume(user_id)
    roadmaps = db.list_preparation_roadmaps(user_id)
    recommendations = db.get_user_recommendations(user_id, limit=20)

    selected_roadmap = None
    if roadmap_id:
        selected_roadmap = db.get_preparation_roadmap(roadmap_id, user_id)
    if not selected_roadmap and job_id:
        selected_roadmap = next((r for r in roadmaps if r.get("job_id") == job_id), None)
    if not selected_roadmap and roadmaps:
        selected_roadmap = roadmaps[0]

    target_job = None
    target_rec = None
    if job_id:
        target_job = db.get_job(job_id)
        target_rec = db.get_user_recommendation_for_job(user_id, job_id)
    elif selected_roadmap and selected_roadmap.get("job_id"):
        target_job = db.get_job(selected_roadmap["job_id"])
        target_rec = db.get_user_recommendation_for_job(user_id, selected_roadmap["job_id"])
    elif recommendations:
        target_rec = recommendations[0]
        target_job = db.get_job(target_rec["job_id"])

    # A. Resume Match Score & B. Eligibility Score
    if target_job and not target_rec:
        target_rec = score_job_for_student(target_job, resume, profile)

    if target_rec:
        resume_match_score = float(target_rec.get("resume_match_score", 0.0))
        eligibility_score = float(target_rec.get("eligibility_score", 0.0))
        eligibility_status = target_rec.get("eligibility_status", "Eligible")
        matching_skills = target_rec.get("matching_skills", [])
        missing_skills = target_rec.get("missing_skills", [])
    elif resume:
        resume_match_score = float(resume.get("resume_score", 0.0))
        eligibility_score = 75.0 if (profile.get("degree") or resume.get("extracted_education")) else 55.0
        eligibility_status = "Profile Baseline"
        matching_skills = resume.get("extracted_skills", [])
        missing_skills = resume.get("missing_skills", [])
    else:
        resume_match_score = 0.0
        eligibility_score = 0.0
        eligibility_status = "No Resume Uploaded"
        matching_skills = []
        missing_skills = []

    # C. Preparation Readiness Score (based on completed learning tasks, weekly tests, and practical skills)
    if selected_roadmap:
        tasks = selected_roadmap.get("tasks") or []
        total_tasks = len(tasks)
        completed_tasks = sum(1 for t in tasks if t.get("is_completed"))
        task_pct = (completed_tasks / total_tasks) * 100.0 if total_tasks else 0.0

        test_and_project_tasks = [
            t for t in tasks if t.get("task_type") in ("weekly_test", "assignment", "mini_project")
        ]
        if test_and_project_tasks:
            tp_done = sum(1 for t in test_and_project_tasks if t.get("is_completed"))
            assessment_pct = (tp_done / len(test_and_project_tasks)) * 100.0
        else:
            assessment_pct = task_pct

        skill_count = len(set(profile.get("technical_skills") or []).union(set(resume.get("extracted_skills") or []) if resume else set()))
        practical_pct = min(100.0, skill_count * 10.0)
        prep_readiness_score = round(
            float(np.clip(0.45 * task_pct + 0.35 * assessment_pct + 0.20 * practical_pct, 0.0, 100.0)),
            1,
        )
    else:
        skill_count = len(set(profile.get("technical_skills") or []).union(set(resume.get("extracted_skills") or []) if resume else set()))
        prep_readiness_score = round(min(40.0, skill_count * 5.0), 1) if (resume or profile.get("technical_skills")) else 0.0

    # Overall Assessment narrative
    strengths: List[str] = []
    weaknesses: List[str] = []
    next_steps: List[str] = []

    if resume_match_score >= 70:
        strengths.append(f"Strong resume alignment ({resume_match_score:.0f}%) with target skill keywords.")
    elif matching_skills:
        strengths.append(f"Relevant foundation in {', '.join(matching_skills[:4])}.")

    if eligibility_score >= 75:
        strengths.append(f"Meets stated education and experience criteria ({eligibility_status}).")
    elif resume or profile.get("degree"):
        weaknesses.append(f"Eligibility check indicates potential academic or experience gaps ({eligibility_status}).")

    if selected_roadmap:
        prog = selected_roadmap["progress"]
        if prog["percentage"] >= 60:
            strengths.append(f"Consistent preparation momentum: {prog['completed_tasks']}/{prog['total_tasks']} roadmap tasks completed.")
        else:
            weaknesses.append(f"Preparation roadmap is {prog['percentage']:.0f}% complete ({prog['completed_tasks']}/{prog['total_tasks']} tasks).")
            if prog.get("next_incomplete_task"):
                nxt = prog["next_incomplete_task"]
                next_steps.append(f"Resume Week {nxt['week_number']} Day {nxt['day_number']}: {nxt['title']}.")
    else:
        weaknesses.append("No active personalized preparation roadmap created yet.")
        next_steps.append("Select a recommended job and click 'Prepare for This Job' to generate a structured roadmap.")

    if missing_skills:
        weaknesses.append(f"Missing target skills: {', '.join(missing_skills[:5])}.")
        next_steps.append(f"Prioritize building hands-on proficiency in {', '.join(missing_skills[:3])}.")

    if not resume:
        next_steps.insert(0, "Upload your PDF or DOCX resume in the Resume Analyzer to unlock full scoring.")
    elif not profile.get("projects") and not resume.get("extracted_projects"):
        next_steps.append("Add measurable technical projects to your profile and resume.")

    avg_three = (resume_match_score + eligibility_score + prep_readiness_score) / 3.0
    if not resume and not target_job:
        overall_label = "Upload a resume and select a job to generate your readiness assessment."
    elif avg_three >= 75:
        overall_label = "Well Prepared — Strong resume alignment, eligibility fit, and preparation progress."
    elif avg_three >= 50:
        overall_label = "Building Readiness — Solid baseline with clear skill and preparation milestones remaining."
    else:
        overall_label = "Early Stage — Focus on closing core skill gaps and completing weekly roadmap tasks."

    return {
        "target_job": {
            "id": target_job["id"],
            "title": target_job["title"],
            "company": target_job["company"],
        }
        if target_job
        else None,
        "roadmap_id": selected_roadmap["id"] if selected_roadmap else None,
        "scores": {
            "resume_match_score": round(resume_match_score, 1),
            "eligibility_score": round(eligibility_score, 1),
            "eligibility_status": eligibility_status,
            "preparation_readiness_score": round(prep_readiness_score, 1),
        },
        "overall_assessment": overall_label,
        "disclaimer": "These three scores evaluate resume alignment, stated requirement fit, and learning completion. They do not represent an actual probability of selection.",
        "strengths": strengths or ["Complete your profile and upload a resume to evaluate strengths."],
        "weaknesses": weaknesses or ["No major weaknesses flagged for the current baseline."],
        "skills_requiring_improvement": missing_skills,
        "recommended_next_steps": next_steps or ["Continue completing weekly roadmap checkpoints and apply to high-match roles."],
    }
