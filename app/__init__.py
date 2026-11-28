"""Application factory (Week 5): config, database teardown, error handlers, hooks, blueprints."""
import os
import time
from datetime import datetime
from decimal import Decimal

import pymysql
from flask import Flask, g
from flask.json.provider import DefaultJSONProvider

from app import db, errors
from app.email import build_sender
from config import CONFIGS


class JSONProvider(DefaultJSONProvider):
    sort_keys = False  # keep keys in the order we build them

    @staticmethod
    def default(o):
        if isinstance(o, datetime):
            return o.isoformat() + "Z"  # every DATETIME is stored in UTC
        if isinstance(o, Decimal):
            return str(o)  # money stays exact: "12.50"
        return DefaultJSONProvider.default(o)


def create_app(config_class=None):
    app = Flask(__name__)
    app.config.from_object(config_class or CONFIGS[os.environ.get("APP_ENV", "development")])
    if not app.config["SECRET_KEY"] or len(app.config["JWT_SECRET"] or "") < 32:
        raise RuntimeError("Set SECRET_KEY and a JWT_SECRET of 32+ characters in .env (see .env.example).")

    app.json = JSONProvider(app)
    app.teardown_appcontext(db.close_db)
    errors.register(app)
    app.extensions["email_sender"] = build_sender(app)  # the one place that picks the e-mail implementation

    @app.before_request
    def start_timer():
        g.started = time.perf_counter()

    @app.after_request
    def add_headers(response):
        if "started" in g:
            response.headers["X-Response-Time-ms"] = f"{(time.perf_counter() - g.started) * 1000:.1f}"
        response.headers.setdefault("Cache-Control", "no-store")  # public catalog routes override this
        return response

    @app.get("/api/v1/health")
    def health():
        try:
            db.query("SELECT 1")
        except pymysql.MySQLError:
            return {"status": "unavailable", "database": "down"}, 503
        return {"status": "ok", "database": "up"}

    from app import auditoriums, auth, holds, movies, orders, showtimes, users
    for module in (auth, users, movies, auditoriums, showtimes, holds, orders):
        app.register_blueprint(module.bp, url_prefix="/api/v1")
    return app
