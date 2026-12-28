"""HTTP and server error handlers with structured logging."""

from __future__ import annotations

import logging

from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError

from app.extensions import db
from app.logging_config import log_event

logger = logging.getLogger("shopsphere.errors")


def _wants_json() -> bool:
    return request.path.startswith("/api/") or (
        request.accept_mimetypes.best == "application/json"
    )


def register_error_handlers(app: Flask) -> None:
    """Attach HTML and JSON error handlers to the Flask app."""

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        log_event(
            logger,
            logging.WARNING,
            "csrf_validation_failed",
            "Request rejected due to missing or invalid CSRF token.",
            description=error.description,
        )
        if _wants_json():
            return jsonify({"success": False, "error": "Invalid or expired security token."}), 400
        return render_template("errors/400.html", message="Your security session expired. Please refresh and try again."), 400

    @app.errorhandler(400)
    def handle_400(error):
        log_event(logger, logging.WARNING, "http_400", "Bad request encountered.", error=str(error))
        if _wants_json():
            return jsonify({"success": False, "error": "Bad request."}), 400
        return render_template("errors/400.html", message="We could not process that request."), 400

    @app.errorhandler(403)
    def handle_403(error):
        log_event(logger, logging.WARNING, "http_403", "Forbidden access attempt.", error=str(error))
        if _wants_json():
            return jsonify({"success": False, "error": "Access forbidden."}), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def handle_404(error):
        log_event(logger, logging.INFO, "http_404", "Requested resource not found.")
        if _wants_json():
            return jsonify({"success": False, "error": "Resource not found."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def handle_500(error):
        db.session.rollback()
        logger.exception("Unhandled internal server error.")
        log_event(
            logger,
            logging.ERROR,
            "http_500",
            "Unhandled server exception occurred.",
            error=str(error),
        )
        if _wants_json():
            return jsonify({"success": False, "error": "An unexpected server error occurred."}), 500
        return render_template("errors/500.html"), 500
