"""One JSON error shape for every failure (Week 3).

    {"code": "validation_error",
     "message": "One or more fields failed validation.",
     "details": [{"field": "email", "issue": "invalid_format"}]}

- code: stable and machine-readable, clients can branch on it.
- message: human-readable, for logs and debugging.
- details: optional list pointing at exactly what failed.

Routes and services raise ApiError (or a subclass); Flask's own errors
(unknown route, wrong method, malformed JSON) and unexpected crashes are
converted to the same shape here, so no endpoint invents its own format.
"""

from flask import current_app, jsonify
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    status_code = 400
    code = "bad_request"
    message = "The request could not be processed."

    def __init__(self, message=None, *, code=None, details=None, status_code=None):
        super().__init__(message or self.message)
        self.message = message or self.message
        self.code = code or self.code
        self.details = details or []
        if status_code is not None:
            self.status_code = status_code


class BadRequestError(ApiError):
    status_code = 400
    code = "bad_request"
    message = "The request body is missing or is not valid JSON."


class AuthenticationError(ApiError):
    status_code = 401
    code = "authentication_required"
    message = "Authentication is required."


class ForbiddenError(ApiError):
    status_code = 403
    code = "forbidden"
    message = "You do not have permission to perform this action."


class NotFoundError(ApiError):
    status_code = 404
    code = "not_found"
    message = "The requested resource was not found."


class ConflictError(ApiError):
    status_code = 409
    code = "conflict"
    message = "The request conflicts with the current state of the resource."


class ValidationError(ApiError):
    status_code = 422
    code = "validation_error"
    message = "One or more fields failed validation."


# Codes for errors Flask/Werkzeug raises on its own.
_HTTP_CODES = {
    400: "bad_request",
    401: "authentication_required",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    415: "unsupported_media_type",
    422: "validation_error",
    429: "too_many_requests",
}


def error_response(status_code, code, message, details=None):
    body = {"code": code, "message": message, "details": details or []}
    response = jsonify(body)
    response.status_code = status_code
    return response


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return error_response(err.status_code, err.code, err.message, err.details)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err):
        code = _HTTP_CODES.get(err.code, "http_error")
        if err.code == 400:
            # e.g. request.get_json() on a malformed body
            message = BadRequestError.message
        elif err.code == 404:
            message = NotFoundError.message
        elif err.code == 405:
            message = "This HTTP method is not allowed on this endpoint."
        else:
            message = err.description or err.name
        response = error_response(err.code, code, message)
        if err.code == 405 and getattr(err, "valid_methods", None):
            response.headers["Allow"] = ", ".join(sorted(err.valid_methods))
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        # Full traceback goes to the server log only; the client never sees
        # internals (stack traces, SQL, file paths).
        current_app.logger.exception("Unhandled error: %s", err)
        return error_response(500, "internal_error", "An unexpected error occurred.")
