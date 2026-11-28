"""Legitimate external job data provider clients.

Integrates real job APIs only (never fabricates job listings):
- Adzuna API (when ADZUNA_APP_ID and ADZUNA_APP_KEY are configured)
- Remotive Public Remote Jobs API
- Arbeitnow Public Job Board API
- The Muse Public Jobs API
"""
from datetime import datetime, timezone
import html
import json
import re
from typing import Any, Dict, List, Optional, Tuple
import urllib.error
import urllib.parse
import urllib.request

from services.nlp_engine import extract_skills_from_text

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
MIN_YEARS_RE = re.compile(r"(\d+)\s*\+?\s*(?:to\s*\d+\s*)?(?:years?|yrs?)\s+(?:of\s+)?experience", re.IGNORECASE)
CGPA_REQ_RE = re.compile(r"(?:cgpa|gpa)\s*(?:of|>=|>|above|at least)?\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
DEGREE_REQ_RE = re.compile(
    r"\b(bachelor(?:'s)?|master(?:'s)?|b\.?tech|b\.?e\.?|b\.?s\.?|m\.?tech|m\.?s\.?|bca|mca|ph\.?d|computer science|engineering)\b",
    re.IGNORECASE,
)


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = TAG_RE.sub(" ", raw)
    text = html.unescape(text)
    return WS_RE.sub(" ", text).strip()


def _http_get_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "SkillScope-CareerCompanion/2.0 (Educational Career Platform)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def _infer_employment_and_level(title: str, description: str, raw_type: str = "", raw_level: str = "") -> Tuple[str, str]:
    combined = f"{title} {raw_type} {raw_level} {description[:500]}".lower()

    if "intern" in combined:
        emp_type = "internship"
    elif "part-time" in combined or "part_time" in combined or "part time" in combined:
        emp_type = "part_time"
    elif "contract" in combined or "freelance" in combined:
        emp_type = "contract"
    else:
        emp_type = "full_time"

    if "intern" in combined:
        exp_level = "fresher"
    elif any(k in combined for k in ("fresher", "fresh graduate", "new grad", "graduate trainee", "0-1 year", "0 - 1 year")):
        exp_level = "fresher"
    elif any(k in combined for k in ("entry level", "entry-level", "junior", "associate", "0-2 year")):
        exp_level = "entry"
    elif any(k in combined for k in ("senior", "staff", "principal", "lead", "5+ years", "7+ years")):
        exp_level = "senior"
    else:
        exp_level = "mid" if MIN_YEARS_RE.search(combined) else "entry"

    return emp_type, exp_level


def _extract_eligibility(description: str) -> Dict[str, Any]:
    years_matches = [int(y) for y in MIN_YEARS_RE.findall(description)]
    min_years = min(years_matches) if years_matches else 0
    cgpa_m = CGPA_REQ_RE.search(description)
    degrees = sorted(list({m.group(0).strip() for m in DEGREE_REQ_RE.finditer(description)}))
    return {
        "min_years_experience": min_years,
        "required_degrees": degrees[:5],
        "min_cgpa": cgpa_m.group(1) if cgpa_m else "",
    }


def _normalize_job(
    external_id: str,
    source: str,
    title: str,
    company: str,
    location: str,
    description: str,
    apply_url: str,
    published_at: str = "",
    deadline_at: str = "",
    salary_text: str = "",
    salary_min: Optional[float] = None,
    salary_max: Optional[float] = None,
    raw_type: str = "",
    raw_level: str = "",
    is_remote: Optional[bool] = None,
    category: str = "",
    extra_tags: Optional[List[str]] = None,
    raw_payload: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    if not title or not company or not apply_url:
        return None
    clean_desc = strip_html(description)
    if not clean_desc:
        clean_desc = title
    emp_type, exp_level = _infer_employment_and_level(title, clean_desc, raw_type, raw_level)
    remote_flag = bool(is_remote) if is_remote is not None else (
        "remote" in f"{title} {location}".lower()
    )
    tag_text = " ".join(extra_tags or [])
    req_skills = sorted(list(extract_skills_from_text(f"{title}\n{tag_text}\n{clean_desc}")))
    eligibility = _extract_eligibility(clean_desc)

    return {
        "external_id": str(external_id),
        "source": source,
        "title": title.strip(),
        "company": company.strip(),
        "location": (location or ("Remote" if remote_flag else "Not specified")).strip(),
        "salary_text": salary_text.strip(),
        "salary_min": salary_min,
        "salary_max": salary_max,
        "employment_type": emp_type,
        "experience_level": exp_level,
        "is_remote": remote_flag,
        "category": category.strip() or "Software & Technology",
        "description": clean_desc,
        "required_skills": req_skills,
        "eligibility_requirements": eligibility,
        "published_at": published_at,
        "deadline_at": deadline_at,
        "apply_url": apply_url.strip(),
        "raw_payload": raw_payload or {},
    }


def fetch_adzuna_jobs(
    app_id: str,
    app_key: str,
    country: str = "in",
    query: str = "software developer",
    location: str = "",
    limit: int = 25,
    timeout: int = 12,
) -> List[Dict[str, Any]]:
    if not app_id or not app_key:
        return []
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": min(max(limit, 5), 50),
        "what": query or "software developer",
        "content-type": "application/json",
    }
    if location:
        params["where"] = location
    url = f"https://api.adzuna.com/v1/api/jobs/{urllib.parse.quote(country)}/search/1?{urllib.parse.urlencode(params)}"
    data = _http_get_json(url, timeout=timeout)
    jobs: List[Dict[str, Any]] = []
    for item in data.get("results", []):
        s_min = item.get("salary_min")
        s_max = item.get("salary_max")
        salary_text = ""
        if s_min and s_max:
            salary_text = f"{int(s_min):,} - {int(s_max):,}"
        elif s_min:
            salary_text = f"From {int(s_min):,}"
        norm = _normalize_job(
            external_id=str(item.get("id", "")),
            source="Adzuna",
            title=item.get("title", ""),
            company=(item.get("company") or {}).get("display_name", ""),
            location=(item.get("location") or {}).get("display_name", ""),
            description=item.get("description", ""),
            apply_url=item.get("redirect_url", ""),
            published_at=item.get("created", ""),
            salary_text=salary_text,
            salary_min=s_min,
            salary_max=s_max,
            raw_type=f"{item.get('contract_type', '')} {item.get('contract_time', '')}",
            category=(item.get("category") or {}).get("label", ""),
            raw_payload={"id": item.get("id"), "category": item.get("category")},
        )
        if norm:
            jobs.append(norm)
    return jobs


def fetch_remotive_jobs(query: str = "", limit: int = 30, timeout: int = 12) -> List[Dict[str, Any]]:
    params = {"limit": min(max(limit, 10), 50)}
    if query:
        params["search"] = query
    url = f"https://remotive.com/api/remote-jobs?{urllib.parse.urlencode(params)}"
    data = _http_get_json(url, timeout=timeout)
    jobs: List[Dict[str, Any]] = []
    for item in data.get("jobs", [])[:limit]:
        norm = _normalize_job(
            external_id=str(item.get("id", "")),
            source="Remotive",
            title=item.get("title", ""),
            company=item.get("company_name", ""),
            location=item.get("candidate_required_location", "Remote"),
            description=item.get("description", ""),
            apply_url=item.get("url", ""),
            published_at=item.get("publication_date", ""),
            salary_text=item.get("salary", "") or "",
            raw_type=item.get("job_type", ""),
            is_remote=True,
            category=item.get("category", ""),
            extra_tags=item.get("tags") or [],
            raw_payload={"id": item.get("id"), "tags": item.get("tags")},
        )
        if norm:
            jobs.append(norm)
    return jobs


def fetch_arbeitnow_jobs(limit: int = 30, timeout: int = 12) -> List[Dict[str, Any]]:
    url = "https://www.arbeitnow.com/api/job-board-api"
    data = _http_get_json(url, timeout=timeout)
    jobs: List[Dict[str, Any]] = []
    for item in data.get("data", [])[:limit]:
        created_ts = item.get("created_at")
        pub_iso = ""
        if isinstance(created_ts, (int, float)):
            pub_iso = datetime.fromtimestamp(created_ts, tz=timezone.utc).isoformat()
        elif isinstance(created_ts, str):
            pub_iso = created_ts
        norm = _normalize_job(
            external_id=str(item.get("slug", "")),
            source="Arbeitnow",
            title=item.get("title", ""),
            company=item.get("company_name", ""),
            location=item.get("location", ""),
            description=item.get("description", ""),
            apply_url=item.get("url", ""),
            published_at=pub_iso,
            raw_type=" ".join(item.get("job_types") or []),
            is_remote=bool(item.get("remote")),
            category=", ".join((item.get("tags") or [])[:2]) or "Engineering & Tech",
            extra_tags=item.get("tags") or [],
            raw_payload={"slug": item.get("slug"), "tags": item.get("tags")},
        )
        if norm:
            jobs.append(norm)
    return jobs


def fetch_themuse_jobs(api_key: str = "", category: str = "Software Engineering", limit: int = 20, timeout: int = 12) -> List[Dict[str, Any]]:
    params: Dict[str, Any] = {"page": 1}
    if category:
        params["category"] = category
    if api_key:
        params["api_key"] = api_key
    url = f"https://www.themuse.com/api/public/jobs?{urllib.parse.urlencode(params)}"
    data = _http_get_json(url, timeout=timeout)
    jobs: List[Dict[str, Any]] = []
    for item in data.get("results", [])[:limit]:
        locs = ", ".join(loc.get("name", "") for loc in (item.get("locations") or []) if loc.get("name"))
        levels = ", ".join(lvl.get("name", "") for lvl in (item.get("levels") or []) if lvl.get("name"))
        cats = ", ".join(c.get("name", "") for c in (item.get("categories") or []) if c.get("name"))
        norm = _normalize_job(
            external_id=str(item.get("id", "")),
            source="The Muse",
            title=item.get("name", ""),
            company=(item.get("company") or {}).get("name", ""),
            location=locs,
            description=item.get("contents", ""),
            apply_url=(item.get("refs") or {}).get("landing_page", ""),
            published_at=item.get("publication_date", ""),
            raw_level=levels,
            category=cats,
            raw_payload={"id": item.get("id"), "levels": levels},
        )
        if norm:
            jobs.append(norm)
    return jobs


def fetch_live_jobs(
    cfg: Dict[str, Any],
    query: str = "",
    location: str = "",
    limit_per_provider: int = 25,
) -> Dict[str, Any]:
    """Fetch real jobs from all active legitimate providers, returning jobs and honest provider statuses."""
    all_jobs: List[Dict[str, Any]] = []
    provider_status: List[Dict[str, Any]] = []
    timeout = int(cfg.get("JOB_FETCH_TIMEOUT_SECONDS", 12))

    # 1. Adzuna (if credentials configured)
    if cfg.get("ADZUNA_APP_ID") and cfg.get("ADZUNA_APP_KEY"):
        try:
            adzuna_jobs = fetch_adzuna_jobs(
                cfg["ADZUNA_APP_ID"],
                cfg["ADZUNA_APP_KEY"],
                country=cfg.get("ADZUNA_COUNTRY", "in"),
                query=query or "software developer",
                location=location,
                limit=limit_per_provider,
                timeout=timeout,
            )
            all_jobs.extend(adzuna_jobs)
            provider_status.append({"provider": "Adzuna", "status": "ok", "count": len(adzuna_jobs)})
        except Exception as exc:
            provider_status.append({"provider": "Adzuna", "status": "error", "error": str(exc), "count": 0})
    else:
        provider_status.append(
            {
                "provider": "Adzuna",
                "status": "unconfigured",
                "message": "Set ADZUNA_APP_ID and ADZUNA_APP_KEY in backend/.env to enable Adzuna listings.",
                "count": 0,
            }
        )

    # 2. Remotive (free public API)
    try:
        remotive_jobs = fetch_remotive_jobs(query=query, limit=limit_per_provider, timeout=timeout)
        all_jobs.extend(remotive_jobs)
        provider_status.append({"provider": "Remotive", "status": "ok", "count": len(remotive_jobs)})
    except Exception as exc:
        provider_status.append({"provider": "Remotive", "status": "error", "error": str(exc), "count": 0})

    # 3. Arbeitnow (free public API)
    try:
        arbeitnow_jobs = fetch_arbeitnow_jobs(limit=limit_per_provider, timeout=timeout)
        all_jobs.extend(arbeitnow_jobs)
        provider_status.append({"provider": "Arbeitnow", "status": "ok", "count": len(arbeitnow_jobs)})
    except Exception as exc:
        provider_status.append({"provider": "Arbeitnow", "status": "error", "error": str(exc), "count": 0})

    # 4. The Muse (public API, optional key)
    try:
        muse_jobs = fetch_themuse_jobs(
            api_key=cfg.get("THEMUSE_API_KEY", ""),
            limit=min(limit_per_provider, 20),
            timeout=timeout,
        )
        all_jobs.extend(muse_jobs)
        provider_status.append({"provider": "The Muse", "status": "ok", "count": len(muse_jobs)})
    except Exception as exc:
        provider_status.append({"provider": "The Muse", "status": "error", "error": str(exc), "count": 0})

    return {"jobs": all_jobs, "provider_status": provider_status}
