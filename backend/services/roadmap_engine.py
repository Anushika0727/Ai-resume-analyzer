"""Personalized 4-, 8-, or 12-week preparation roadmap generator."""
from typing import Any, Dict, List, Optional
import uuid

from services.nlp_engine import SKILL_TAXONOMY, build_personalized_roadmap, extract_skills_from_text

VALID_DURATIONS = (4, 8, 12)


def _choose_duration(missing_count: int, requested: Optional[int] = None) -> int:
    if requested in VALID_DURATIONS:
        return int(requested)
    if missing_count <= 3:
        return 4
    if missing_count <= 6:
        return 8
    return 12


def _skill_practice_questions(skill: str, topics: List[str]) -> List[str]:
    base_topic = topics[0] if topics else skill
    return [
        f"Explain the core principles of {skill} and when to choose it over alternatives.",
        f"Implement a small working example demonstrating {base_topic} in {skill}.",
        f"Debug and optimize a common performance or edge-case pitfall in {skill}.",
    ]


def _build_mini_projects(job_title: str, missing_skills: List[str], possessed_skills: List[str]) -> List[Dict[str, Any]]:
    core_missing = missing_skills[:3]
    core_known = possessed_skills[:3]
    stack = core_missing + core_known[:2]
    projects = [
        {
            "title": f"{job_title} Core Feature Prototype",
            "skills_covered": stack[:4] or ["Git", "REST API"],
            "description": (
                f"Build a focused functional module tailored for {job_title} integrating "
                f"{', '.join(core_missing[:2]) if core_missing else 'clean modular architecture'} "
                f"with automated tests and a clear README."
            ),
            "deliverables": ["Working source repository on GitHub", "Unit/integration tests", "Architecture notes in README"],
        },
        {
            "title": f"End-to-End Capstone for {job_title}",
            "skills_covered": (core_missing[1:4] + core_known[:2]) or ["System Design", "Unit Testing"],
            "description": (
                "Design, test, and deploy a portfolio-ready mini-application demonstrating production error handling, "
                "documentation, and measurable performance benchmarks."
            ),
            "deliverables": ["Deployed or containerized demo", "Benchmark/test summary", "2-minute walkthrough script"],
        },
    ]
    return projects


def _build_interview_prep(job_title: str, possessed: List[str], missing: List[str]) -> Dict[str, Any]:
    focus_skills = (missing[:3] + possessed[:3])[:5]
    return {
        "technical": [
            f"Deep-dive questions on {', '.join(focus_skills[:3]) or 'core data structures & algorithms'}.",
            f"Walk through architecture trade-offs for a recent project relevant to {job_title}.",
            "Solve 2 timed coding/debugging problems explaining time and space complexity.",
            "Review database querying, API design, error handling, and testing strategies.",
        ],
        "hr": [
            "Prepare 4 STAR-method stories (ownership, conflict resolution, failure/learning, tight deadline).",
            f"Articulate why you are targeting {job_title} and how your projects transfer to the team's goals.",
            "Prepare 3 thoughtful questions for the interviewer about engineering workflow and mentorship.",
        ],
        "aptitude": [
            "Quantitative reasoning: ratios, percentages, probability, and time-speed-work drills.",
            "Logical & analytical puzzles: pattern recognition, syllogisms, and data interpretation.",
            "Verbal comprehension: concise technical writing and scenario-based judgment questions.",
        ],
        "final_application": [
            f"Tailor resume summary and project bullets to highlight {', '.join(focus_skills[:4]) or 'role keywords'}.",
            "Verify GitHub repositories have setup instructions, screenshots, and clean commit history.",
            "Complete 1 timed full-length mock interview (technical + HR) before submitting.",
        ],
    }


def generate_personalized_roadmap(
    job_title: str,
    jd_text: str,
    student_skills: List[str],
    company: str = "",
    duration_weeks: Optional[int] = None,
    job_id: Optional[str] = None,
    resume_id: Optional[str] = None,
    analysis_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate a structured 4-, 8-, or 12-week preparation roadmap with tasks, tests, and interview prep."""
    jd_skills = extract_skills_from_text(f"{job_title}\n{jd_text}")
    student_set = set(student_skills)
    possessed_skills = sorted(list(student_set.intersection(jd_skills)))
    missing_skills = sorted(list(jd_skills.difference(student_set)))

    prioritized_modules = build_personalized_roadmap(missing_skills, jd_text)
    weeks_count = _choose_duration(len(missing_skills), duration_weeks)
    mini_projects = _build_mini_projects(job_title, missing_skills, possessed_skills)
    interview_prep = _build_interview_prep(job_title, possessed_skills, missing_skills)

    # Ensure we always have study themes even if missing_skills is empty (focus on mastery & depth)
    study_items = list(prioritized_modules)
    if not study_items:
        fallback_skills = possessed_skills[:3] or ["System Design", "Unit Testing", "Communication"]
        for sk in fallback_skills:
            info = SKILL_TAXONOMY.get(sk, {})
            study_items.append(
                {
                    "skill": sk,
                    "priority": "medium",
                    "why": info.get("why", f"Strengthen production mastery in {sk} for {job_title}."),
                    "topics": info.get("topics", [f"Advanced {sk} patterns", f"Production debugging in {sk}"]),
                    "resources": info.get("resources", [{"title": f"{sk} Official Documentation", "provider": "Docs"}]),
                    "duration": "1–2 weeks",
                }
            )

    tasks: List[Dict[str, Any]] = []
    sort_order = 0

    # Distribute skill modules across weeks 1..(weeks_count - 1), reserving final week for interview & application polish
    learning_weeks = max(1, weeks_count - 1)
    for wk in range(1, weeks_count + 1):
        is_final_week = wk == weeks_count
        if is_final_week:
            week_obj = f"Week {wk}: Technical/HR Interview Readiness, Aptitude Drills & Final Application Submission"
            final_plan = [
                (
                    1,
                    "interview_tech",
                    "Technical",
                    f"Technical interview simulation for {job_title}",
                    "Review core architecture, system design, and live coding concepts tailored to this job description.",
                    interview_prep["technical"],
                    [],
                    ["Design and explain the data flow of your primary portfolio project under a 15-minute timebox."],
                ),
                (
                    2,
                    "interview_hr",
                    "HR & Behavioral",
                    "HR & behavioral STAR story preparation",
                    "Draft and rehearse concise STAR responses covering teamwork, conflict resolution, and ownership.",
                    interview_prep["hr"],
                    [],
                    ["Tell me about a challenging bug or deadline and how you resolved it."],
                ),
                (
                    3,
                    "aptitude",
                    "Aptitude",
                    "Timed quantitative & logical aptitude practice",
                    "Complete timed quantitative, logical reasoning, and debugging comprehension sets.",
                    interview_prep["aptitude"],
                    [],
                    ["Solve 20 quantitative and logical reasoning problems in 25 minutes."],
                ),
                (
                    4,
                    "application_prep",
                    "Application",
                    f"Tailor resume & portfolio for {company or job_title}",
                    "Align resume bullet points with required keywords, verify GitHub links, and finalize cover notes.",
                    interview_prep["final_application"],
                    [],
                    [],
                ),
                (
                    5,
                    "weekly_test",
                    "Final Assessment",
                    f"Week {wk} Final Readiness Check & Mock Assessment",
                    "Complete an end-to-end timed self-assessment before clicking Apply Now.",
                    ["Full technical + HR + aptitude readiness verification"],
                    [],
                    [
                        f"Can you articulate how your projects satisfy the core requirements of {job_title}?",
                        "Are all high-priority missing skill assignments completed?",
                    ],
                ),
            ]
            for day_num, ttype, sname, title, desc, topics, resources, p_qs in final_plan:
                tasks.append(
                    {
                        "id": uuid.uuid4().hex,
                        "week_number": wk,
                        "week_objective": week_obj,
                        "day_number": day_num,
                        "task_type": ttype,
                        "skill_name": sname,
                        "title": title,
                        "description": desc,
                        "topics": topics,
                        "resources": resources,
                        "practice_questions": p_qs,
                        "is_completed": False,
                        "sort_order": sort_order,
                    }
                )
                sort_order += 1
        else:
            mod = study_items[(wk - 1) % len(study_items)]
            skill = mod["skill"]
            topics = mod.get("topics") or [f"Core {skill} fundamentals"]
            resources = mod.get("resources") or []
            p_questions = _skill_practice_questions(skill, topics)
            week_obj = f"Week {wk}: Master {skill} ({mod['priority'].upper()} priority) & Apply in Practice"

            # Day 1: Concept study
            tasks.append(
                {
                    "id": uuid.uuid4().hex,
                    "week_number": wk,
                    "week_objective": week_obj,
                    "day_number": 1,
                    "task_type": "study",
                    "skill_name": skill,
                    "title": f"Study {skill} core concepts & architecture",
                    "description": mod.get("why", f"Build solid theoretical and practical foundations in {skill}."),
                    "topics": topics[:2],
                    "resources": resources,
                    "practice_questions": p_questions[:1],
                    "is_completed": False,
                    "sort_order": sort_order,
                }
            )
            sort_order += 1

            # Day 2: Deep dive + practice exercises
            tasks.append(
                {
                    "id": uuid.uuid4().hex,
                    "week_number": wk,
                    "week_objective": week_obj,
                    "day_number": 2,
                    "task_type": "practice",
                    "skill_name": skill,
                    "title": f"Hands-on practice exercises in {skill}",
                    "description": f"Work through guided exercises covering {', '.join(topics[1:3] or topics[:1])}.",
                    "topics": topics[1:] or topics,
                    "resources": resources,
                    "practice_questions": p_questions,
                    "is_completed": False,
                    "sort_order": sort_order,
                }
            )
            sort_order += 1

            # Day 3: Practical assignment / Mini-project milestone
            if wk % 2 == 0 or wk == learning_weeks:
                proj = mini_projects[0] if wk <= learning_weeks // 2 + 1 else mini_projects[-1]
                tasks.append(
                    {
                        "id": uuid.uuid4().hex,
                        "week_number": wk,
                        "week_objective": week_obj,
                        "day_number": 3,
                        "task_type": "mini_project",
                        "skill_name": skill,
                        "title": f"Mini-project milestone: {proj['title']}",
                        "description": proj["description"],
                        "topics": proj["deliverables"],
                        "resources": resources[:1],
                        "practice_questions": [f"Document how {skill} is used inside {proj['title']}."],
                        "is_completed": False,
                        "sort_order": sort_order,
                    }
                )
            else:
                tasks.append(
                    {
                        "id": uuid.uuid4().hex,
                        "week_number": wk,
                        "week_objective": week_obj,
                        "day_number": 3,
                        "task_type": "assignment",
                        "skill_name": skill,
                        "title": f"Practical assignment: Build a {skill} component",
                        "description": f"Create a tested, documented code sample applying {skill} to a real-world {job_title} scenario.",
                        "topics": topics,
                        "resources": resources[:1],
                        "practice_questions": p_questions[1:2],
                        "is_completed": False,
                        "sort_order": sort_order,
                    }
                )
            sort_order += 1

            # Day 4: Technical / Aptitude drill
            tasks.append(
                {
                    "id": uuid.uuid4().hex,
                    "week_number": wk,
                    "week_objective": week_obj,
                    "day_number": 4,
                    "task_type": "interview_tech" if wk % 2 == 1 else "aptitude",
                    "skill_name": skill,
                    "title": (
                        f"Technical interview Q&A on {skill}"
                        if wk % 2 == 1
                        else f"Aptitude & problem-solving drill (Week {wk})"
                    ),
                    "description": (
                        f"Practice explaining {skill} trade-offs aloud and answering scenario questions."
                        if wk % 2 == 1
                        else "Complete 15 timed logical reasoning and algorithmic problem-solving questions."
                    ),
                    "topics": p_questions if wk % 2 == 1 else interview_prep["aptitude"][:2],
                    "resources": [],
                    "practice_questions": p_questions,
                    "is_completed": False,
                    "sort_order": sort_order,
                }
            )
            sort_order += 1

            # Day 5: Weekly test
            tasks.append(
                {
                    "id": uuid.uuid4().hex,
                    "week_number": wk,
                    "week_objective": week_obj,
                    "day_number": 5,
                    "task_type": "weekly_test",
                    "skill_name": skill,
                    "title": f"Week {wk} Checkpoint Test: {skill}",
                    "description": f"Self-test mastery of Week {wk} objectives without referencing notes.",
                    "topics": topics,
                    "resources": [],
                    "practice_questions": p_questions,
                    "is_completed": False,
                    "sort_order": sort_order,
                }
            )
            sort_order += 1

    return {
        "roadmap": {
            "resume_id": resume_id,
            "job_id": job_id,
            "analysis_id": analysis_id,
            "job_title": job_title,
            "company": company,
            "duration_weeks": weeks_count,
            "possessed_skills": possessed_skills,
            "missing_skills": missing_skills,
            "skill_priorities": [
                {
                    "skill": m["skill"],
                    "priority": m["priority"],
                    "duration": m["duration"],
                    "why": m["why"],
                    "topics": m["topics"],
                    "resources": m["resources"],
                }
                for m in prioritized_modules
            ],
            "interview_prep": interview_prep,
            "mini_projects": mini_projects,
        },
        "tasks": tasks,
    }
