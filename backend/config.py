"""Central configuration, read from environment variables (see .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    ENV = os.getenv("FLASK_ENV", os.getenv("ENV", "development"))
    SECRET_KEY = os.getenv("SECRET_KEY") or os.getenv("JWT_SECRET") or "dev-skillscope-local-secret-key-change-in-production"
    TOKEN_EXPIRY_SECONDS = int(os.getenv("TOKEN_EXPIRY_SECONDS", str(7 * 24 * 3600)))
    RESET_TOKEN_EXPIRY_SECONDS = int(os.getenv("RESET_TOKEN_EXPIRY_SECONDS", "1800"))
    ALLOW_DEV_RESET_TOKEN = os.getenv("ALLOW_DEV_RESET_TOKEN", "true" if ENV != "production" else "false").lower() == "true"

    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "5"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024
    UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "uploads"))
    ALLOWED_ORIGINS = [
        o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()
    ]
    ALLOWED_EXTENSIONS = {"pdf", "docx"}
    # Minimum characters of extracted text before a file is treated as unreadable/scanned
    MIN_RESUME_CHARS = 50

    DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "skillscope.db"))
    DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

    # Cookie settings
    SESSION_COOKIE_NAME = os.getenv("SESSION_COOKIE_NAME", "skillscope_session")
    COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true" if ENV == "production" else "false").lower() == "true"
    COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "None" if ENV == "production" else "Lax")

    # External legitimate job API credentials (optional for Adzuna; public providers work without keys)
    ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "").strip()
    ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "").strip()
    ADZUNA_COUNTRY = os.getenv("ADZUNA_COUNTRY", "in").strip() or "in"
    THEMUSE_API_KEY = os.getenv("THEMUSE_API_KEY", "").strip()
    JOB_FETCH_TIMEOUT_SECONDS = int(os.getenv("JOB_FETCH_TIMEOUT_SECONDS", "12"))

    # Optional SMTP settings for password reset emails
    SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "").strip()
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
    SMTP_FROM = os.getenv("SMTP_FROM", "noreply@skillscope.app").strip()
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000").strip()
