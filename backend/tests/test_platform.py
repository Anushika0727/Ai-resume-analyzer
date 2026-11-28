"""Comprehensive integration & unit tests for the upgraded SkillScope Career Companion platform."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import docx
from app import create_app

RICH_RESUME = """
Alex Rivera
alex.rivera@example.com | +1 555-234-5678 | github.com/alexrivera | linkedin.com/in/alexrivera

Education
Bachelor of Technology (B.Tech) in Computer Science, State Tech University, 2026 | CGPA: 8.7

Technical Skills
Python, JavaScript, React, Next.js, Flask, PostgreSQL, SQL, Git, Docker, REST API, Machine Learning

Projects
- Real-Time Task Sync API: Built a REST API with Flask and PostgreSQL reducing latency by 35% for 500+ users.
- Campus Event Finder: Developed a React and Next.js frontend with automated unit testing.

Internships
- Software Engineering Intern at TechWorks (Summer 2025): Implemented Python backend services and Docker containers.

Certifications
- AWS Cloud Practitioner Essentials
"""


def make_docx_bytes(text: str) -> bytes:
    d = docx.Document()
    for line in text.strip().splitlines():
        if line.strip():
            d.add_paragraph(line.strip())
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self.tmp.name)
        self.app = create_app(
            {
                "TESTING": True,
                "DB_PATH": tmp_path / "test.db",
                "UPLOAD_DIR": tmp_path / "uploads",
                "ALLOW_DEV_RESET_TOKEN": True,
                "ADZUNA_APP_ID": "",
                "ADZUNA_APP_KEY": "",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def _register(self, name="Alex Rivera", email="alex@example.com", password="Password123!"):
        return self.client.post(
            "/api/auth/register",
            json={"full_name": name, "email": email, "password": password},
        )

    def _auth_header(self, token: str) -> dict:
        return {"Authorization": f"Bearer {token}"}

    # 1. Auth & Session Management
    def test_register_login_invalid_logout_and_reset(self):
        # Unauthenticated protected route must fail with 401
        r_unauth = self.client.get("/api/profile")
        self.assertEqual(r_unauth.status_code, 401)

        # Register
        r_reg = self._register()
        self.assertEqual(r_reg.status_code, 201, r_reg.get_json())
        reg_data = r_reg.get_json()
        token = reg_data["token"]
        self.assertEqual(reg_data["user"]["email"], "alex@example.com")

        # Duplicate registration rejected
        r_dup = self._register()
        self.assertEqual(r_dup.status_code, 409)

        # Invalid login
        r_bad = self.client.post("/api/auth/login", json={"email": "alex@example.com", "password": "wrong"})
        self.assertEqual(r_bad.status_code, 401)

        # Valid login
        r_ok = self.client.post("/api/auth/login", json={"email": "alex@example.com", "password": "Password123!"})
        self.assertEqual(r_ok.status_code, 200)
        login_token = r_ok.get_json()["token"]

        # Logout revokes session
        r_me = self.client.get("/api/auth/me", headers=self._auth_header(login_token))
        self.assertEqual(r_me.status_code, 200)
        r_out = self.client.post("/api/auth/logout", headers=self._auth_header(login_token))
        self.assertEqual(r_out.status_code, 200)
        r_me_after = self.client.get("/api/auth/me", headers=self._auth_header(login_token))
        self.assertEqual(r_me_after.status_code, 401)

        # Forgot & reset password
        r_fp = self.client.post("/api/auth/forgot-password", json={"email": "alex@example.com"})
        self.assertEqual(r_fp.status_code, 200)
        reset_tok = r_fp.get_json().get("dev_reset_token")
        self.assertTrue(reset_tok)

        r_rp = self.client.post(
            "/api/auth/reset-password",
            json={"token": reset_tok, "new_password": "NewPassword456!"},
        )
        self.assertEqual(r_rp.status_code, 200)

        # Old password fails, new password works, old token revoked
        self.assertEqual(
            self.client.post("/api/auth/login", json={"email": "alex@example.com", "password": "Password123!"}).status_code,
            401,
        )
        self.assertEqual(
            self.client.post("/api/auth/login", json={"email": "alex@example.com", "password": "NewPassword456!"}).status_code,
            200,
        )
        self.assertEqual(self.client.get("/api/auth/me", headers=self._auth_header(token)).status_code, 401)

    # 2. Student Profile
    def test_profile_update_and_read(self):
        token = self._register().get_json()["token"]
        headers = self._auth_header(token)

        r_up = self.client.put(
            "/api/profile",
            headers=headers,
            json={
                "full_name": "Alex Rivera",
                "phone": "+1 555 234 5678",
                "education": "State Tech University",
                "degree": "B.Tech",
                "specialization": "Computer Science",
                "graduation_year": "2026",
                "cgpa": "8.7",
                "technical_skills": ["Python", "React", "SQL"],
                "soft_skills": ["Communication", "Problem Solving"],
                "projects": ["Task Sync API"],
                "internships": ["SWE Intern at TechWorks"],
                "certifications": ["AWS Cloud Practitioner"],
                "preferred_roles": ["Backend Developer", "Full Stack Developer"],
                "preferred_locations": ["Remote", "Bengaluru"],
                "preferred_salary": "8 LPA",
                "experience_level": "fresher",
            },
        )
        self.assertEqual(r_up.status_code, 200, r_up.get_json())
        prof = r_up.get_json()["profile"]
        self.assertEqual(prof["degree"], "B.Tech")
        self.assertIn("Python", prof["technical_skills"])
        self.assertEqual(prof["preferred_locations"], ["Remote", "Bengaluru"])

    # 3. Resume Upload, Structured Extraction & Legacy /api/analyze Preservation
    def test_resume_analyze_and_legacy_analyze(self):
        token = self._register().get_json()["token"]
        headers = self._auth_header(token)
        docx_bytes = make_docx_bytes(RICH_RESUME)

        # Standalone structured resume analysis (skipping live HTTP in unit test)
        r_res = self.client.post(
            "/api/resumes/analyze",
            headers=headers,
            data={
                "resume": (io.BytesIO(docx_bytes), "alex_resume.docx"),
                "target_role": "Backend Developer",
                "skip_live_jobs": "true",
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(r_res.status_code, 201, r_res.get_json())
        body = r_res.get_json()
        res = body["resume"]
        self.assertEqual(res["extracted_email"], "alex.rivera@example.com")
        self.assertIn("Python", res["extracted_skills"])
        self.assertIn("Docker", res["extracted_skills"])
        self.assertTrue(len(res["extracted_education"]) >= 1)
        self.assertTrue(len(res["extracted_projects"]) >= 1)
        self.assertTrue(len(res["extracted_internships"]) >= 1)
        self.assertTrue(len(res["extracted_certifications"]) >= 1)
        self.assertGreater(res["resume_score"], 50)
        self.assertTrue(len(res["ats_recommendations"]) >= 1)

        # Preserved /api/analyze endpoint
        r_an = self.client.post(
            "/api/analyze",
            headers=headers,
            data={
                "resume": (io.BytesIO(docx_bytes), "alex_resume.docx"),
                "job_title": "Backend Engineer",
                "company": "Acme Tech",
                "job_description": "Looking for a Backend Engineer skilled in Python, Flask, PostgreSQL, Docker, Kubernetes, and Redis.",
                "skip_live_jobs": "true",
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(r_an.status_code, 201, r_an.get_json())
        an = r_an.get_json()["analysis"]
        self.assertIn("Python", an["matching_skills"])
        self.assertIn("Kubernetes", an["missing_skills"])
        self.assertIn("Redis", an["missing_skills"])
        self.assertGreater(an["overall_score"], 0)

        # PDF report endpoint still works
        r_pdf = self.client.get(f"/api/analysis/{an['id']}/report", headers=headers)
        self.assertEqual(r_pdf.status_code, 200)
        self.assertTrue(r_pdf.data.startswith(b"%PDF-"))

    # 4. Real Job Parsing, Matching, Readiness & Roadmaps & Application Tracker
    def test_job_matching_roadmap_readiness_and_applications(self):
        token = self._register().get_json()["token"]
        headers = self._auth_header(token)
        docx_bytes = make_docx_bytes(RICH_RESUME)

        self.client.post(
            "/api/resumes/analyze",
            headers=headers,
            data={"resume": (io.BytesIO(docx_bytes), "alex.docx"), "skip_live_jobs": "true"},
            content_type="multipart/form-data",
        )

        # Mock external job provider responses (simulating real Remotive/Arbeitnow JSON payloads)
        mock_live = {
            "jobs": [
                {
                    "external_id": "rem-101",
                    "source": "Remotive",
                    "title": "Junior Python Backend Developer (Fresher Friendly)",
                    "company": "RealCloud Ltd",
                    "location": "Remote",
                    "salary_text": "$50,000 - $65,000",
                    "salary_min": 50000.0,
                    "salary_max": 65000.0,
                    "employment_type": "full_time",
                    "experience_level": "fresher",
                    "is_remote": True,
                    "category": "Software Development",
                    "description": "Seeking a B.Tech / Bachelor's graduate skilled in Python, Flask, PostgreSQL, Docker, Redis, and Kubernetes.",
                    "required_skills": ["Python", "Flask", "PostgreSQL", "Docker", "Redis", "Kubernetes"],
                    "eligibility_requirements": {"min_years_experience": 0, "required_degrees": ["B.Tech", "Bachelor"], "min_cgpa": "7.0"},
                    "published_at": "2026-11-20T10:00:00Z",
                    "deadline_at": "",
                    "apply_url": "https://remotive.com/remote-jobs/software-dev/101",
                },
                {
                    "external_id": "arb-202",
                    "source": "Arbeitnow",
                    "title": "Senior Rust Systems Architect",
                    "company": "CoreSys GmbH",
                    "location": "Berlin, Germany",
                    "salary_text": "",
                    "salary_min": None,
                    "salary_max": None,
                    "employment_type": "full_time",
                    "experience_level": "senior",
                    "is_remote": False,
                    "category": "Systems",
                    "description": "Requires 7+ years of experience with Rust, C++, Kubernetes, and Linux.",
                    "required_skills": ["Rust", "C++", "Kubernetes", "Linux"],
                    "eligibility_requirements": {"min_years_experience": 7, "required_degrees": [], "min_cgpa": ""},
                    "published_at": "2026-11-18T10:00:00Z",
                    "deadline_at": "",
                    "apply_url": "https://www.arbeitnow.com/jobs/202",
                },
            ],
            "provider_status": [{"provider": "Remotive", "status": "ok", "count": 1}, {"provider": "Arbeitnow", "status": "ok", "count": 1}],
        }

        with mock.patch("services.job_providers.fetch_live_jobs", return_value=mock_live):
            r_jobs = self.client.get("/api/jobs/recommendations?refresh=true", headers=headers)
            self.assertEqual(r_jobs.status_code, 200, r_jobs.get_json())
            jobs = r_jobs.get_json()["jobs"]
            self.assertEqual(len(jobs), 2)
            # Ranked descending by compatibility_score
            self.assertGreaterEqual(jobs[0]["compatibility_score"], jobs[1]["compatibility_score"])
            self.assertEqual(jobs[0]["company"], "RealCloud Ltd")
            self.assertEqual(jobs[0]["apply_url"], "https://remotive.com/remote-jobs/software-dev/101")
            self.assertIn("Redis", jobs[0]["missing_skills"])

            # Filter remote
            r_remote = self.client.get("/api/jobs/recommendations?remote=true", headers=headers)
            self.assertEqual(len(r_remote.get_json()["jobs"]), 1)

            top_job_id = jobs[0]["job_id"]

            # Generate 4-week personalized roadmap ("PREPARE FOR THIS JOB")
            r_rm = self.client.post(
                "/api/roadmaps/generate",
                headers=headers,
                json={"job_id": top_job_id, "duration_weeks": 4},
            )
            self.assertEqual(r_rm.status_code, 201, r_rm.get_json())
            rm = r_rm.get_json()["roadmap"]
            self.assertEqual(rm["duration_weeks"], 4)
            self.assertIn("Python", rm["possessed_skills"])
            self.assertIn("Redis", rm["missing_skills"])
            self.assertTrue(len(rm["tasks"]) >= 16)
            self.assertIn("technical", rm["interview_prep"])
            self.assertIn("hr", rm["interview_prep"])
            self.assertIn("aptitude", rm["interview_prep"])
            self.assertIn("final_application", rm["interview_prep"])
            self.assertTrue(len(rm["mini_projects"]) >= 1)

            # Toggle first task completed -> readiness & progress update
            first_task_id = rm["tasks"][0]["id"]
            r_tog = self.client.patch(
                f"/api/roadmaps/{rm['id']}/tasks/{first_task_id}",
                headers=headers,
                json={"is_completed": True},
            )
            self.assertEqual(r_tog.status_code, 200)
            self.assertEqual(r_tog.get_json()["roadmap"]["progress"]["completed_tasks"], 1)

            # 3-score readiness assessment
            r_ready = self.client.get(f"/api/readiness?job_id={top_job_id}&roadmap_id={rm['id']}", headers=headers)
            self.assertEqual(r_ready.status_code, 200)
            scores = r_ready.get_json()["assessment"]["scores"]
            self.assertIn("resume_match_score", scores)
            self.assertIn("eligibility_score", scores)
            self.assertIn("preparation_readiness_score", scores)
            self.assertGreater(scores["preparation_readiness_score"], 0)

            # Regenerate roadmap as 8-week plan
            r_regen = self.client.post(
                f"/api/roadmaps/{rm['id']}/regenerate",
                headers=headers,
                json={"duration_weeks": 8},
            )
            self.assertEqual(r_regen.status_code, 200)
            self.assertEqual(r_regen.get_json()["roadmap"]["duration_weeks"], 8)

            # Application tracker CRUD
            r_app = self.client.post(
                "/api/applications",
                headers=headers,
                json={"job_id": top_job_id, "status": "Applied", "application_date": "2026-11-28", "notes": "Submitted via Remotive"},
            )
            self.assertEqual(r_app.status_code, 201)
            app_id = r_app.get_json()["application"]["id"]

            r_patch = self.client.patch(
                f"/api/applications/{app_id}",
                headers=headers,
                json={"status": "Interview Scheduled", "interview_date": "2026-12-05"},
            )
            self.assertEqual(r_patch.status_code, 200)
            self.assertEqual(r_patch.get_json()["application"]["status"], "Interview Scheduled")

            # Dashboard widget summary
            r_dash = self.client.get("/api/dashboard", headers=headers)
            self.assertEqual(r_dash.status_code, 200)
            dash = r_dash.get_json()["dashboard"]
            self.assertEqual(dash["applications_submitted"], 1)
            self.assertEqual(dash["upcoming_interviews_count"], 1)
            self.assertEqual(dash["recommended_jobs_count"], 2)

    # 5. Strict User Data Isolation
    def test_user_data_isolation(self):
        tok_a = self._register(name="Student A", email="a@example.com").get_json()["token"]
        tok_b = self._register(name="Student B", email="b@example.com").get_json()["token"]
        hdr_a = self._auth_header(tok_a)
        hdr_b = self._auth_header(tok_b)

        docx_bytes = make_docx_bytes(RICH_RESUME)
        an_a = self.client.post(
            "/api/analyze",
            headers=hdr_a,
            data={
                "resume": (io.BytesIO(docx_bytes), "a.docx"),
                "job_title": "Data Engineer",
                "job_description": "Python SQL PostgreSQL Airflow ETL pipeline engineering role.",
                "skip_live_jobs": "true",
            },
            content_type="multipart/form-data",
        ).get_json()["analysis"]

        rm_a = self.client.post(
            "/api/roadmaps/generate",
            headers=hdr_a,
            json={"analysis_id": an_a["id"], "duration_weeks": 4},
        ).get_json()["roadmap"]

        app_a = self.client.post(
            "/api/applications",
            headers=hdr_a,
            json={"company": "SecretCo", "job_role": "Backend Intern", "status": "Applied"},
        ).get_json()["application"]

        # Student B cannot view Student A's analysis, roadmap, or application
        self.assertEqual(self.client.get(f"/api/analysis/{an_a['id']}", headers=hdr_b).status_code, 403)
        self.assertEqual(self.client.delete(f"/api/analysis/{an_a['id']}", headers=hdr_b).status_code, 403)
        self.assertEqual(self.client.get(f"/api/roadmaps/{rm_a['id']}", headers=hdr_b).status_code, 404)
        self.assertEqual(self.client.patch(f"/api/applications/{app_a['id']}", headers=hdr_b, json={"status": "Rejected"}).status_code, 404)
        self.assertEqual(len(self.client.get("/api/analysis-history", headers=hdr_b).get_json()["analyses"]), 0)
        self.assertEqual(len(self.client.get("/api/roadmaps", headers=hdr_b).get_json()["roadmaps"]), 0)
        self.assertEqual(len(self.client.get("/api/applications", headers=hdr_b).get_json()["applications"]), 0)

    # 6. Job Provider Normalization (Adzuna, Remotive, Arbeitnow, The Muse)
    def test_job_provider_parsers(self):
        from services.job_providers import (
            fetch_adzuna_jobs,
            fetch_arbeitnow_jobs,
            fetch_remotive_jobs,
            fetch_themuse_jobs,
        )

        adzuna_payload = {
            "results": [
                {
                    "id": "991",
                    "title": "Software Engineer Intern",
                    "company": {"display_name": "CloudNova"},
                    "location": {"display_name": "Bengaluru, India"},
                    "salary_min": 25000,
                    "salary_max": 35000,
                    "contract_type": "contract",
                    "contract_time": "full_time",
                    "category": {"label": "IT Jobs"},
                    "description": "<p>Python, SQL, and Git internship for B.Tech students.</p>",
                    "created": "2026-11-21T08:00:00Z",
                    "redirect_url": "https://adzuna.example/job/991",
                }
            ]
        }
        remotive_payload = {
            "jobs": [
                {
                    "id": 442,
                    "title": "Junior React Developer",
                    "company_name": "RemoteLab",
                    "candidate_required_location": "Worldwide",
                    "salary": "$45k - $60k",
                    "job_type": "full_time",
                    "category": "Software Development",
                    "description": "<div>React, TypeScript, Tailwind CSS</div>",
                    "publication_date": "2026-11-22",
                    "url": "https://remotive.example/job/442",
                    "tags": ["React", "TypeScript"],
                }
            ]
        }
        arbeitnow_payload = {
            "data": [
                {
                    "slug": "backend-fresher-12",
                    "title": "Backend Developer Fresher",
                    "company_name": "EuroTech",
                    "location": "Remote",
                    "remote": True,
                    "tags": ["Python", "Docker"],
                    "job_types": ["full time"],
                    "description": "<p>Flask and PostgreSQL APIs.</p>",
                    "created_at": 1763700000,
                    "url": "https://arbeitnow.example/job/12",
                }
            ]
        }
        themuse_payload = {
            "results": [
                {
                    "id": 778,
                    "name": "Entry Level Data Analyst",
                    "company": {"name": "InsightCo"},
                    "locations": [{"name": "New York, NY"}],
                    "levels": [{"name": "Entry Level"}],
                    "categories": [{"name": "Data Science"}],
                    "contents": "<p>SQL, Python, Pandas.</p>",
                    "publication_date": "2026-11-20T00:00:00Z",
                    "refs": {"landing_page": "https://themuse.example/job/778"},
                }
            ]
        }

        with mock.patch("services.job_providers._http_get_json", return_value=adzuna_payload):
            aj = fetch_adzuna_jobs("id", "key")
            self.assertEqual(len(aj), 1)
            self.assertEqual(aj[0]["source"], "Adzuna")
            self.assertEqual(aj[0]["employment_type"], "internship")
            self.assertIn("Python", aj[0]["required_skills"])

        with mock.patch("services.job_providers._http_get_json", return_value=remotive_payload):
            rj = fetch_remotive_jobs()
            self.assertEqual(rj[0]["source"], "Remotive")
            self.assertTrue(rj[0]["is_remote"])
            self.assertIn("React", rj[0]["required_skills"])

        with mock.patch("services.job_providers._http_get_json", return_value=arbeitnow_payload):
            bj = fetch_arbeitnow_jobs()
            self.assertEqual(bj[0]["source"], "Arbeitnow")
            self.assertEqual(bj[0]["experience_level"], "fresher")

        with mock.patch("services.job_providers._http_get_json", return_value=themuse_payload):
            mj = fetch_themuse_jobs()
            self.assertEqual(mj[0]["source"], "The Muse")
            self.assertIn("SQL", mj[0]["required_skills"])


if __name__ == "__main__":
    unittest.main()
