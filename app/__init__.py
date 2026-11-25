"""Application factory (Week 5).

create_app() is the one place that builds and configures the Flask app:
config, database teardown, error handlers, request hooks, and every
blueprint with its URL prefix under the versioned API root /api/v1.
"""

import logging
import time

from flask import Flask, g, request

from app import db
from app.errors import register_error_handlers
from config import get_config_class

API_PREFIX = "/api/v1"


def create_app(config_class=None):
    app = Flask(__name__)
    app.config.from_object(config_class or get_config_class())
    _check_required_settings(app)

    # /api/v1/movies and /api/v1/movies/ both work, no redirects.
    app.url_map.strict_slashes = False
    app.json.sort_keys = app.config.get("JSON_SORT_KEYS", False)

    if not app.debug and not app.testing:
        logging.basicConfig(level=logging.INFO)
    app.logger.setLevel(logging.INFO)

    db.init_app(app)
    register_error_handlers(app)
    _register_request_hooks(app)
    _register_blueprints(app)
    return app


def _check_required_settings(app):
    """Refuse to start without secrets instead of running insecurely."""
    missing = [key for key in app.config["REQUIRED_SETTINGS"] if not app.config.get(key)]
    if missing:
        raise RuntimeError(
            "Missing required settings: " + ", ".join(missing)
            + ". Copy .env.example to .env and fill them in."
        )


def _register_request_hooks(app):
    @app.before_request
    def start_timer():
        g.start_time = time.perf_counter()

    @app.after_request
    def finish_response(response):
        start = g.get("start_time")
        if start is not None:
            duration_ms = (time.perf_counter() - start) * 1000
            response.headers["X-Response-Time-ms"] = f"{duration_ms:.1f}"
            app.logger.info(
                "%s %s -> %s (%.1fms)",
                request.method, request.path, response.status_code, duration_ms,
            )
        # Safe default: API data is personal or changes often (seat maps),
        # so nothing is cached unless a route explicitly opts in.
        response.headers.setdefault("Cache-Control", "no-store")
        return response


def _register_blueprints(app):
    from app.health.routes import health_bp

    app.register_blueprint(health_bp, url_prefix=f"{API_PREFIX}/health")

# Why we have _check_secrets function: 
# It is a security measure to ensure that the application does not start without 
# essential secrets. The function checks for the presence of required settings 
# like SECRET_KEY and JWT_SECRET, and raises a RuntimeError if any are missing or 
# if JWT_SECRET is too short. This prevents the application from running in an insecure state, 
# which could expose sensitive information or make it vulnerable to attacks.
def _check_secrets(app):
       missing = [k for k in ("SECRET_KEY", "JWT_SECRET") if not app.config.get(k)]
       if missing:
           raise RuntimeError(f"Missing required settings {missing}. Copy .env.example to .env and fill them in.")
       if len(app.config["JWT_SECRET"]) < 32:
           raise RuntimeError("JWT_SECRET must be at least 32 characters long.")