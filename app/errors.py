"""One JSON error shape for every failure (Week 3): {"code", "message", "details"}."""
from flask import current_app, jsonify
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status, code, message, details=None):
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details or []


def not_found(what):
    return ApiError(404, "not_found", f"{what} not found.")


def forbidden():
    return ApiError(403, "forbidden", "You do not have permission to perform this action.")


_HTTP_CODES = {400: "bad_request", 401: "authentication_required", 403: "forbidden", 404: "not_found",
               405: "method_not_allowed", 413: "payload_too_large", 415: "unsupported_media_type"}


def _body(code, message, details=None):
    return jsonify(code=code, message=message, details=details or [])


def register(app):
    @app.errorhandler(ApiError)
    def api_error(e):
        return _body(e.code, e.message, e.details), e.status

    @app.errorhandler(HTTPException)
    def http_error(e):  # Flask's own 404/405/... get the same shape
        headers = {"Allow": ", ".join(sorted(e.valid_methods))} if getattr(e, "valid_methods", None) else {}
        return _body(_HTTP_CODES.get(e.code, "http_error"), e.description), e.code, headers

    @app.errorhandler(Exception)
    def unexpected(e):
        current_app.logger.exception("Unhandled error")  # traceback stays in the server log
        return _body("internal_error", "An unexpected error occurred."), 500
