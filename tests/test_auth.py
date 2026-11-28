"""Registration, login, tokens, and 401 vs 403."""
from datetime import datetime, timedelta, timezone

import jwt

from config import TestConfig
from tests.conftest import assert_error

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"
NEW_USER = {"email": "Ann@Example.com", "full_name": "Ann Lee", "password": "correct-horse"}


def test_register_creates_user_without_exposing_the_hash(client):
    response = client.post(REGISTER, json=NEW_USER)
    assert response.status_code == 201
    body = response.get_json()
    assert body["email"] == "ann@example.com" and body["role"] == "user"
    assert "password_hash" not in body and "password" not in body


def test_register_ignores_a_role_in_the_body(client):
    response = client.post(REGISTER, json={**NEW_USER, "role": "admin"})
    assert response.get_json()["role"] == "user"


def test_register_duplicate_email_is_409(client):
    client.post(REGISTER, json=NEW_USER)
    assert_error(client.post(REGISTER, json={**NEW_USER, "email": "ann@example.com"}), 409, "email_taken")


def test_register_validation_lists_every_bad_field(client):
    body = assert_error(client.post(REGISTER, json={"email": "nope", "password": "short"}), 422, "validation_error")
    assert {d["field"] for d in body["details"]} == {"email", "full_name", "password"}


def test_login_returns_a_bearer_token_that_works(client):
    client.post(REGISTER, json=NEW_USER)
    response = client.post(LOGIN, json={"email": "ann@example.com", "password": "correct-horse"})
    assert response.status_code == 200
    token = response.get_json()["access_token"]
    me = client.get(ME, headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.get_json()["email"] == "ann@example.com"


def test_wrong_password_and_unknown_email_look_identical(client):
    client.post(REGISTER, json=NEW_USER)
    wrong = assert_error(client.post(LOGIN, json={"email": "ann@example.com", "password": "nope-nope"}),
                         401, "invalid_credentials")
    unknown = assert_error(client.post(LOGIN, json={"email": "who@example.com", "password": "nope-nope"}),
                           401, "invalid_credentials")
    assert wrong == unknown


def test_me_without_token_is_401(client):
    assert_error(client.get(ME), 401, "authentication_required")


def test_me_with_garbage_or_wrong_scheme_is_401(client):
    assert_error(client.get(ME, headers={"Authorization": "Bearer not.a.jwt"}), 401, "invalid_token")
    assert_error(client.get(ME, headers={"Authorization": "Basic abc"}), 401, "authentication_required")


def test_me_with_expired_or_forged_token_is_401(client, user):
    past = datetime.now(timezone.utc) - timedelta(hours=2)
    expired = jwt.encode({"sub": str(user["id"]), "iat": past, "exp": past + timedelta(minutes=1)},
                         TestConfig.JWT_SECRET, algorithm="HS256")
    forged = jwt.encode({"sub": str(user["id"]), "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
                        "some-other-secret-that-is-32-chars-long!", algorithm="HS256")
    for token in (expired, forged):
        assert_error(client.get(ME, headers={"Authorization": f"Bearer {token}"}), 401, "invalid_token")


def test_admin_only_routes_return_403_for_users(client, user, admin):
    assert_error(client.get("/api/v1/users", headers=user["headers"]), 403, "forbidden")
    assert client.get("/api/v1/users", headers=admin["headers"]).status_code == 200


def test_admin_promotes_user_but_not_self(client, user, admin):
    response = client.patch(f"/api/v1/users/{user['id']}", json={"role": "admin"}, headers=admin["headers"])
    assert response.status_code == 200 and response.get_json()["role"] == "admin"
    assert_error(client.patch(f"/api/v1/users/{admin['id']}", json={"role": "user"}, headers=admin["headers"]),
                 409, "cannot_change_own_role")


def test_demotion_takes_effect_on_the_existing_token(client, make_user, admin):
    second_admin = make_user("boss@example.com", "admin")
    client.patch(f"/api/v1/users/{second_admin['id']}", json={"role": "user"}, headers=admin["headers"])
    assert_error(client.get("/api/v1/users", headers=second_admin["headers"]), 403, "forbidden")
