"""Authentication routes: register, login, logout, password reset, current user."""
from datetime import datetime, timedelta, timezone
import secrets

from flask import Blueprint, current_app, g, jsonify, make_response, request

from utils.auth import (
    get_optional_user,
    hash_password,
    hash_reset_token,
    issue_session_token,
    public_user_dict,
    require_auth,
    send_reset_email,
    validate_email,
    validate_password,
    verify_password,
)
from utils.errors import ApiError

bp = Blueprint("auth", __name__)


def _attach_session_cookie(response, token: str):
    cfg = current_app.config
    response.set_cookie(
        cfg["SESSION_COOKIE_NAME"],
        token,
        max_age=int(cfg["TOKEN_EXPIRY_SECONDS"]),
        httponly=True,
        secure=bool(cfg["COOKIE_SECURE"]),
        samesite=cfg["COOKIE_SAMESITE"],
        path="/",
    )
    return response


@bp.post("/api/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    if len(full_name) < 2:
        raise ApiError("Full name must be at least 2 characters.", 400, "invalid_name")
    email = validate_email(str(data.get("email", "")))
    password = validate_password(str(data.get("password", "")))

    cfg = current_app.config
    db = cfg["DB"]
    if db.get_user_by_email(email):
        raise ApiError("An account with this email already exists.", 409, "email_exists")

    user = db.create_user(email=email, password_hash=hash_password(password), full_name=full_name)
    token, expires_at = issue_session_token(user["id"], db, cfg)
    profile = db.get_profile(user["id"])

    resp = make_response(
        jsonify(
            {
                "success": True,
                "token": token,
                "expires_at": expires_at,
                "user": public_user_dict(user),
                "profile": profile,
            }
        ),
        201,
    )
    return _attach_session_cookie(resp, token)


@bp.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email = validate_email(str(data.get("email", "")))
    password = str(data.get("password", ""))
    if not password:
        raise ApiError("Password is required.", 400, "missing_password")

    cfg = current_app.config
    db = cfg["DB"]
    user = db.get_user_by_email(email)
    if not user or not verify_password(user["password_hash"], password):
        raise ApiError("Invalid email or password.", 401, "invalid_credentials")
    if not user.get("is_active", 1):
        raise ApiError("This account is disabled.", 403, "account_disabled")

    token, expires_at = issue_session_token(user["id"], db, cfg)
    profile = db.get_profile(user["id"])

    resp = make_response(
        jsonify(
            {
                "success": True,
                "token": token,
                "expires_at": expires_at,
                "user": public_user_dict(user),
                "profile": profile,
            }
        ),
        200,
    )
    return _attach_session_cookie(resp, token)


@bp.post("/api/auth/logout")
def logout():
    cfg = current_app.config
    db = cfg["DB"]
    get_optional_user()
    if getattr(g, "current_jti", None):
        db.revoke_session(g.current_jti)
    resp = make_response(jsonify({"success": True, "message": "Signed out securely."}), 200)
    resp.delete_cookie(cfg["SESSION_COOKIE_NAME"], path="/")
    return resp


@bp.get("/api/auth/me")
@require_auth
def me():
    db = current_app.config["DB"]
    user = g.current_user
    profile = db.get_profile(user["id"])
    return jsonify({"success": True, "user": public_user_dict(user), "profile": profile})


@bp.post("/api/auth/forgot-password")
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = validate_email(str(data.get("email", "")))

    cfg = current_app.config
    db = cfg["DB"]
    user = db.get_user_by_email(email)

    payload = {
        "success": True,
        "message": "If an account exists for that email, a password reset link has been generated.",
    }

    if user:
        raw_token = secrets.token_urlsafe(32)
        expires_at = (
            datetime.now(timezone.utc) + timedelta(seconds=int(cfg.get("RESET_TOKEN_EXPIRY_SECONDS", 1800)))
        ).isoformat()
        db.create_password_reset_token(user["id"], hash_reset_token(raw_token), expires_at)

        reset_url = f"{cfg['FRONTEND_URL'].rstrip('/')}/forgot-password?token={raw_token}"
        sent = False
        try:
            sent = send_reset_email(user["email"], reset_url, cfg)
        except Exception:
            current_app.logger.exception("Failed to send password reset email")

        if not sent and cfg.get("ALLOW_DEV_RESET_TOKEN"):
            payload["dev_reset_token"] = raw_token
            payload["reset_url"] = reset_url

    return jsonify(payload), 200


@bp.post("/api/auth/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    raw_token = str(data.get("token", "")).strip()
    new_password = validate_password(str(data.get("new_password", "")))
    if not raw_token:
        raise ApiError("Reset token is required.", 400, "missing_token")

    db = current_app.config["DB"]
    reset_rec = db.get_valid_password_reset_token(hash_reset_token(raw_token))
    if not reset_rec:
        raise ApiError("This password reset token is invalid or has expired.", 400, "invalid_reset_token")

    db.update_user_password(reset_rec["user_id"], hash_password(new_password))
    db.mark_password_reset_used(reset_rec["id"])
    db.revoke_all_user_sessions(reset_rec["user_id"])

    return jsonify({"success": True, "message": "Your password has been reset. You can now sign in."}), 200


@bp.post("/api/auth/change-password")
@require_auth
def change_password():
    data = request.get_json(silent=True) or {}
    current_pw = str(data.get("current_password", ""))
    new_pw = validate_password(str(data.get("new_password", "")))
    user = g.current_user
    if not verify_password(user["password_hash"], current_pw):
        raise ApiError("Current password is incorrect.", 400, "invalid_current_password")
    db = current_app.config["DB"]
    db.update_user_password(user["id"], hash_password(new_pw))
    return jsonify({"success": True, "message": "Password updated successfully."}), 200
