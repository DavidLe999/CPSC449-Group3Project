"""Tests for the application skeleton: factory, config, error shape,
request hooks, and the health endpoint."""

import pytest

from app import create_app
from app.errors import ConflictError, ValidationError
from config import DevConfig, ProdConfig, TestConfig, get_config_class


def assert_error_shape(response, status, code):
    assert response.status_code == status
    assert response.is_json
    body = response.get_json()
    assert set(body) == {"code", "message", "details"}
    assert body["code"] == code
    assert isinstance(body["message"], str) and body["message"]
    assert isinstance(body["details"], list)
    return body


# --- health ----------------------------------------------------------------

def test_health_ok_when_database_reachable(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "ok"}


def test_health_trailing_slash_does_not_redirect(client):
    assert client.get("/api/v1/health/").status_code == 200


def test_health_503_when_database_unreachable():
    class BrokenDbConfig(TestConfig):
        MYSQL_PORT = 1          # nothing listens here
        MYSQL_CONNECT_TIMEOUT = 1

    client = create_app(BrokenDbConfig).test_client()
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.get_json()["database"] == "unreachable"


# --- consistent error shape --------------------------------------------------

def test_unknown_route_returns_json_404(client):
    assert_error_shape(client.get("/api/v1/does-not-exist"), 404, "not_found")


def test_wrong_method_returns_json_405_with_allow_header(client):
    response = client.delete("/api/v1/health")
    assert_error_shape(response, 405, "method_not_allowed")
    assert "GET" in response.headers["Allow"]


def test_api_error_subclasses_use_shared_shape(app):
    @app.route("/_raise/validation")
    def _raise_validation():
        raise ValidationError(details=[{"field": "email", "issue": "invalid_format"}])

    @app.route("/_raise/conflict")
    def _raise_conflict():
        raise ConflictError("Seat already taken.", code="seat_unavailable")

    client = app.test_client()
    body = assert_error_shape(client.get("/_raise/validation"), 422, "validation_error")
    assert body["details"] == [{"field": "email", "issue": "invalid_format"}]
    body = assert_error_shape(client.get("/_raise/conflict"), 409, "seat_unavailable")
    assert body["message"] == "Seat already taken."


def test_malformed_json_body_returns_400(app):
    @app.route("/_echo", methods=["POST"])
    def _echo():
        from flask import request
        return request.get_json()

    response = app.test_client().post(
        "/_echo", data="{not json", content_type="application/json"
    )
    assert_error_shape(response, 400, "bad_request")


def test_unexpected_exception_returns_500_without_internals(app):
    @app.route("/_boom")
    def _boom():
        raise RuntimeError("secret internal detail")

    response = app.test_client().get("/_boom")
    body = assert_error_shape(response, 500, "internal_error")
    assert "secret internal detail" not in response.get_data(as_text=True)
    assert "Traceback" not in body["message"]


# --- request hooks -----------------------------------------------------------

def test_every_response_has_timing_and_no_store_headers(client):
    for response in (client.get("/api/v1/health"), client.get("/api/v1/nope")):
        assert float(response.headers["X-Response-Time-ms"]) >= 0
        assert response.headers["Cache-Control"] == "no-store"


# --- configuration -----------------------------------------------------------

def test_test_config_uses_separate_database():
    assert TestConfig.TESTING is True
    assert TestConfig.MYSQL_DB.endswith("_test")
    assert TestConfig.MYSQL_DB != DevConfig.MYSQL_DB


def test_production_config_never_debug():
    assert ProdConfig.DEBUG is False


def test_get_config_class_by_name():
    assert get_config_class("testing") is TestConfig
    assert get_config_class("production") is ProdConfig
    with pytest.raises(RuntimeError):
        get_config_class("staging")


def test_app_refuses_to_start_without_secrets():
    class NoSecretsConfig(TestConfig):
        SECRET_KEY = None
        JWT_SECRET = ""

    with pytest.raises(RuntimeError, match="SECRET_KEY, JWT_SECRET"):
        create_app(NoSecretsConfig)
