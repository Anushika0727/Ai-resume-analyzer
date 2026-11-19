from flask import Blueprint, jsonify

bp = Blueprint("health", __name__)


@bp.get("/api/health")
def health():
    return jsonify({"success": True, "status": "ok", "service": "skillscope-backend"})
