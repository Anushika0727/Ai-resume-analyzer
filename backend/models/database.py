"""SQLite database operations for saving, retrieving, and managing resume analyses."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class Database:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.init_db()

    def _get_connection(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Create tables and indexes if they do not exist."""
        with self._get_connection() as conn:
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
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_analyses_created_at ON analyses (created_at DESC)"
            )
            conn.commit()

    def save_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a new analysis record to the database."""
        now_iso = data.get("created_at") or datetime.now(timezone.utc).isoformat()
        record = {
            "id": data["id"],
            "job_title": data.get("job_title", "").strip() or "Untitled Role",
            "company": data.get("company", "").strip(),
            "resume_filename": data.get("resume_filename", "resume"),
            "resume_summary": data.get("resume_summary", ""),
            "job_description": data.get("job_description", ""),
            "similarity_score": float(data.get("similarity_score", 0.0)),
            "skill_match_score": float(data.get("skill_match_score", 0.0)),
            "overall_score": float(data.get("overall_score", 0.0)),
            "matching_skills": json.dumps(data.get("matching_skills", [])),
            "missing_skills": json.dumps(data.get("missing_skills", [])),
            "additional_skills": json.dumps(data.get("additional_skills", [])),
            "skills_by_category": json.dumps(data.get("skills_by_category", {})),
            "strengths": json.dumps(data.get("strengths", [])),
            "suggestions": json.dumps(data.get("suggestions", [])),
            "experience_indicators": json.dumps(data.get("experience_indicators", [])),
            "important_missing": json.dumps(data.get("important_missing", [])),
            "roadmap": json.dumps(data.get("roadmap", [])),
            "created_at": now_iso,
        }

        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO analyses (
                    id, job_title, company, resume_filename, resume_summary,
                    job_description, similarity_score, skill_match_score, overall_score,
                    matching_skills, missing_skills, additional_skills, skills_by_category,
                    strengths, suggestions, experience_indicators, important_missing,
                    roadmap, created_at
                ) VALUES (
                    :id, :job_title, :company, :resume_filename, :resume_summary,
                    :job_description, :similarity_score, :skill_match_score, :overall_score,
                    :matching_skills, :missing_skills, :additional_skills, :skills_by_category,
                    :strengths, :suggestions, :experience_indicators, :important_missing,
                    :roadmap, :created_at
                )
                """,
                record,
            )
            conn.commit()

        return self.get_analysis(data["id"])

    def get_analysis(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single analysis by its ID."""
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return self._row_to_dict(row)

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieve historical analyses ordered newest first."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM analyses ORDER BY created_at DESC LIMIT ?", (limit,)
            )
            rows = cursor.fetchall()
            return [self._row_to_dict(r) for r in rows]

    def delete_analysis(self, analysis_id: str) -> bool:
        """Delete an analysis by ID. Returns True if a record was deleted."""
        with self._get_connection() as conn:
            cursor = conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
            conn.commit()
            return cursor.rowcount > 0

    def get_stats(self) -> Dict[str, Any]:
        """Calculate summary statistics for dashboard."""
        with self._get_connection() as conn:
            total_cursor = conn.execute("SELECT COUNT(*), AVG(overall_score) FROM analyses")
            count, avg_score = total_cursor.fetchone()
            
            # Count total identified unique skills across all analyses
            cursor = conn.execute("SELECT matching_skills, additional_skills FROM analyses")
            unique_skills = set()
            for row in cursor.fetchall():
                try:
                    for s in json.loads(row["matching_skills"]):
                        unique_skills.add(s.lower())
                    for s in json.loads(row["additional_skills"]):
                        unique_skills.add(s.lower())
                except Exception:
                    pass

            return {
                "total_resumes": count or 0,
                "average_score": round(float(avg_score or 0.0), 1),
                "total_skills_identified": len(unique_skills),
            }

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        """Convert SQLite Row to dictionary with parsed JSON fields."""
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
        ):
            if key in d and isinstance(d[key], str):
                try:
                    d[key] = json.loads(d[key])
                except Exception:
                    d[key] = [] if key != "skills_by_category" else {}
        return d
