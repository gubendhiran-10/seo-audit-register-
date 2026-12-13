"""Flask application and REST API for the SEO Audit Register."""

from __future__ import annotations

import os
import re
from typing import Any
from urllib.parse import urlparse

from flask import Flask, jsonify, render_template, request, session
from werkzeug.exceptions import HTTPException

from database import (
    ALLOWED_CATEGORIES,
    ALLOWED_PRIORITIES,
    ALLOWED_STATUSES,
    DEFAULT_DB_PATH,
    create_issue,
    delete_issue,
    get_dashboard_stats,
    get_issue_by_id,
    init_db,
    list_issues,
    mark_issue_fixed,
    update_issue,
)

ALLOWED_ROLES = ("auditor", "viewer")
URL_HOSTNAME_RE = re.compile(r"^[A-Za-z0-9.-]+$")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_single_line(value: Any) -> str:
    """Trim whitespace and strip control characters from single-line strings."""
    if not isinstance(value, str):
        return ""
    cleaned = CONTROL_CHARS_RE.sub("", value).replace("\r", " ").replace("\n", " ")
    return " ".join(cleaned.split())


def _sanitize_multiline(value: Any) -> str:
    """Trim whitespace and strip dangerous control characters while preserving newlines."""
    if not isinstance(value, str):
        return ""
    cleaned = CONTROL_CHARS_RE.sub("", value).replace("\r\n", "\n").replace("\r", "\n")
    return cleaned.strip()


def validate_url(raw_url: str) -> tuple[bool, str]:
    """Validate that a URL uses http/https and has a well-formed host."""
    if not raw_url:
        return False, "Page URL is required."
    if len(raw_url) > 500:
        return False, "Page URL must not exceed 500 characters."
    if any(ch.isspace() for ch in raw_url):
        return False, "Page URL must not contain spaces."

    parsed = urlparse(raw_url)
    if parsed.scheme.lower() not in ("http", "https"):
        return False, "Page URL must start with http:// or https://."
    if not parsed.netloc or not parsed.hostname:
        return False, "Page URL must include a valid domain name."

    hostname = parsed.hostname
    if not URL_HOSTNAME_RE.match(hostname):
        return False, "Page URL contains invalid hostname characters."
    if hostname != "localhost" and ("." not in hostname or hostname.startswith(".") or hostname.endswith(".")):
        return False, "Page URL must include a valid domain (e.g., https://example.com/page)."

    return True, ""


def validate_issue_payload(payload: Any) -> tuple[dict[str, str], dict[str, str]]:
    """Validate and sanitize incoming issue JSON data."""
    if not isinstance(payload, dict):
        return {}, {"_form": "Invalid request payload. Expected a JSON object."}

    page_url = _sanitize_single_line(payload.get("page_url"))
    issue_title = _sanitize_single_line(payload.get("issue_title"))
    description = _sanitize_multiline(payload.get("description"))
    category = _sanitize_single_line(payload.get("category"))
    priority = _sanitize_single_line(payload.get("priority"))
    status = _sanitize_single_line(payload.get("status"))

    errors: dict[str, str] = {}

    url_ok, url_err = validate_url(page_url)
    if not url_ok:
        errors["page_url"] = url_err

    if not issue_title:
        errors["issue_title"] = "Issue title is required."
    elif len(issue_title) < 3:
        errors["issue_title"] = "Issue title must be at least 3 characters."
    elif len(issue_title) > 150:
        errors["issue_title"] = "Issue title must not exceed 150 characters."

    if not description:
        errors["description"] = "Issue description is required."
    elif len(description) < 5:
        errors["description"] = "Issue description must be at least 5 characters."
    elif len(description) > 2000:
        errors["description"] = "Issue description must not exceed 2000 characters."

    if category not in ALLOWED_CATEGORIES:
        errors["category"] = "Please select a valid SEO issue category."

    if priority not in ALLOWED_PRIORITIES:
        errors["priority"] = "Priority must be Low, Medium, High, or Critical."

    if status not in ALLOWED_STATUSES:
        errors["status"] = "Status must be Pending, In Progress, or Fixed."

    cleaned = {
        "page_url": page_url,
        "issue_title": issue_title,
        "description": description,
        "category": category,
        "priority": priority,
        "status": status,
    }
    return cleaned, errors


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Application factory for SEO Audit Register."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", "seo-audit-register-local-prototype-key"),
        DATABASE=DEFAULT_DB_PATH,
        SEED_DATABASE=True,
    )

    if test_config:
        app.config.update(test_config)

    init_db(db_path=app.config["DATABASE"], seed=app.config["SEED_DATABASE"])

    def get_current_role() -> str:
        header_role = (request.headers.get("X-User-Role") or "").strip().lower()
        if header_role in ALLOWED_ROLES:
            return header_role
        sess_role = (session.get("role") or "auditor").strip().lower()
        return sess_role if sess_role in ALLOWED_ROLES else "auditor"

    def require_auditor_role():
        if get_current_role() != "auditor":
            return (
                jsonify(
                    {
                        "error": (
                            "Access denied: Read-Only Viewer role cannot create, edit, "
                            "fix, or delete SEO issues. Switch to SEO Auditor role."
                        )
                    }
                ),
                403,
            )
        return None

    def db_path() -> str:
        return app.config["DATABASE"]

    # ------------------------------------------------------------------
    # Page Routes
    # ------------------------------------------------------------------

    @app.get("/")
    def index_page():
        return render_template(
            "index.html",
            categories=ALLOWED_CATEGORIES,
            priorities=ALLOWED_PRIORITIES,
            statuses=ALLOWED_STATUSES,
            current_role=get_current_role(),
            active_page="dashboard",
        )

    @app.get("/add")
    def add_issue_page():
        return render_template(
            "add_issue.html",
            categories=ALLOWED_CATEGORIES,
            priorities=ALLOWED_PRIORITIES,
            statuses=ALLOWED_STATUSES,
            current_role=get_current_role(),
            active_page="add",
        )

    @app.get("/edit/<int:issue_id>")
    def edit_issue_page(issue_id: int):
        issue = get_issue_by_id(issue_id, db_path=db_path())
        return render_template(
            "edit_issue.html",
            issue=issue,
            issue_id=issue_id,
            categories=ALLOWED_CATEGORIES,
            priorities=ALLOWED_PRIORITIES,
            statuses=ALLOWED_STATUSES,
            current_role=get_current_role(),
            active_page="issues",
        )

    # ------------------------------------------------------------------
    # Role Switcher API (Lightweight RBAC Demo)
    # ------------------------------------------------------------------

    @app.get("/api/role")
    def api_get_role():
        return jsonify({"role": get_current_role()}), 200

    @app.post("/api/role")
    def api_set_role():
        payload = request.get_json(silent=True) or {}
        role = _sanitize_single_line(payload.get("role")).lower()
        if role not in ALLOWED_ROLES:
            return jsonify({"error": "Invalid role. Choose 'auditor' or 'viewer'."}), 400
        session["role"] = role
        return jsonify({"role": role, "message": f"Switched role to {role.title()}."}), 200

    # ------------------------------------------------------------------
    # SEO Issues REST API
    # ------------------------------------------------------------------

    @app.get("/api/issues")
    def api_list_issues():
        search = _sanitize_single_line(request.args.get("search", ""))
        status = _sanitize_single_line(request.args.get("status", ""))
        priority = _sanitize_single_line(request.args.get("priority", ""))
        category = _sanitize_single_line(request.args.get("category", ""))

        if status and status not in ALLOWED_STATUSES:
            return jsonify({"error": "Invalid status filter."}), 400
        if priority and priority not in ALLOWED_PRIORITIES:
            return jsonify({"error": "Invalid priority filter."}), 400
        if category and category not in ALLOWED_CATEGORIES:
            return jsonify({"error": "Invalid category filter."}), 400

        issues = list_issues(
            db_path=db_path(),
            search=search,
            status=status,
            priority=priority,
            category=category,
        )
        return jsonify({"issues": issues, "count": len(issues)}), 200

    @app.get("/api/issues/<int:issue_id>")
    def api_get_issue(issue_id: int):
        issue = get_issue_by_id(issue_id, db_path=db_path())
        if issue is None:
            return jsonify({"error": f"SEO issue #{issue_id} was not found."}), 404
        return jsonify({"issue": issue}), 200

    @app.post("/api/issues")
    def api_create_issue():
        denied = require_auditor_role()
        if denied:
            return denied

        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"error": "Request body must be valid JSON."}), 400

        cleaned, errors = validate_issue_payload(payload)
        if errors:
            return jsonify({"error": "Validation failed. Please check the form fields.", "errors": errors}), 400

        created = create_issue(cleaned, db_path=db_path())
        return jsonify({"message": "SEO issue recorded successfully.", "issue": created}), 201

    @app.put("/api/issues/<int:issue_id>")
    def api_update_issue(issue_id: int):
        denied = require_auditor_role()
        if denied:
            return denied

        existing = get_issue_by_id(issue_id, db_path=db_path())
        if existing is None:
            return jsonify({"error": f"SEO issue #{issue_id} was not found."}), 404

        payload = request.get_json(silent=True)
        if payload is None:
            return jsonify({"error": "Request body must be valid JSON."}), 400

        cleaned, errors = validate_issue_payload(payload)
        if errors:
            return jsonify({"error": "Validation failed. Please check the form fields.", "errors": errors}), 400

        updated = update_issue(issue_id, cleaned, db_path=db_path())
        return jsonify({"message": f"SEO issue #{issue_id} updated successfully.", "issue": updated}), 200

    @app.patch("/api/issues/<int:issue_id>/fix")
    def api_fix_issue(issue_id: int):
        denied = require_auditor_role()
        if denied:
            return denied

        existing = get_issue_by_id(issue_id, db_path=db_path())
        if existing is None:
            return jsonify({"error": f"SEO issue #{issue_id} was not found."}), 404

        fixed = mark_issue_fixed(issue_id, db_path=db_path())
        return jsonify({"message": f"Issue #{issue_id} marked as Fixed.", "issue": fixed}), 200

    @app.delete("/api/issues/<int:issue_id>")
    def api_delete_issue(issue_id: int):
        denied = require_auditor_role()
        if denied:
            return denied

        deleted = delete_issue(issue_id, db_path=db_path())
        if not deleted:
            return jsonify({"error": f"SEO issue #{issue_id} was not found."}), 404
        return jsonify({"message": f"SEO issue #{issue_id} deleted successfully."}), 200

    @app.get("/api/dashboard")
    def api_dashboard():
        stats = get_dashboard_stats(db_path=db_path())
        return jsonify(stats), 200

    # ------------------------------------------------------------------
    # Safe Error Handling
    # ------------------------------------------------------------------

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        if request.path.startswith("/api/"):
            return jsonify({"error": exc.description or exc.name}), exc.code
        return (
            render_template(
                "index.html",
                categories=ALLOWED_CATEGORIES,
                priorities=ALLOWED_PRIORITIES,
                statuses=ALLOWED_STATUSES,
                current_role=get_current_role(),
                active_page="dashboard",
            ),
            exc.code,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_exception(_exc: Exception):
        if request.path.startswith("/api/"):
            return jsonify({"error": "An unexpected server error occurred."}), 500
        return "An unexpected server error occurred.", 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
