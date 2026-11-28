"""Database persistence layer for SkillScope AI Career Companion.

Supports SQLite out of the box and PostgreSQL via DATABASE_URL in production.
Includes schema migrations, per-user isolation queries, and JSON serialization.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
from typing import Any, Dict, Iterator, List, Optional
import uuid


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_loads(val: Any, default: Any) -> Any:
    if val is None:
        return default
    if isinstance(val, (list, dict)):
        return val
    if isinstance(val, str):
        try:
            return json.loads(val)
        except Exception:
            return default
    return default


class _PGCursorProxy:
    """Wraps a psycopg2 RealDictCursor to accept SQLite-style '?' placeholders."""

    def __init__(self, cur):
        self._cur = cur

    def execute(self, sql: str, params: Any = None):
        pg_sql = sql.replace("?", "%s")
        # Convert named parameters :name -> %(name)s if dict is passed
        if isinstance(params, dict):
            pg_sql = re.sub(r":([a-zA-Z_][a-zA-Z0-9_]*)", r"%(\1)s", pg_sql)
        if params is None:
            self._cur.execute(pg_sql)
        else:
            self._cur.execute(pg_sql, params)
        return self

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount


class _PGConnectionProxy:
    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql: str, params: Any = None):
        cur = _PGCursorProxy(self._conn.cursor())
        return cur.execute(sql, params)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


class Database:
    def __init__(self, db_path: Path, database_url: str = ""):
        self.db_path = Path(db_path)
        self.database_url = (database_url or "").strip()
        self.is_postgres = self.database_url.startswith("postgres://") or self.database_url.startswith("postgresql://")
        self.init_db()

    @contextmanager
    def _connect(self) -> Iterator[Any]:
        if self.is_postgres:
            import psycopg2
            from psycopg2.extras import RealDictCursor

            dsn = self.database_url
            if dsn.startswith("postgres://"):
                dsn = "postgresql://" + dsn[len("postgres://"):]
            raw_conn = psycopg2.connect(dsn, cursor_factory=RealDictCursor)
            conn = _PGConnectionProxy(raw_conn)
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        else:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _existing_columns(self, conn: Any, table: str) -> set[str]:
        if self.is_postgres:
            rows = conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name = ?",
                (table,),
            ).fetchall()
            return {r["column_name"] for r in rows}
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
        return {r["name"] for r in rows}

    def init_db(self) -> None:
        """Create tables, run idempotent migrations, and seed reference skills."""
        with self._connect() as conn:
            # 1. Migration tracker
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
                """
            )

            # 2. Users & Auth tables
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users (email)")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    token_jti TEXT NOT NULL UNIQUE,
                    expires_at TEXT NOT NULL,
                    revoked INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_jti ON user_sessions (token_jti)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions (user_id)")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS password_reset_tokens (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    token_hash TEXT NOT NULL UNIQUE,
                    expires_at TEXT NOT NULL,
                    used_at TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_reset_hash ON password_reset_tokens (token_hash)")

            # 3. Student Profiles
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS student_profiles (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL DEFAULT '',
                    email TEXT NOT NULL DEFAULT '',
                    phone TEXT DEFAULT '',
                    education TEXT DEFAULT '',
                    degree TEXT DEFAULT '',
                    specialization TEXT DEFAULT '',
                    graduation_year TEXT DEFAULT '',
                    cgpa TEXT DEFAULT '',
                    technical_skills TEXT NOT NULL DEFAULT '[]',
                    soft_skills TEXT NOT NULL DEFAULT '[]',
                    projects TEXT NOT NULL DEFAULT '[]',
                    internships TEXT NOT NULL DEFAULT '[]',
                    certifications TEXT NOT NULL DEFAULT '[]',
                    preferred_roles TEXT NOT NULL DEFAULT '[]',
                    preferred_locations TEXT NOT NULL DEFAULT '[]',
                    preferred_salary TEXT DEFAULT '',
                    experience_level TEXT DEFAULT 'fresher',
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_profiles_user ON student_profiles (user_id)")

            # 4. Resumes (standalone & extracted structured profile)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS resumes (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    file_type TEXT NOT NULL DEFAULT 'pdf',
                    pages INTEGER,
                    word_count INTEGER NOT NULL DEFAULT 0,
                    raw_text TEXT NOT NULL,
                    extracted_name TEXT DEFAULT '',
                    extracted_email TEXT DEFAULT '',
                    extracted_phone TEXT DEFAULT '',
                    extracted_education TEXT NOT NULL DEFAULT '[]',
                    extracted_skills TEXT NOT NULL DEFAULT '[]',
                    extracted_projects TEXT NOT NULL DEFAULT '[]',
                    extracted_experience TEXT NOT NULL DEFAULT '[]',
                    extracted_internships TEXT NOT NULL DEFAULT '[]',
                    extracted_certifications TEXT NOT NULL DEFAULT '[]',
                    resume_score REAL NOT NULL DEFAULT 0.0,
                    strong_points TEXT NOT NULL DEFAULT '[]',
                    missing_skills TEXT NOT NULL DEFAULT '[]',
                    improvement_suggestions TEXT NOT NULL DEFAULT '[]',
                    ats_recommendations TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_resumes_user_created ON resumes (user_id, created_at DESC)")

            # 5. Existing analyses table (preserved + migrated with user_id, resume_id, etc.)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    job_title TEXT NOT NULL,
                    company TEXT DEFAULT '',
                    resume_filename TEXT NOT NULL,
                    resume_summary TEXT DEFAULT '',
                    job_description TEXT NOT NULL,
                    similarity_score REAL NOT NULL,
                    skill_match_score REAL NOT NULL,
                    overall_score REAL NOT NULL,
                    matching_skills TEXT NOT NULL,
                    missing_skills TEXT NOT NULL,
                    additional_skills TEXT NOT NULL,
                    skills_by_category TEXT NOT NULL,
                    strengths TEXT NOT NULL,
                    suggestions TEXT NOT NULL,
                    experience_indicators TEXT NOT NULL,
                    important_missing TEXT NOT NULL,
                    roadmap TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            cols = self._existing_columns(conn, "analyses")
            for col_name, col_def in (
                ("user_id", "TEXT"),
                ("resume_id", "TEXT"),
                ("ats_recommendations", "TEXT DEFAULT '[]'"),
                ("extracted_sections", "TEXT DEFAULT '{}'"),
                ("resume_score", "REAL DEFAULT 0.0"),
            ):
                if col_name not in cols:
                    conn.execute(f"ALTER TABLE analyses ADD COLUMN {col_name} {col_def}")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_analyses_created_at ON analyses (created_at DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_analyses_user_created ON analyses (user_id, created_at DESC)")

            # 6. Skills taxonomy table
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS skills (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL,
                    aliases TEXT NOT NULL DEFAULT '[]',
                    default_priority TEXT NOT NULL DEFAULT 'medium'
                )
                """
            )

            # 7. Jobs table (cached legitimate job listings from external providers)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    external_id TEXT NOT NULL,
                    source TEXT NOT NULL,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    location TEXT NOT NULL DEFAULT '',
                    salary_text TEXT DEFAULT '',
                    salary_min REAL,
                    salary_max REAL,
                    employment_type TEXT NOT NULL DEFAULT 'full_time',
                    experience_level TEXT NOT NULL DEFAULT 'entry',
                    is_remote INTEGER NOT NULL DEFAULT 0,
                    category TEXT DEFAULT '',
                    description TEXT NOT NULL,
                    required_skills TEXT NOT NULL DEFAULT '[]',
                    eligibility_requirements TEXT NOT NULL DEFAULT '{}',
                    published_at TEXT DEFAULT '',
                    deadline_at TEXT DEFAULT '',
                    apply_url TEXT NOT NULL,
                    raw_payload TEXT NOT NULL DEFAULT '{}',
                    fetched_at TEXT NOT NULL,
                    UNIQUE (source, external_id)
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs (source)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_fetched ON jobs (fetched_at DESC)")

            # 8. Job Recommendations (per-user scored matches)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS job_recommendations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    resume_id TEXT,
                    job_id TEXT NOT NULL,
                    compatibility_score REAL NOT NULL DEFAULT 0.0,
                    skills_similarity REAL NOT NULL DEFAULT 0.0,
                    education_compatibility REAL NOT NULL DEFAULT 0.0,
                    experience_compatibility REAL NOT NULL DEFAULT 0.0,
                    project_relevance REAL NOT NULL DEFAULT 0.0,
                    eligibility_score REAL NOT NULL DEFAULT 0.0,
                    eligibility_status TEXT NOT NULL DEFAULT 'Eligible',
                    resume_match_score REAL NOT NULL DEFAULT 0.0,
                    matching_skills TEXT NOT NULL DEFAULT '[]',
                    missing_skills TEXT NOT NULL DEFAULT '[]',
                    assessment_summary TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    UNIQUE (user_id, job_id),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_job_recs_user_score ON job_recommendations (user_id, compatibility_score DESC)"
            )

            # 9. Preparation Roadmaps & Tasks
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS preparation_roadmaps (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    resume_id TEXT,
                    job_id TEXT,
                    analysis_id TEXT,
                    job_title TEXT NOT NULL,
                    company TEXT DEFAULT '',
                    duration_weeks INTEGER NOT NULL DEFAULT 4,
                    possessed_skills TEXT NOT NULL DEFAULT '[]',
                    missing_skills TEXT NOT NULL DEFAULT '[]',
                    skill_priorities TEXT NOT NULL DEFAULT '[]',
                    interview_prep TEXT NOT NULL DEFAULT '{}',
                    mini_projects TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_roadmaps_user_updated ON preparation_roadmaps (user_id, updated_at DESC)"
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS roadmap_tasks (
                    id TEXT PRIMARY KEY,
                    roadmap_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    week_number INTEGER NOT NULL,
                    week_objective TEXT NOT NULL DEFAULT '',
                    day_number INTEGER NOT NULL DEFAULT 1,
                    task_type TEXT NOT NULL DEFAULT 'study',
                    skill_name TEXT DEFAULT '',
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    topics TEXT NOT NULL DEFAULT '[]',
                    resources TEXT NOT NULL DEFAULT '[]',
                    practice_questions TEXT NOT NULL DEFAULT '[]',
                    is_completed INTEGER NOT NULL DEFAULT 0,
                    completed_at TEXT,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (roadmap_id) REFERENCES preparation_roadmaps(id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_roadmap ON roadmap_tasks (roadmap_id, week_number, sort_order)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user ON roadmap_tasks (user_id, is_completed)")

            # 10. Applications Tracker
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS applications (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    job_id TEXT,
                    company TEXT NOT NULL,
                    job_role TEXT NOT NULL,
                    location TEXT DEFAULT '',
                    salary_text TEXT DEFAULT '',
                    apply_url TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Interested',
                    application_date TEXT DEFAULT '',
                    interview_date TEXT DEFAULT '',
                    notes TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_apps_user_updated ON applications (user_id, updated_at DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_apps_user_status ON applications (user_id, status)")

            conn.execute(
                """
                INSERT INTO schema_migrations (version, applied_at)
                VALUES (?, ?)
                ON CONFLICT(version) DO NOTHING
                """,
                ("v2_career_companion", utcnow_iso()),
            )

        self._seed_skills()

    def _seed_skills(self) -> None:
        from services.nlp_engine import SKILL_TAXONOMY

        with self._connect() as conn:
            for name, info in SKILL_TAXONOMY.items():
                conn.execute(
                    """
                    INSERT INTO skills (id, name, category, aliases, default_priority)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        category = excluded.category,
                        aliases = excluded.aliases,
                        default_priority = excluded.default_priority
                    """,
                    (
                        uuid.uuid5(uuid.NAMESPACE_DNS, f"skill:{name.lower()}").hex,
                        name,
                        info.get("category", "Other"),
                        json.dumps(info.get("aliases", [])),
                        info.get("default_priority", "medium"),
                    ),
                )

    # ------------------------------------------------------------------
    # Users, Sessions, Password Resets
    # ------------------------------------------------------------------
    def create_user(self, email: str, password_hash: str, full_name: str) -> Dict[str, Any]:
        now = utcnow_iso()
        user_id = uuid.uuid4().hex
        profile_id = uuid.uuid4().hex
        norm_email = email.strip().lower()
        clean_name = full_name.strip()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (id, email, password_hash, full_name, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?)
                """,
                (user_id, norm_email, password_hash, clean_name, now, now),
            )
            conn.execute(
                """
                INSERT INTO student_profiles (id, user_id, full_name, email, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (profile_id, user_id, clean_name, norm_email, now),
            )
        return self.get_user_by_id(user_id)  # type: ignore[return-value]

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    def update_user_password(self, user_id: str, password_hash: str) -> None:
        now = utcnow_iso()
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                (password_hash, now, user_id),
            )

    def create_session(self, user_id: str, token_jti: str, expires_at: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_sessions (id, user_id, token_jti, expires_at, revoked, created_at)
                VALUES (?, ?, ?, ?, 0, ?)
                """,
                (uuid.uuid4().hex, user_id, token_jti, expires_at, utcnow_iso()),
            )

    def is_session_active(self, token_jti: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT revoked, expires_at FROM user_sessions WHERE token_jti = ?",
                (token_jti,),
            ).fetchone()
            if not row or row["revoked"]:
                return False
            try:
                exp = datetime.fromisoformat(row["expires_at"])
                if exp.tzinfo is None:
                    exp = exp.replace(tzinfo=timezone.utc)
                return exp > datetime.now(timezone.utc)
            except Exception:
                return False

    def revoke_session(self, token_jti: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE user_sessions SET revoked = 1 WHERE token_jti = ?", (token_jti,))

    def revoke_all_user_sessions(self, user_id: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ?", (user_id,))

    def create_password_reset_token(self, user_id: str, token_hash: str, expires_at: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO password_reset_tokens (id, user_id, token_hash, expires_at, used_at, created_at)
                VALUES (?, ?, ?, ?, NULL, ?)
                """,
                (uuid.uuid4().hex, user_id, token_hash, expires_at, utcnow_iso()),
            )

    def get_valid_password_reset_token(self, token_hash: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM password_reset_tokens WHERE token_hash = ? AND used_at IS NULL",
                (token_hash,),
            ).fetchone()
            if not row:
                return None
            rec = dict(row)
            try:
                exp = datetime.fromisoformat(rec["expires_at"])
                if exp.tzinfo is None:
                    exp = exp.replace(tzinfo=timezone.utc)
                if exp <= datetime.now(timezone.utc):
                    return None
            except Exception:
                return None
            return rec

    def mark_password_reset_used(self, reset_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE password_reset_tokens SET used_at = ? WHERE id = ?",
                (utcnow_iso(), reset_id),
            )

    # ------------------------------------------------------------------
    # Student Profile
    # ------------------------------------------------------------------
    def get_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM student_profiles WHERE user_id = ?", (user_id,)).fetchone()
            if not row:
                return None
            return self._profile_row_to_dict(row)

    def upsert_profile(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        existing = self.get_profile(user_id) or {}
        now = utcnow_iso()
        merged = {
            "id": existing.get("id") or uuid.uuid4().hex,
            "user_id": user_id,
            "full_name": str(data.get("full_name", existing.get("full_name", ""))).strip(),
            "email": str(data.get("email", existing.get("email", ""))).strip().lower(),
            "phone": str(data.get("phone", existing.get("phone", ""))).strip(),
            "education": str(data.get("education", existing.get("education", ""))).strip(),
            "degree": str(data.get("degree", existing.get("degree", ""))).strip(),
            "specialization": str(data.get("specialization", existing.get("specialization", ""))).strip(),
            "graduation_year": str(data.get("graduation_year", existing.get("graduation_year", ""))).strip(),
            "cgpa": str(data.get("cgpa", existing.get("cgpa", ""))).strip(),
            "technical_skills": json.dumps(data.get("technical_skills", existing.get("technical_skills", []))),
            "soft_skills": json.dumps(data.get("soft_skills", existing.get("soft_skills", []))),
            "projects": json.dumps(data.get("projects", existing.get("projects", []))),
            "internships": json.dumps(data.get("internships", existing.get("internships", []))),
            "certifications": json.dumps(data.get("certifications", existing.get("certifications", []))),
            "preferred_roles": json.dumps(data.get("preferred_roles", existing.get("preferred_roles", []))),
            "preferred_locations": json.dumps(data.get("preferred_locations", existing.get("preferred_locations", []))),
            "preferred_salary": str(data.get("preferred_salary", existing.get("preferred_salary", ""))).strip(),
            "experience_level": str(data.get("experience_level", existing.get("experience_level", "fresher"))).strip() or "fresher",
            "updated_at": now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO student_profiles (
                    id, user_id, full_name, email, phone, education, degree, specialization,
                    graduation_year, cgpa, technical_skills, soft_skills, projects, internships,
                    certifications, preferred_roles, preferred_locations, preferred_salary,
                    experience_level, updated_at
                ) VALUES (
                    :id, :user_id, :full_name, :email, :phone, :education, :degree, :specialization,
                    :graduation_year, :cgpa, :technical_skills, :soft_skills, :projects, :internships,
                    :certifications, :preferred_roles, :preferred_locations, :preferred_salary,
                    :experience_level, :updated_at
                )
                ON CONFLICT(user_id) DO UPDATE SET
                    full_name = excluded.full_name,
                    email = excluded.email,
                    phone = excluded.phone,
                    education = excluded.education,
                    degree = excluded.degree,
                    specialization = excluded.specialization,
                    graduation_year = excluded.graduation_year,
                    cgpa = excluded.cgpa,
                    technical_skills = excluded.technical_skills,
                    soft_skills = excluded.soft_skills,
                    projects = excluded.projects,
                    internships = excluded.internships,
                    certifications = excluded.certifications,
                    preferred_roles = excluded.preferred_roles,
                    preferred_locations = excluded.preferred_locations,
                    preferred_salary = excluded.preferred_salary,
                    experience_level = excluded.experience_level,
                    updated_at = excluded.updated_at
                """,
                merged,
            )
            if merged["full_name"]:
                conn.execute("UPDATE users SET full_name = ?, updated_at = ? WHERE id = ?", (merged["full_name"], now, user_id))
        return self.get_profile(user_id)  # type: ignore[return-value]

    @staticmethod
    def _profile_row_to_dict(row: Any) -> Dict[str, Any]:
        d = dict(row)
        for key in (
            "technical_skills",
            "soft_skills",
            "projects",
            "internships",
            "certifications",
            "preferred_roles",
            "preferred_locations",
        ):
            d[key] = _json_loads(d.get(key), [])
        return d

    # ------------------------------------------------------------------
    # Resumes
    # ------------------------------------------------------------------
    def save_resume(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        resume_id = data.get("id") or uuid.uuid4().hex
        now = data.get("created_at") or utcnow_iso()
        record = {
            "id": resume_id,
            "user_id": user_id,
            "filename": data.get("filename", "resume"),
            "file_type": data.get("file_type", "pdf"),
            "pages": data.get("pages"),
            "word_count": int(data.get("word_count", 0)),
            "raw_text": data.get("raw_text", ""),
            "extracted_name": data.get("extracted_name", ""),
            "extracted_email": data.get("extracted_email", ""),
            "extracted_phone": data.get("extracted_phone", ""),
            "extracted_education": json.dumps(data.get("extracted_education", [])),
            "extracted_skills": json.dumps(data.get("extracted_skills", [])),
            "extracted_projects": json.dumps(data.get("extracted_projects", [])),
            "extracted_experience": json.dumps(data.get("extracted_experience", [])),
            "extracted_internships": json.dumps(data.get("extracted_internships", [])),
            "extracted_certifications": json.dumps(data.get("extracted_certifications", [])),
            "resume_score": float(data.get("resume_score", 0.0)),
            "strong_points": json.dumps(data.get("strong_points", [])),
            "missing_skills": json.dumps(data.get("missing_skills", [])),
            "improvement_suggestions": json.dumps(data.get("improvement_suggestions", [])),
            "ats_recommendations": json.dumps(data.get("ats_recommendations", [])),
            "created_at": now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO resumes (
                    id, user_id, filename, file_type, pages, word_count, raw_text,
                    extracted_name, extracted_email, extracted_phone, extracted_education,
                    extracted_skills, extracted_projects, extracted_experience,
                    extracted_internships, extracted_certifications, resume_score,
                    strong_points, missing_skills, improvement_suggestions, ats_recommendations,
                    created_at
                ) VALUES (
                    :id, :user_id, :filename, :file_type, :pages, :word_count, :raw_text,
                    :extracted_name, :extracted_email, :extracted_phone, :extracted_education,
                    :extracted_skills, :extracted_projects, :extracted_experience,
                    :extracted_internships, :extracted_certifications, :resume_score,
                    :strong_points, :missing_skills, :improvement_suggestions, :ats_recommendations,
                    :created_at
                )
                """,
                record,
            )
        return self.get_resume(resume_id, user_id=user_id)  # type: ignore[return-value]

    def get_resume(self, resume_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            if user_id is not None:
                row = conn.execute("SELECT * FROM resumes WHERE id = ? AND user_id = ?", (resume_id, user_id)).fetchone()
            else:
                row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
            return self._resume_row_to_dict(row) if row else None

    def get_latest_resume(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM resumes WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
                (user_id,),
            ).fetchone()
            return self._resume_row_to_dict(row) if row else None

    def list_resumes(self, user_id: str, limit: int = 30) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM resumes WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
            return [self._resume_row_to_dict(r) for r in rows]

    def delete_resume(self, resume_id: str, user_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM resumes WHERE id = ? AND user_id = ?", (resume_id, user_id))
            return cur.rowcount > 0

    @staticmethod
    def _resume_row_to_dict(row: Any) -> Dict[str, Any]:
        d = dict(row)
        for key in (
            "extracted_education",
            "extracted_skills",
            "extracted_projects",
            "extracted_experience",
            "extracted_internships",
            "extracted_certifications",
            "strong_points",
            "missing_skills",
            "improvement_suggestions",
            "ats_recommendations",
        ):
            d[key] = _json_loads(d.get(key), [])
        return d

    # ------------------------------------------------------------------
    # Existing Analyses (backward-compatible + user-isolated)
    # ------------------------------------------------------------------
    def save_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a new analysis record to the database."""
        now_iso = data.get("created_at") or utcnow_iso()
        record = {
            "id": data["id"],
            "user_id": data.get("user_id"),
            "resume_id": data.get("resume_id"),
            "job_title": data.get("job_title", "").strip() or "Untitled Role",
            "company": data.get("company", "").strip(),
            "resume_filename": data.get("resume_filename", "resume"),
            "resume_summary": data.get("resume_summary", ""),
            "job_description": data.get("job_description", ""),
            "similarity_score": float(data.get("similarity_score", 0.0)),
            "skill_match_score": float(data.get("skill_match_score", 0.0)),
            "overall_score": float(data.get("overall_score", 0.0)),
            "resume_score": float(data.get("resume_score", 0.0)),
            "matching_skills": json.dumps(data.get("matching_skills", [])),
            "missing_skills": json.dumps(data.get("missing_skills", [])),
            "additional_skills": json.dumps(data.get("additional_skills", [])),
            "skills_by_category": json.dumps(data.get("skills_by_category", {})),
            "strengths": json.dumps(data.get("strengths", [])),
            "suggestions": json.dumps(data.get("suggestions", [])),
            "experience_indicators": json.dumps(data.get("experience_indicators", [])),
            "important_missing": json.dumps(data.get("important_missing", [])),
            "roadmap": json.dumps(data.get("roadmap", [])),
            "ats_recommendations": json.dumps(data.get("ats_recommendations", [])),
            "extracted_sections": json.dumps(data.get("extracted_sections", {})),
            "created_at": now_iso,
        }

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO analyses (
                    id, user_id, resume_id, job_title, company, resume_filename, resume_summary,
                    job_description, similarity_score, skill_match_score, overall_score, resume_score,
                    matching_skills, missing_skills, additional_skills, skills_by_category,
                    strengths, suggestions, experience_indicators, important_missing,
                    roadmap, ats_recommendations, extracted_sections, created_at
                ) VALUES (
                    :id, :user_id, :resume_id, :job_title, :company, :resume_filename, :resume_summary,
                    :job_description, :similarity_score, :skill_match_score, :overall_score, :resume_score,
                    :matching_skills, :missing_skills, :additional_skills, :skills_by_category,
                    :strengths, :suggestions, :experience_indicators, :important_missing,
                    :roadmap, :ats_recommendations, :extracted_sections, :created_at
                )
                ON CONFLICT(id) DO UPDATE SET
                    job_title = excluded.job_title,
                    company = excluded.company,
                    overall_score = excluded.overall_score,
                    roadmap = excluded.roadmap
                """,
                record,
            )

        return self.get_analysis(data["id"])  # type: ignore[return-value]

    def get_analysis(self, analysis_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Retrieve a single analysis by its ID (optionally scoped by user_id)."""
        with self._connect() as conn:
            if user_id is not None:
                row = conn.execute(
                    "SELECT * FROM analyses WHERE id = ? AND user_id = ?",
                    (analysis_id, user_id),
                ).fetchone()
            else:
                row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            return self._row_to_dict(row) if row else None

    def get_history(self, limit: int = 50, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve historical analyses ordered newest first."""
        with self._connect() as conn:
            if user_id is not None:
                rows = conn.execute(
                    "SELECT * FROM analyses WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM analyses WHERE user_id IS NULL ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def delete_analysis(self, analysis_id: str, user_id: Optional[str] = None) -> bool:
        """Delete an analysis by ID. Returns True if a record was deleted."""
        with self._connect() as conn:
            if user_id is not None:
                cur = conn.execute(
                    "DELETE FROM analyses WHERE id = ? AND user_id = ?",
                    (analysis_id, user_id),
                )
            else:
                cur = conn.execute(
                    "DELETE FROM analyses WHERE id = ? AND user_id IS NULL",
                    (analysis_id,),
                )
            return cur.rowcount > 0

    def get_stats(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Calculate summary statistics for dashboard."""
        with self._connect() as conn:
            if user_id is not None:
                count, avg_score = conn.execute(
                    "SELECT COUNT(*), AVG(overall_score) FROM analyses WHERE user_id = ?",
                    (user_id,),
                ).fetchone()
                rows = conn.execute(
                    "SELECT matching_skills, additional_skills FROM analyses WHERE user_id = ?",
                    (user_id,),
                ).fetchall()
            else:
                count, avg_score = conn.execute(
                    "SELECT COUNT(*), AVG(overall_score) FROM analyses WHERE user_id IS NULL"
                ).fetchone()
                rows = conn.execute(
                    "SELECT matching_skills, additional_skills FROM analyses WHERE user_id IS NULL"
                ).fetchall()

            unique_skills = set()
            for row in rows:
                for s in _json_loads(row["matching_skills"], []):
                    unique_skills.add(str(s).lower())
                for s in _json_loads(row["additional_skills"], []):
                    unique_skills.add(str(s).lower())

            return {
                "total_resumes": int(count or 0),
                "average_score": round(float(avg_score or 0.0), 1),
                "total_skills_identified": len(unique_skills),
            }

    @staticmethod
    def _row_to_dict(row: Any) -> Dict[str, Any]:
        d = dict(row)
        for key in (
            "matching_skills",
            "missing_skills",
            "additional_skills",
            "skills_by_category",
            "strengths",
            "suggestions",
            "experience_indicators",
            "important_missing",
            "roadmap",
            "ats_recommendations",
            "extracted_sections",
        ):
            default: Any = {} if key in ("skills_by_category", "extracted_sections") else []
            d[key] = _json_loads(d.get(key), default)
        return d

    # ------------------------------------------------------------------
    # Jobs & Recommendations
    # ------------------------------------------------------------------
    def upsert_job(self, job: Dict[str, Any]) -> Dict[str, Any]:
        now = utcnow_iso()
        job_id = job.get("id") or uuid.uuid5(
            uuid.NAMESPACE_DNS, f"{job['source']}:{job['external_id']}"
        ).hex
        rec = {
            "id": job_id,
            "external_id": str(job["external_id"]),
            "source": str(job["source"]),
            "title": str(job.get("title", "")).strip(),
            "company": str(job.get("company", "")).strip(),
            "location": str(job.get("location", "")).strip(),
            "salary_text": str(job.get("salary_text") or "").strip(),
            "salary_min": job.get("salary_min"),
            "salary_max": job.get("salary_max"),
            "employment_type": str(job.get("employment_type", "full_time")),
            "experience_level": str(job.get("experience_level", "entry")),
            "is_remote": 1 if job.get("is_remote") else 0,
            "category": str(job.get("category", "")).strip(),
            "description": str(job.get("description", "")),
            "required_skills": json.dumps(job.get("required_skills", [])),
            "eligibility_requirements": json.dumps(job.get("eligibility_requirements", {})),
            "published_at": str(job.get("published_at") or ""),
            "deadline_at": str(job.get("deadline_at") or ""),
            "apply_url": str(job.get("apply_url", "")).strip(),
            "raw_payload": json.dumps(job.get("raw_payload", {})),
            "fetched_at": job.get("fetched_at") or now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    id, external_id, source, title, company, location, salary_text,
                    salary_min, salary_max, employment_type, experience_level, is_remote,
                    category, description, required_skills, eligibility_requirements,
                    published_at, deadline_at, apply_url, raw_payload, fetched_at
                ) VALUES (
                    :id, :external_id, :source, :title, :company, :location, :salary_text,
                    :salary_min, :salary_max, :employment_type, :experience_level, :is_remote,
                    :category, :description, :required_skills, :eligibility_requirements,
                    :published_at, :deadline_at, :apply_url, :raw_payload, :fetched_at
                )
                ON CONFLICT(source, external_id) DO UPDATE SET
                    title = excluded.title,
                    company = excluded.company,
                    location = excluded.location,
                    salary_text = excluded.salary_text,
                    salary_min = excluded.salary_min,
                    salary_max = excluded.salary_max,
                    employment_type = excluded.employment_type,
                    experience_level = excluded.experience_level,
                    is_remote = excluded.is_remote,
                    category = excluded.category,
                    description = excluded.description,
                    required_skills = excluded.required_skills,
                    eligibility_requirements = excluded.eligibility_requirements,
                    published_at = excluded.published_at,
                    deadline_at = excluded.deadline_at,
                    apply_url = excluded.apply_url,
                    raw_payload = excluded.raw_payload,
                    fetched_at = excluded.fetched_at
                """,
                rec,
            )
        return self.get_job(job_id)  # type: ignore[return-value]

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            return self._job_row_to_dict(row) if row else None

    def list_jobs(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM jobs ORDER BY fetched_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [self._job_row_to_dict(r) for r in rows]

    @staticmethod
    def _job_row_to_dict(row: Any) -> Dict[str, Any]:
        d = dict(row)
        d["is_remote"] = bool(d.get("is_remote"))
        d["required_skills"] = _json_loads(d.get("required_skills"), [])
        d["eligibility_requirements"] = _json_loads(d.get("eligibility_requirements"), {})
        d["raw_payload"] = _json_loads(d.get("raw_payload"), {})
        return d

    def save_job_recommendation(self, user_id: str, rec: Dict[str, Any]) -> None:
        now = utcnow_iso()
        row = {
            "id": rec.get("id") or uuid.uuid4().hex,
            "user_id": user_id,
            "resume_id": rec.get("resume_id"),
            "job_id": rec["job_id"],
            "compatibility_score": float(rec.get("compatibility_score", 0.0)),
            "skills_similarity": float(rec.get("skills_similarity", 0.0)),
            "education_compatibility": float(rec.get("education_compatibility", 0.0)),
            "experience_compatibility": float(rec.get("experience_compatibility", 0.0)),
            "project_relevance": float(rec.get("project_relevance", 0.0)),
            "eligibility_score": float(rec.get("eligibility_score", 0.0)),
            "eligibility_status": str(rec.get("eligibility_status", "Eligible")),
            "resume_match_score": float(rec.get("resume_match_score", 0.0)),
            "matching_skills": json.dumps(rec.get("matching_skills", [])),
            "missing_skills": json.dumps(rec.get("missing_skills", [])),
            "assessment_summary": json.dumps(rec.get("assessment_summary", {})),
            "created_at": now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO job_recommendations (
                    id, user_id, resume_id, job_id, compatibility_score, skills_similarity,
                    education_compatibility, experience_compatibility, project_relevance,
                    eligibility_score, eligibility_status, resume_match_score,
                    matching_skills, missing_skills, assessment_summary, created_at
                ) VALUES (
                    :id, :user_id, :resume_id, :job_id, :compatibility_score, :skills_similarity,
                    :education_compatibility, :experience_compatibility, :project_relevance,
                    :eligibility_score, :eligibility_status, :resume_match_score,
                    :matching_skills, :missing_skills, :assessment_summary, :created_at
                )
                ON CONFLICT(user_id, job_id) DO UPDATE SET
                    resume_id = excluded.resume_id,
                    compatibility_score = excluded.compatibility_score,
                    skills_similarity = excluded.skills_similarity,
                    education_compatibility = excluded.education_compatibility,
                    experience_compatibility = excluded.experience_compatibility,
                    project_relevance = excluded.project_relevance,
                    eligibility_score = excluded.eligibility_score,
                    eligibility_status = excluded.eligibility_status,
                    resume_match_score = excluded.resume_match_score,
                    matching_skills = excluded.matching_skills,
                    missing_skills = excluded.missing_skills,
                    assessment_summary = excluded.assessment_summary,
                    created_at = excluded.created_at
                """,
                row,
            )

    def get_user_recommendations(self, user_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    jr.*,
                    j.external_id, j.source, j.title, j.company, j.location, j.salary_text,
                    j.salary_min, j.salary_max, j.employment_type, j.experience_level,
                    j.is_remote, j.category, j.description, j.required_skills,
                    j.eligibility_requirements, j.published_at, j.deadline_at,
                    j.apply_url, j.fetched_at
                FROM job_recommendations jr
                JOIN jobs j ON j.id = jr.job_id
                WHERE jr.user_id = ?
                ORDER BY jr.compatibility_score DESC, jr.created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [self._rec_row_to_dict(r) for r in rows]

    def get_user_recommendation_for_job(self, user_id: str, job_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    jr.*,
                    j.external_id, j.source, j.title, j.company, j.location, j.salary_text,
                    j.salary_min, j.salary_max, j.employment_type, j.experience_level,
                    j.is_remote, j.category, j.description, j.required_skills,
                    j.eligibility_requirements, j.published_at, j.deadline_at,
                    j.apply_url, j.fetched_at
                FROM job_recommendations jr
                JOIN jobs j ON j.id = jr.job_id
                WHERE jr.user_id = ? AND jr.job_id = ?
                """,
                (user_id, job_id),
            ).fetchone()
            return self._rec_row_to_dict(row) if row else None

    @staticmethod
    def _rec_row_to_dict(row: Any) -> Dict[str, Any]:
        d = dict(row)
        d["is_remote"] = bool(d.get("is_remote"))
        d["required_skills"] = _json_loads(d.get("required_skills"), [])
        d["eligibility_requirements"] = _json_loads(d.get("eligibility_requirements"), {})
        d["matching_skills"] = _json_loads(d.get("matching_skills"), [])
        d["missing_skills"] = _json_loads(d.get("missing_skills"), [])
        d["assessment_summary"] = _json_loads(d.get("assessment_summary"), {})
        return d

    # ------------------------------------------------------------------
    # Preparation Roadmaps & Tasks
    # ------------------------------------------------------------------
    def create_preparation_roadmap(self, user_id: str, roadmap_data: Dict[str, Any], tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        roadmap_id = roadmap_data.get("id") or uuid.uuid4().hex
        now = utcnow_iso()
        record = {
            "id": roadmap_id,
            "user_id": user_id,
            "resume_id": roadmap_data.get("resume_id"),
            "job_id": roadmap_data.get("job_id"),
            "analysis_id": roadmap_data.get("analysis_id"),
            "job_title": str(roadmap_data.get("job_title", "Target Role")).strip(),
            "company": str(roadmap_data.get("company", "")).strip(),
            "duration_weeks": int(roadmap_data.get("duration_weeks", 4)),
            "possessed_skills": json.dumps(roadmap_data.get("possessed_skills", [])),
            "missing_skills": json.dumps(roadmap_data.get("missing_skills", [])),
            "skill_priorities": json.dumps(roadmap_data.get("skill_priorities", [])),
            "interview_prep": json.dumps(roadmap_data.get("interview_prep", {})),
            "mini_projects": json.dumps(roadmap_data.get("mini_projects", [])),
            "created_at": roadmap_data.get("created_at") or now,
            "updated_at": now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO preparation_roadmaps (
                    id, user_id, resume_id, job_id, analysis_id, job_title, company,
                    duration_weeks, possessed_skills, missing_skills, skill_priorities,
                    interview_prep, mini_projects, created_at, updated_at
                ) VALUES (
                    :id, :user_id, :resume_id, :job_id, :analysis_id, :job_title, :company,
                    :duration_weeks, :possessed_skills, :missing_skills, :skill_priorities,
                    :interview_prep, :mini_projects, :created_at, :updated_at
                )
                """,
                record,
            )
            self._insert_roadmap_tasks(conn, roadmap_id, user_id, tasks)
        return self.get_preparation_roadmap(roadmap_id, user_id)  # type: ignore[return-value]

    def replace_preparation_roadmap_contents(
        self, roadmap_id: str, user_id: str, roadmap_data: Dict[str, Any], tasks: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        now = utcnow_iso()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM preparation_roadmaps WHERE id = ? AND user_id = ?",
                (roadmap_id, user_id),
            ).fetchone()
            if not existing:
                return None
            conn.execute(
                """
                UPDATE preparation_roadmaps SET
                    duration_weeks = ?,
                    possessed_skills = ?,
                    missing_skills = ?,
                    skill_priorities = ?,
                    interview_prep = ?,
                    mini_projects = ?,
                    updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    int(roadmap_data.get("duration_weeks", 4)),
                    json.dumps(roadmap_data.get("possessed_skills", [])),
                    json.dumps(roadmap_data.get("missing_skills", [])),
                    json.dumps(roadmap_data.get("skill_priorities", [])),
                    json.dumps(roadmap_data.get("interview_prep", {})),
                    json.dumps(roadmap_data.get("mini_projects", [])),
                    now,
                    roadmap_id,
                    user_id,
                ),
            )
            conn.execute("DELETE FROM roadmap_tasks WHERE roadmap_id = ? AND user_id = ?", (roadmap_id, user_id))
            self._insert_roadmap_tasks(conn, roadmap_id, user_id, tasks)
        return self.get_preparation_roadmap(roadmap_id, user_id)

    def _insert_roadmap_tasks(self, conn: Any, roadmap_id: str, user_id: str, tasks: List[Dict[str, Any]]) -> None:
        for idx, t in enumerate(tasks):
            conn.execute(
                """
                INSERT INTO roadmap_tasks (
                    id, roadmap_id, user_id, week_number, week_objective, day_number,
                    task_type, skill_name, title, description, topics, resources,
                    practice_questions, is_completed, completed_at, sort_order
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    t.get("id") or uuid.uuid4().hex,
                    roadmap_id,
                    user_id,
                    int(t.get("week_number", 1)),
                    str(t.get("week_objective", "")),
                    int(t.get("day_number", 1)),
                    str(t.get("task_type", "study")),
                    str(t.get("skill_name", "")),
                    str(t.get("title", "")),
                    str(t.get("description", "")),
                    json.dumps(t.get("topics", [])),
                    json.dumps(t.get("resources", [])),
                    json.dumps(t.get("practice_questions", [])),
                    1 if t.get("is_completed") else 0,
                    t.get("completed_at"),
                    int(t.get("sort_order", idx)),
                ),
            )

    def list_preparation_roadmaps(self, user_id: str) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM preparation_roadmaps WHERE user_id = ? ORDER BY updated_at DESC",
                (user_id,),
            ).fetchall()
            roadmaps = []
            for row in rows:
                rm = self._roadmap_row_to_dict(row)
                tasks = self._get_roadmap_tasks(conn, rm["id"], user_id)
                rm["tasks"] = tasks
                rm["progress"] = self._compute_roadmap_progress(tasks)
                roadmaps.append(rm)
            return roadmaps

    def get_preparation_roadmap(self, roadmap_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM preparation_roadmaps WHERE id = ? AND user_id = ?",
                (roadmap_id, user_id),
            ).fetchone()
            if not row:
                return None
            rm = self._roadmap_row_to_dict(row)
            tasks = self._get_roadmap_tasks(conn, roadmap_id, user_id)
            rm["tasks"] = tasks
            rm["progress"] = self._compute_roadmap_progress(tasks)
            return rm

    def delete_preparation_roadmap(self, roadmap_id: str, user_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM preparation_roadmaps WHERE id = ? AND user_id = ?",
                (roadmap_id, user_id),
            )
            return cur.rowcount > 0

    def toggle_roadmap_task(self, roadmap_id: str, task_id: str, user_id: str, is_completed: bool) -> Optional[Dict[str, Any]]:
        now = utcnow_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE roadmap_tasks
                SET is_completed = ?, completed_at = ?
                WHERE id = ? AND roadmap_id = ? AND user_id = ?
                """,
                (1 if is_completed else 0, now if is_completed else None, task_id, roadmap_id, user_id),
            )
            if cur.rowcount == 0:
                return None
            conn.execute(
                "UPDATE preparation_roadmaps SET updated_at = ? WHERE id = ? AND user_id = ?",
                (now, roadmap_id, user_id),
            )
        return self.get_preparation_roadmap(roadmap_id, user_id)

    def _get_roadmap_tasks(self, conn: Any, roadmap_id: str, user_id: str) -> List[Dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT * FROM roadmap_tasks
            WHERE roadmap_id = ? AND user_id = ?
            ORDER BY week_number ASC, day_number ASC, sort_order ASC
            """,
            (roadmap_id, user_id),
        ).fetchall()
        tasks = []
        for r in rows:
            d = dict(r)
            d["is_completed"] = bool(d.get("is_completed"))
            d["topics"] = _json_loads(d.get("topics"), [])
            d["resources"] = _json_loads(d.get("resources"), [])
            d["practice_questions"] = _json_loads(d.get("practice_questions"), [])
            tasks.append(d)
        return tasks

    @staticmethod
    def _compute_roadmap_progress(tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        total = len(tasks)
        completed = sum(1 for t in tasks if t["is_completed"])
        pct = round((completed / total) * 100.0, 1) if total else 0.0
        weeks: Dict[int, Dict[str, Any]] = {}
        for t in tasks:
            wk = int(t["week_number"])
            w = weeks.setdefault(
                wk,
                {"week_number": wk, "objective": t.get("week_objective", ""), "total": 0, "completed": 0, "percentage": 0.0},
            )
            w["total"] += 1
            if t["is_completed"]:
                w["completed"] += 1
        for w in weeks.values():
            w["percentage"] = round((w["completed"] / w["total"]) * 100.0, 1) if w["total"] else 0.0
        next_task = next((t for t in tasks if not t["is_completed"]), None)
        return {
            "total_tasks": total,
            "completed_tasks": completed,
            "percentage": pct,
            "weeks": [weeks[k] for k in sorted(weeks.keys())],
            "next_incomplete_task": next_task,
        }

    @staticmethod
    def _roadmap_row_to_dict(row: Any) -> Dict[str, Any]:
        d = dict(row)
        d["possessed_skills"] = _json_loads(d.get("possessed_skills"), [])
        d["missing_skills"] = _json_loads(d.get("missing_skills"), [])
        d["skill_priorities"] = _json_loads(d.get("skill_priorities"), [])
        d["interview_prep"] = _json_loads(d.get("interview_prep"), {})
        d["mini_projects"] = _json_loads(d.get("mini_projects"), [])
        return d

    # ------------------------------------------------------------------
    # Applications Tracker
    # ------------------------------------------------------------------
    def create_application(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        app_id = uuid.uuid4().hex
        now = utcnow_iso()
        record = {
            "id": app_id,
            "user_id": user_id,
            "job_id": data.get("job_id"),
            "company": str(data.get("company", "")).strip(),
            "job_role": str(data.get("job_role", "")).strip(),
            "location": str(data.get("location", "")).strip(),
            "salary_text": str(data.get("salary_text", "")).strip(),
            "apply_url": str(data.get("apply_url", "")).strip(),
            "status": str(data.get("status", "Interested")).strip(),
            "application_date": str(data.get("application_date", "")).strip(),
            "interview_date": str(data.get("interview_date", "")).strip(),
            "notes": str(data.get("notes", "")).strip(),
            "created_at": now,
            "updated_at": now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO applications (
                    id, user_id, job_id, company, job_role, location, salary_text,
                    apply_url, status, application_date, interview_date, notes,
                    created_at, updated_at
                ) VALUES (
                    :id, :user_id, :job_id, :company, :job_role, :location, :salary_text,
                    :apply_url, :status, :application_date, :interview_date, :notes,
                    :created_at, :updated_at
                )
                """,
                record,
            )
        return self.get_application(app_id, user_id)  # type: ignore[return-value]

    def list_applications(self, user_id: str, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM applications WHERE user_id = ? AND status = ? ORDER BY updated_at DESC",
                    (user_id, status),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM applications WHERE user_id = ? ORDER BY updated_at DESC",
                    (user_id,),
                ).fetchall()
            return [dict(r) for r in rows]

    def get_application(self, app_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM applications WHERE id = ? AND user_id = ?",
                (app_id, user_id),
            ).fetchone()
            return dict(row) if row else None

    def update_application(self, app_id: str, user_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        existing = self.get_application(app_id, user_id)
        if not existing:
            return None
        now = utcnow_iso()
        updated = {
            "company": str(data.get("company", existing["company"])).strip(),
            "job_role": str(data.get("job_role", existing["job_role"])).strip(),
            "location": str(data.get("location", existing["location"])).strip(),
            "salary_text": str(data.get("salary_text", existing["salary_text"])).strip(),
            "apply_url": str(data.get("apply_url", existing["apply_url"])).strip(),
            "status": str(data.get("status", existing["status"])).strip(),
            "application_date": str(data.get("application_date", existing["application_date"])).strip(),
            "interview_date": str(data.get("interview_date", existing["interview_date"])).strip(),
            "notes": str(data.get("notes", existing["notes"])).strip(),
            "updated_at": now,
            "id": app_id,
            "user_id": user_id,
        }
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE applications SET
                    company = :company,
                    job_role = :job_role,
                    location = :location,
                    salary_text = :salary_text,
                    apply_url = :apply_url,
                    status = :status,
                    application_date = :application_date,
                    interview_date = :interview_date,
                    notes = :notes,
                    updated_at = :updated_at
                WHERE id = :id AND user_id = :user_id
                """,
                updated,
            )
        return self.get_application(app_id, user_id)

    def delete_application(self, app_id: str, user_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM applications WHERE id = ? AND user_id = ?", (app_id, user_id))
            return cur.rowcount > 0
