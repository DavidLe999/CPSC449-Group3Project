"""Environment-based configuration classes (Week 5).

Every value that differs per machine, or that would cause harm if leaked,
is read from the process environment. Locally those values come from a
.env file loaded by python-dotenv; .env is never committed (see
.env.example for the list of variables).

Pick the active class with APP_ENV = development | testing | production.
"""

import os

from dotenv import load_dotenv

# Must run before any os.environ lookups below.
# All value are read by os.environ.get()
load_dotenv()


def _int_env(name, default):
    """Read an integer setting, failing loudly on a typo like '10m'."""
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer, got {raw!r}") from exc


class BaseConfig:
    DEBUG = False
    TESTING = False

    # Secrets: no default on purpose, create_app() refuses to start without them.
    SECRET_KEY = os.environ.get("SECRET_KEY")
    JWT_SECRET = os.environ.get("JWT_SECRET")
    JWT_EXPIRES_MINUTES = _int_env("JWT_EXPIRES_MINUTES", 60)

    # MySQL: the app logs in as its own least-privilege user, never root.
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = _int_env("MYSQL_PORT", 3306)
    MYSQL_USER = os.environ.get("MYSQL_USER", "ticketing")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "ticketing_dev")
    MYSQL_CONNECT_TIMEOUT = _int_env("MYSQL_CONNECT_TIMEOUT", 5)

    # Business rules
    HOLD_TTL_SECONDS = _int_env("HOLD_TTL_SECONDS", 600)
    MAX_SEATS_PER_HOLD = _int_env("MAX_SEATS_PER_HOLD", 8)
    MIN_PASSWORD_LENGTH = 8

    # Pagination (Week 3)
    DEFAULT_PAGE_LIMIT = 20
    MAX_PAGE_LIMIT = 100

    # Email
    EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "console")
    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = _int_env("SMTP_PORT", 587)
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    MAIL_FROM = os.environ.get("MAIL_FROM", "tickets@example.com")

    # Keep JSON keys in the order we build them (readable responses).
    JSON_SORT_KEYS = False

    # Keys that must be non-empty for the app to start.
    REQUIRED_SETTINGS = ("SECRET_KEY", "JWT_SECRET", "MYSQL_USER", "MYSQL_DB")


class DevConfig(BaseConfig):
    DEBUG = True


class TestConfig(BaseConfig):
    """Automated tests: a separate database, never the developer's data."""

    TESTING = True
    DEBUG = False
    MYSQL_DB = os.environ.get("MYSQL_TEST_DB", "ticketing_test")
    # Fixed, obviously fake secrets so tests run without a .env file.
    SECRET_KEY = "test-secret-key-not-for-production"
    JWT_SECRET = "test-jwt-secret-0123456789abcdef0123456789"
    EMAIL_BACKEND = "fake"


class ProdConfig(BaseConfig):
    # DEBUG must never be on in production: it exposes an interactive console.
    # Why DEBUG = False? Because it is a security risk to have DEBUG = True in production. 
    # It can expose sensitive information and make the application vulnerable to attacks.
    DEBUG = False


CONFIG_BY_NAME = {
    "development": DevConfig,
    "testing": TestConfig,
    "production": ProdConfig,
}


def get_config_class(name=None):
    """Return the config class for APP_ENV (default: development)."""
    name = (name or os.environ.get("APP_ENV", "development")).lower()
    try:
        return CONFIG_BY_NAME[name]
    except KeyError as exc:
        valid = ", ".join(CONFIG_BY_NAME)
        raise RuntimeError(f"Unknown APP_ENV {name!r}; expected one of: {valid}") from exc
