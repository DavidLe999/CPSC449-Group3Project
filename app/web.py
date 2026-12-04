"""JSON request parsing and input validation (Week 3)."""

import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from flask import current_app, jsonify, request

from app.db import query
from app.errors import ApiError

MAX_ID = 2**31 - 1  # largest MySQL INT


def invalid(details):
    return ApiError(422, "validation_error", "One or more fields are invalid.", details)


def public(body):
    """Mark a public catalog response as cacheable for a minute."""
    response = jsonify(body)
    response.headers["Cache-Control"] = "public, max-age=60"
    return response


def paginate(sql, args=()):
    """Run a SELECT one page at a time, using ?page= and ?limit=."""
    values, errors = {}, []
    for name, default, maximum in (("limit", current_app.config["DEFAULT_PAGE_LIMIT"],
                                    current_app.config["MAX_PAGE_LIMIT"]),
                                   ("page", 1, MAX_ID)):
        raw = request.args.get(name, str(default))
        if re.fullmatch(r"[0-9]{1,10}", raw) and 1 <= int(raw) <= maximum:
            values[name] = int(raw)
        else:
            errors.append({"field": name, "issue": f"must_be_between_1_and_{maximum}"})
    if errors:
        raise invalid(errors)
    limit, page = values["limit"], values["page"]
    total = query(f"SELECT COUNT(*) AS n FROM ({sql}) AS counted", args or None, one=True)["n"]
    rows = query(f"{sql} LIMIT %s OFFSET %s", (*args, limit, (page - 1) * limit))

    def link(number):
        params = {**request.args.to_dict(), "limit": limit, "page": number}
        return f"{request.path}?{urlencode(params)}"

    return {"data": rows, "total": total, "page": page, "limit": limit,
            "next": link(page + 1) if page * limit < total else None,
            "prev": link(page - 1) if page > 1 else None}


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

    def __init__(self, data, partial=False):
        self.partial = partial  # PATCH: only the fields that were sent are checked
        self.data = data
        self.values = {}
        self.details = []

    def _error(self, field, issue):
        self.details.append({
            "field": field,
            "issue": issue
        })

    def _skip(self, field):
        return self.partial and field not in self.data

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

    def string(self, field, max_length, required=True, nullable=False):
        if self._skip(field) or (not required and field not in self.data):
            return self

        value = self.data.get(field)

        if value is None and nullable:
            self.values[field] = None
        elif not isinstance(value, str) or not value.strip():
            self._error(field, "required")
        elif len(value.strip()) > max_length:
            self._error(field, "too_long")
        else:
            self.values[field] = value.strip()

        return self

    def integer(self, field, minimum, maximum):
        if self._skip(field):
            return self

        value = self.data.get(field)

        # type() rather than isinstance(): true/false must not count as numbers
        if type(value) is not int or not minimum <= value <= maximum:
            self._error(field, f"must_be_integer_between_{minimum}_and_{maximum}")
        else:
            self.values[field] = value

        return self

    def choice(self, field, options):
        if self._skip(field):
            return self

        value = self.data.get(field)

        if value not in options:
            self._error(field, "invalid_choice")
        else:
            self.values[field] = value

        return self

    def id_list(self, field, max_items):
        value = self.data.get(field)

        if (
            not isinstance(value, list)
            or not 1 <= len(value) <= max_items
            or any(type(item) is not int or not 1 <= item <= MAX_ID for item in value)
            or len(set(value)) != len(value)
        ):
            self._error(field, f"must_be_1_to_{max_items}_unique_ids")
        else:
            self.values[field] = value

        return self

    def money(self, field):
        if self._skip(field):
            return self

        value = self.data.get(field)
        amount = None

        if type(value) in (int, float, str):
            try:
                amount = Decimal(str(value))
            except InvalidOperation:
                pass

        if (
            amount is None
            or not amount.is_finite()
            or not 0 < amount <= Decimal("99999999.99")
            or amount != amount.quantize(Decimal("0.01"))
        ):
            self._error(field, "invalid_amount")
        else:
            self.values[field] = amount

        return self

    def future_datetime(self, field):
        """ISO 8601; stored as naive UTC. A value without an offset is read as UTC."""
        if self._skip(field):
            return self

        try:
            value = datetime.fromisoformat(self.data.get(field))
            if value.tzinfo:
                value = value.astimezone(timezone.utc).replace(tzinfo=None)
        except (TypeError, ValueError, OverflowError):
            self._error(field, "invalid_datetime")
            return self

        if value <= datetime.now(timezone.utc).replace(tzinfo=None):
            self._error(field, "must_be_in_the_future")
        else:
            self.values[field] = value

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
        if self.partial and not self.values and not self.details:
            self._error("body", "no_fields_to_update")

        if self.details:
            raise invalid(self.details)

        return self.values
