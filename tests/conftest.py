"""Shared pytest fixtures.

Tests always run with TestConfig, which points at the separate
ticketing_test database, never at the developer's ticketing_dev data.
"""

from pathlib import Path

import pytest

from app import create_app
from app.db import connect, run_sql_file
from config import TestConfig

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


@pytest.fixture(scope="session", autouse=True)
def _guard_test_database():
    """Refuse to run if the test config somehow points at a non-test DB."""
    assert TestConfig.MYSQL_DB.endswith("_test"), (
        f"Tests must use a *_test database, got {TestConfig.MYSQL_DB!r}"
    )


@pytest.fixture(scope="session")
def _fresh_schema():
    """Recreate every table once per test session."""
    connection = connect(vars_of(TestConfig))
    try:
        run_sql_file(connection, SCHEMA_FILE)
    finally:
        connection.close()


@pytest.fixture()
def app(_fresh_schema):
    app = create_app(TestConfig)
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def vars_of(config_class):
    """Config class attributes as a dict (for code outside an app)."""
    return {key: getattr(config_class, key) for key in dir(config_class) if key.isupper()}
