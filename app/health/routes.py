"""GET /api/v1/health: is the service up, and can it reach MySQL?

Public, no authentication. Returns 503 when the database is unreachable
so a load balancer can take this instance out of rotation.
"""

import pymysql
from flask import Blueprint, current_app, jsonify

from app.db import get_db

health_bp = Blueprint("health", __name__)


@health_bp.route("", methods=["GET"])
def health_check():
    try:
        with get_db().cursor() as cursor:
            cursor.execute("SELECT 1 AS ok")
            cursor.fetchone()
    except pymysql.MySQLError as err:
        current_app.logger.warning("Health check: database unreachable (%s)", err)
        return jsonify(status="unavailable", database="unreachable"), 503
    return jsonify(status="ok", database="ok"), 200
