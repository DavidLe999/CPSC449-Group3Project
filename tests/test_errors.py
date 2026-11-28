"""Every error, including Flask's own, uses {code, message, details}; 500s hide internals."""
from tests.conftest import assert_error


def test_unknown_route_is_json_404(client):
    assert_error(client.get("/api/v1/nope"), 404, "not_found")


def test_wrong_method_is_json_405_with_allow_header(client):
    response = client.delete("/api/v1/movies")
    assert_error(response, 405, "method_not_allowed")
    assert "GET" in response.headers["Allow"]


def test_body_that_is_not_json_is_400(client):
    assert_error(client.post("/api/v1/auth/register", data="hello", content_type="text/plain"), 400, "bad_request")
    assert_error(client.post("/api/v1/auth/register", json=[1, 2]), 400, "bad_request")


def test_unexpected_error_is_500_without_internals(app, client):
    @app.get("/boom")
    def boom():
        raise RuntimeError("secret internals")
    body = assert_error(client.get("/boom"), 500, "internal_error")
    assert "secret" not in str(body)


def test_health_and_response_time_header(client):
    response = client.get("/api/v1/health")
    assert response.get_json() == {"status": "ok", "database": "up"}
    assert float(response.headers["X-Response-Time-ms"]) >= 0
