"""Structured resume section extraction, ATS audit, and holistic resume scoring."""
import re
from typing import Any, Dict, List, Optional

import numpy as np

from services.nlp_engine import (
    SKILL_TAXONOMY,
    analyze_resume_and_job,
    extract_skills_from_text,
)

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{3,5}\)?[\s\-.]?)?\d{3,5}[\s\-.]?\d{4}")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[a-zA-Z0-9\-_]+", re.IGNORECASE)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[a-zA-Z0-9\-_]+", re.IGNORECASE)
CGPA_RE = re.compile(r"(?:cgpa|gpa)\s*[:\-]?\s*(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?)", re.IGNORECASE)
YEARS_EXP_RE = re.compile(r"(\d+)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)?", re.IGNORECASE)

SECTION_HEADERS = {
    "education": re.compile(r"^(?:education|academic background|academics|qualifications)\b", re.IGNORECASE),
    "skills": re.compile(r"^(?:skills|technical skills|core competencies|technologies|tech stack)\b", re.IGNORECASE),
    "projects": re.compile(r"^(?:projects|academic projects|personal projects|key projects)\b", re.IGNORECASE),
    "experience": re.compile(r"^(?:experience|work experience|professional experience|employment|career history)\b", re.IGNORECASE),
    "internships": re.compile(r"^(?:internships|internship experience|industrial training)\b", re.IGNORECASE),
    "certifications": re.compile(r"^(?:certifications|certificates|licenses|courses|achievements)\b", re.IGNORECASE),
    "summary": re.compile(r"^(?:summary|profile|objective|career objective|about me)\b", re.IGNORECASE),
}

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "architected", "engineered",
    "optimized", "improved", "reduced", "increased", "automated", "deployed",
    "led", "managed", "created", "launched", "integrated", "tested", "researched",
    "analyzed", "delivered", "collaborated", "migrated", "refactored",
}

ROLE_BASELINE_SKILLS: Dict[str, List[str]] = {
    "software engineer": ["Python", "JavaScript", "SQL", "Git", "REST API", "Unit Testing", "Docker", "System Design"],
    "backend developer": ["Python", "SQL", "PostgreSQL", "REST API", "Docker", "Git", "Redis", "Unit Testing"],
    "frontend developer": ["JavaScript", "TypeScript", "React", "Next.js", "HTML", "CSS", "Tailwind CSS", "Git"],
    "full stack developer": ["JavaScript", "TypeScript", "React", "Node.js", "SQL", "PostgreSQL", "Docker", "Git", "REST API"],
    "data analyst": ["Python", "SQL", "Pandas", "NumPy", "Communication", "Problem Solving"],
    "machine learning": ["Python", "Machine Learning", "Scikit-learn", "Pandas", "NumPy", "PyTorch", "SQL", "Git"],
    "devops": ["Linux", "Docker", "Kubernetes", "AWS", "CI/CD", "Git", "Python"],
}


def _split_sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        clean_header = line.rstrip(":").strip()
        matched_section = None
        if len(clean_header.split()) <= 4:
            for sec_name, pat in SECTION_HEADERS.items():
                if pat.match(clean_header):
                    matched_section = sec_name
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return sections


def _guess_name(lines: List[str], email: str) -> str:
    for line in lines[:5]:
        cleaned = re.sub(r"[|•·].*$", "", line).strip()
        if not cleaned or "@" in cleaned or "http" in cleaned.lower():
            continue
        if re.search(r"\d{4,}", cleaned):
            continue
        words = cleaned.split()
        if 1 < len(words) <= 4 and all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
            return cleaned
    if email:
        local = email.split("@")[0].replace(".", " ").replace("_", " ").strip()
        return " ".join(p.capitalize() for p in local.split()[:3])
    return ""


def _extract_degree_info(education_lines: List[str], full_text: str) -> Dict[str, str]:
    joined = " ".join(education_lines) if education_lines else full_text
    degree = ""
    for pat in (
        r"\b(B\.?Tech|B\.?E\.?|B\.?Sc|B\.?S\.?|BCA|M\.?Tech|M\.?Sc|M\.?S\.?|MCA|MBA|Ph\.?D|Bachelor(?:'s)?(?:\s+of\s+[A-Za-z\s]+)?|Master(?:'s)?(?:\s+of\s+[A-Za-z\s]+)?)\b",
    ):
        m = re.search(pat, joined, re.IGNORECASE)
        if m:
            degree = m.group(0).strip()
            break

    cgpa_match = CGPA_RE.search(joined) or CGPA_RE.search(full_text)
    cgpa = cgpa_match.group(1).strip() if cgpa_match else ""

    grad_year = ""
    years = re.findall(r"\b(20\d{2})\b", joined)
    if years:
        grad_year = years[-1]

    return {"degree": degree, "cgpa": cgpa, "graduation_year": grad_year}


def extract_structured_resume(text: str) -> Dict[str, Any]:
    """Extract contact info, education, skills, projects, experience, internships, certifications."""
    sections = _split_sections(text)
    email_m = EMAIL_RE.search(text)
    phone_m = PHONE_RE.search(text)
    linkedin_m = LINKEDIN_RE.search(text)
    github_m = GITHUB_RE.search(text)

    email = email_m.group(0) if email_m else ""
    phone = phone_m.group(0).strip() if phone_m else ""
    name = _guess_name(sections.get("header", []) or text.splitlines()[:5], email)

    education = sections.get("education", [])[:8]
    if not education:
        for line in text.splitlines():
            if re.search(r"\b(university|college|institute|b\.?tech|bachelor|master|b\.?s|m\.?s|bca|mca)\b", line, re.IGNORECASE):
                education.append(line.strip())
                if len(education) >= 4:
                    break

    projects = sections.get("projects", [])[:12]
    experience = sections.get("experience", [])[:12]
    internships = sections.get("internships", [])[:10]
    if not internships:
        for line in experience or text.splitlines():
            if re.search(r"\bintern(ship)?\b", line, re.IGNORECASE):
                internships.append(line.strip())

    certifications = sections.get("certifications", [])[:10]
    skills = sorted(list(extract_skills_from_text(text)))

    skills_by_category: Dict[str, List[str]] = {}
    for s in skills:
        cat = SKILL_TAXONOMY.get(s, {}).get("category", "Other")
        skills_by_category.setdefault(cat, []).append(s)

    degree_info = _extract_degree_info(education, text)

    years_found = [int(y) for y in YEARS_EXP_RE.findall(text)]
    estimated_years = max(years_found) if years_found else (1 if experience else 0)

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "linkedin": linkedin_m.group(0) if linkedin_m else "",
        "github": github_m.group(0) if github_m else "",
        "education": education,
        "degree": degree_info["degree"],
        "cgpa": degree_info["cgpa"],
        "graduation_year": degree_info["graduation_year"],
        "skills": skills,
        "skills_by_category": skills_by_category,
        "projects": projects,
        "experience": experience,
        "internships": internships,
        "certifications": certifications,
        "estimated_years_experience": estimated_years,
    }


def evaluate_resume_quality(
    text: str,
    structured: Dict[str, Any],
    word_count: int,
    target_role: str = "",
) -> Dict[str, Any]:
    """Compute holistic resume score, strong points, missing skills, suggestions, and ATS recommendations."""
    score = 0.0
    strong_points: List[str] = []
    suggestions: List[str] = []
    ats_recommendations: List[str] = []

    # 1. Contact info (15 pts)
    contact_pts = 0
    if structured["email"]:
        contact_pts += 6
    else:
        ats_recommendations.append("Include a professional email address in plain text (avoid placing contact info inside headers/images).")
    if structured["phone"]:
        contact_pts += 4
    else:
        ats_recommendations.append("Add a reachable phone number for recruiter callbacks.")
    if structured["github"] or structured["linkedin"]:
        contact_pts += 5
        strong_points.append("Includes professional online profile links (GitHub/LinkedIn) for recruiter verification.")
    else:
        suggestions.append("Add clickable GitHub and LinkedIn URLs so hiring managers can inspect your projects.")
    score += contact_pts

    # 2. Core Sections (30 pts)
    if structured["education"]:
        score += 10
        strong_points.append("Clear academic background detected.")
    else:
        ats_recommendations.append("Add an explicit 'Education' section with degree, institution, and graduation year.")

    if structured["projects"] or structured["experience"] or structured["internships"]:
        score += 15
        if structured["projects"]:
            strong_points.append(f"Highlights hands-on project work ({len(structured['projects'])} lines extracted).")
        if structured["internships"]:
            strong_points.append("Demonstrates practical industry exposure through internship experience.")
    else:
        suggestions.append("Add dedicated 'Projects' or 'Experience' sections detailing technical deliverables and outcomes.")
        ats_recommendations.append("Use standard section headings like 'Experience', 'Projects', 'Education', and 'Skills' for reliable ATS parsing.")

    if structured["certifications"]:
        score += 5
        strong_points.append("Includes relevant certifications or continuous learning credentials.")

    # 3. Skills breadth (25 pts)
    num_skills = len(structured["skills"])
    skills_pts = min(25.0, num_skills * 2.5)
    score += skills_pts
    if num_skills >= 8:
        strong_points.append(f"Strong technical skill coverage with {num_skills} recognized industry skills.")
    elif num_skills < 5:
        suggestions.append("Expand your 'Technical Skills' section with specific languages, frameworks, databases, and tools you have used.")
        ats_recommendations.append("Include exact industry keywords (e.g., 'PostgreSQL', 'REST API', 'Docker') rather than vague terms.")

    # 4. Impact & Action Verbs (20 pts)
    lower_words = set(re.findall(r"[a-zA-Z]+", text.lower()))
    verb_hits = len(ACTION_VERBS.intersection(lower_words))
    metrics_hits = len(re.findall(r"\b\d+(?:\.\d+)?%|\b\d+x\b|\b\d{2,}\+?\s*(?:users|requests|ms|records|clients)\b", text, re.IGNORECASE))
    impact_pts = min(10.0, verb_hits * 1.5) + min(10.0, metrics_hits * 3.5)
    score += impact_pts

    if metrics_hits >= 2:
        strong_points.append("Uses quantifiable metrics and measurable impact statements.")
    else:
        suggestions.append("Quantify your project and work outcomes using numbers (e.g., 'reduced API latency by 35%', 'served 500+ users').")
        ats_recommendations.append("Start bullet points with strong action verbs (Built, Implemented, Optimized) paired with measurable results.")

    # 5. Word count / ATS formatting (10 pts)
    if 220 <= word_count <= 950:
        score += 10
    elif word_count < 220:
        score += 4
        suggestions.append("Your resume is brief; elaborate on technical architecture, tools used, and your individual contributions.")
        ats_recommendations.append("Aim for 300–700 words on a single-page student/fresher resume so ATS keyword matching has sufficient context.")
    else:
        score += 6
        ats_recommendations.append("Keep resume concise (1–2 pages) and avoid multi-column tables or graphics that confuse ATS parsers.")

    if not ats_recommendations:
        ats_recommendations.append("Resume structure is ATS-friendly with clear sections, readable text, and identifiable contact details.")

    # Missing skills relative to target role or student's preferred role baseline
    role_key = target_role.strip().lower()
    baseline: List[str] = []
    for k, skills_list in ROLE_BASELINE_SKILLS.items():
        if k in role_key:
            baseline = skills_list
            break
    if not baseline:
        baseline = ROLE_BASELINE_SKILLS["full stack developer"]

    present_set = set(structured["skills"])
    missing_skills = [s for s in baseline if s not in present_set]

    return {
        "resume_score": round(float(np.clip(score, 0.0, 100.0)), 1),
        "strong_points": strong_points,
        "missing_skills": missing_skills,
        "improvement_suggestions": suggestions,
        "ats_recommendations": ats_recommendations,
    }


def analyze_standalone_resume(
    raw_text: str,
    filename: str,
    file_type: str,
    pages: Optional[int],
    word_count: int,
    target_role: str = "",
    jd_text: str = "",
    company: str = "",
) -> Dict[str, Any]:
    """Perform full structured resume extraction + quality/ATS audit (+ optional JD comparison)."""
    structured = extract_structured_resume(raw_text)
    quality = evaluate_resume_quality(raw_text, structured, word_count, target_role=target_role)

    jd_analysis = None
    if jd_text and len(jd_text.strip()) >= 30:
        jd_analysis = analyze_resume_and_job(
            resume_text=raw_text,
            jd_text=jd_text.strip(),
            job_title=target_role.strip() or "Target Role",
            company=company.strip(),
            resume_filename=filename,
        )
        # Override missing skills with JD-specific missing skills if JD provided
        quality["missing_skills"] = jd_analysis["missing_skills"]
        jd_analysis["resume_score"] = quality["resume_score"]
        jd_analysis["ats_recommendations"] = quality["ats_recommendations"]
        jd_analysis["extracted_sections"] = structured

    resume_record = {
        "filename": filename,
        "file_type": file_type,
        "pages": pages,
        "word_count": word_count,
        "raw_text": raw_text,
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
        "missing_skills": quality["missing_skills"],
        "improvement_suggestions": quality["improvement_suggestions"],
        "ats_recommendations": quality["ats_recommendations"],
    }
    return {
        "resume": resume_record,
        "structured": structured,
        "quality": quality,
        "jd_analysis": jd_analysis,
    }
