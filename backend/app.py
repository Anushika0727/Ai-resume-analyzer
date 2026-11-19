"""SkillScope Flask backend entry point."""
import os
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from config import Config
from models.database import Database
from routes import analysis, health, resume
from utils.errors import ApiError


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    # Initialize SQLite database
    app.config["DB"] = Database(app.config["DB_PATH"])

    # Setup CORS for frontend
    allowed_origins = list(
        set(app.config.get("ALLOWED_ORIGINS", []) + ["http://localhost:3000", "http://127.0.0.1:3000"])
    )
    CORS(
        app,
        resources={r"/api/*": {"origins": allowed_origins}},
        supports_credentials=True,
    )

    app.register_blueprint(health.bp)
    app.register_blueprint(resume.bp)
    app.register_blueprint(analysis.bp)

    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return jsonify({"success": False, "error": err.message, "code": err.code}), err.status

    @app.errorhandler(413)
    def too_large(_):
        mb = app.config["MAX_UPLOAD_MB"]
        return jsonify({"success": False, "error": f"The upload is larger than the {mb} MB limit.", "code": "file_too_large"}), 413

    @app.errorhandler(HTTPException)
    def handle_http(err: HTTPException):
        return jsonify({"success": False, "error": err.description, "code": err.name.lower().replace(" ", "_")}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        app.logger.exception("Unhandled error")
        return jsonify({"success": False, "error": "Something went wrong on the server. Please try again.", "code": "server_error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5001"))
    host = os.getenv("HOST", "0.0.0.0")
    app.run(host=host, port=port, debug=False)
