"""Shared fixtures. Tests always use TestConfig (database ticketing_test), never the dev data."""
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.auth import make_token
from app.db import connect, run_sql_file
from config import TestConfig

ROOT = Path(__file__).resolve().parents[1]
TABLES = ("seat_claims", "tickets", "orders", "holds", "showtimes", "seats", "auditoriums", "movies", "users")
CONFIG = {key: getattr(TestConfig, key) for key in dir(TestConfig) if key.isupper()}


class FakeEmailSender:
    def __init__(self):
        self.sent, self.fail = [], False

    def send(self, to, subject, body):
        if self.fail:
            raise OSError("SMTP server unreachable")
        self.sent.append({"to": to, "subject": subject, "body": body})


@pytest.fixture(scope="session")
def _schema():
    assert CONFIG["MYSQL_DB"].endswith("_test"), "tests must never run against a non-test database"
    conn = connect(CONFIG)
    run_sql_file(conn, ROOT / "db" / "schema.sql")
    conn.close()


@pytest.fixture
def db(_schema):
    """Empty tables plus the sample data, so every test starts from the same state."""
    conn = connect(CONFIG)
    conn.autocommit(True)
    with conn.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0")
        for table in TABLES:
            cur.execute(f"TRUNCATE TABLE {table}")
        cur.execute("SET FOREIGN_KEY_CHECKS = 1")
    run_sql_file(conn, ROOT / "db" / "seed.sql")
    yield conn
    conn.close()


def sql(conn, statement, args=()):
    with conn.cursor() as cur:
        cur.execute(statement, args or None)
        return cur.fetchall()


@pytest.fixture
def app(db):
    app = create_app(TestConfig)
    app.extensions["email_sender"] = FakeEmailSender()
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_user(app, db):
    def make(email="user@example.com", role="user"):
        with db.cursor() as cur:  # cheap hash: these users never log in with a password
            cur.execute("INSERT INTO users (email, full_name, password_hash, role) VALUES (%s, %s, %s, %s)",
                        (email, "Test User", generate_password_hash("unused", method="pbkdf2:sha256:1000"), role))
            user_id = cur.lastrowid
        with app.app_context():
            token = make_token({"id": user_id, "role": role})
        return {"id": user_id, "email": email, "headers": {"Authorization": f"Bearer {token}"}}
    return make


@pytest.fixture
def user(make_user):
    return make_user()


@pytest.fixture
def other(make_user):
    return make_user("other@example.com")


@pytest.fixture
def admin(make_user):
    return make_user("admin@example.com", "admin")


def assert_error(response, status, code):
    assert response.status_code == status, response.get_json()
    body = response.get_json()
    assert set(body) == {"code", "message", "details"}
    assert body["code"] == code
    return body
