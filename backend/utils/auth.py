"""Authentication, password hashing, token verification, and route protection helpers."""
from datetime import datetime, timedelta, timezone
from functools import wraps
import hashlib
import re
import smtplib
from email.message import EmailMessage
from typing import Any, Callable, Dict, Optional, Tuple
import uuid

from flask import current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from utils.errors import ApiError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_email(email: str) -> str:
    cleaned = (email or "").strip().lower()
    if not cleaned or len(cleaned) > 254 or not EMAIL_RE.match(cleaned):
        raise ApiError("Please provide a valid email address.", 400, "invalid_email")
    return cleaned


def validate_password(password: str) -> str:
    if not password or len(password) < 8:
        raise ApiError("Password must be at least 8 characters long.", 400, "weak_password")
    if len(password) > 128:
        raise ApiError("Password must be 128 characters or fewer.", 400, "weak_password")
    return password


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)


def hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _serializer(secret_key: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(secret_key, salt="skillscope-auth-session")


def issue_session_token(user_id: str, db: Any, cfg: Dict[str, Any]) -> Tuple[str, str]:
    jti = uuid.uuid4().hex
    max_age = int(cfg.get("TOKEN_EXPIRY_SECONDS", 7 * 24 * 3600))
    expires_at = (datetime.now(timezone.utc) + timedelta(seconds=max_age)).isoformat()
    db.create_session(user_id, jti, expires_at)
    token = _serializer(cfg["SECRET_KEY"]).dumps({"uid": user_id, "jti": jti})
    return token, expires_at


def extract_bearer_or_cookie_token(cfg: Dict[str, Any]) -> Optional[str]:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        tok = auth_header[7:].strip()
        if tok:
            return tok
    cookie_name = cfg.get("SESSION_COOKIE_NAME", "skillscope_session")
    cookie_tok = request.cookies.get(cookie_name)
    if cookie_tok:
        return cookie_tok.strip()
    return None


def resolve_user_from_request() -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    cfg = current_app.config
    db = cfg["DB"]
    token = extract_bearer_or_cookie_token(cfg)
    if not token:
        return None, None
    try:
        payload = _serializer(cfg["SECRET_KEY"]).loads(
            token, max_age=int(cfg.get("TOKEN_EXPIRY_SECONDS", 7 * 24 * 3600))
        )
    except (BadSignature, SignatureExpired):
        return None, None

    uid = payload.get("uid")
    jti = payload.get("jti")
    if not uid or not jti:
        return None, None
    if not db.is_session_active(jti):
        return None, None
    user = db.get_user_by_id(uid)
    if not user or not user.get("is_active", 1):
        return None, None
    return user, jti


def get_optional_user() -> Optional[Dict[str, Any]]:
    if hasattr(g, "current_user"):
        return g.current_user
    user, jti = resolve_user_from_request()
    g.current_user = user
    g.current_jti = jti
    return user


def require_auth(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any):
        user = get_optional_user()
        if not user:
            raise ApiError("Authentication required. Please sign in to continue.", 401, "unauthorized")
        return fn(*args, **kwargs)

    return wrapper


def public_user_dict(user: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "created_at": user.get("created_at"),
    }


def send_reset_email(to_email: str, reset_url: str, cfg: Dict[str, Any]) -> bool:
    host = cfg.get("SMTP_HOST", "")
    if not host:
        return False
    msg = EmailMessage()
    msg["Subject"] = "SkillScope Password Reset"
    msg["From"] = cfg.get("SMTP_FROM", "noreply@skillscope.app")
    msg["To"] = to_email
    msg.set_content(
        f"Hello,\n\nWe received a request to reset your SkillScope password.\n"
        f"Use the link below within 30 minutes to set a new password:\n\n{reset_url}\n\n"
        f"If you did not request this, you can safely ignore this email.\n"
    )
    with smtplib.SMTP(host, int(cfg.get("SMTP_PORT", 587)), timeout=10) as smtp:
        smtp.starttls()
        if cfg.get("SMTP_USER"):
            smtp.login(cfg["SMTP_USER"], cfg.get("SMTP_PASSWORD", ""))
        smtp.send_message(msg)
    return True
