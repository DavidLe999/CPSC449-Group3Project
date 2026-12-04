"""JSON request parsing and input validation (Week 3)."""

import re

from flask import request

from app.errors import ApiError


def json_body():
    """Require a valid JSON object in the request body."""
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        raise ApiError(
            400,
            "bad_request",
            "Request body must be a valid JSON object."
        )

    return data


class Fields:
    """Validate fields and collect all validation errors."""

    def __init__(self, data):
        self.data = data
        self.values = {}
        self.details = []

    def _error(self, field, issue):
        self.details.append({
            "field": field,
            "issue": issue
        })

    def email(self, field):
        value = self.data.get(field)

        if not isinstance(value, str):
            self._error(field, "invalid_email")
            return self

        value = value.strip().lower()

        if (
            len(value) > 254
            or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+", value
            )
        ):
            self._error(field, "invalid_email")
        else:
            self.values[field] = value

        return self

    def string(self, field, max_length):
        value = self.data.get(field)

        if not isinstance(value, str) or not value.strip():
            self._error(field, "required")
        elif len(value.strip()) > max_length:
            self._error(field, "too_long")
        else:
            self.values[field] = value.strip()

        return self

    def password(self, field, min_length):
        value = self.data.get(field)

        if not isinstance(value, str):
            self._error(field, "required")
        elif len(value) < min_length:
            self._error(field, "too_short")
        else:
            self.values[field] = value

        return self

    def done(self):
        """Raise one error containing every invalid field."""
        if self.details:
            raise ApiError(
                422,
                "validation_error",
                "One or more fields are invalid.",
                self.details
            )

        return self.values
