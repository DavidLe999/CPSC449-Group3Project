"""Auditoriums and their seats: seeded data, read-only through the API."""
from flask import Blueprint

from app.db import query
from app.errors import not_found
from app.web import public

bp = Blueprint("auditoriums", __name__)


@bp.get("/auditoriums")
def list_auditoriums():
    rows = query("SELECT a.id, a.name, COUNT(s.id) AS seat_count FROM auditoriums a "
                 "LEFT JOIN seats s ON s.auditorium_id = a.id GROUP BY a.id, a.name ORDER BY a.id")
    return public({"data": rows})


@bp.get("/auditoriums/<int:auditorium_id>")
def auditorium_detail(auditorium_id):
    auditorium = query("SELECT id, name FROM auditoriums WHERE id = %s", (auditorium_id,), one=True)
    if auditorium is None:
        raise not_found("Auditorium")
    auditorium["seats"] = query("SELECT id, row_label, seat_number FROM seats WHERE auditorium_id = %s "
                                "ORDER BY row_label, seat_number", (auditorium_id,))
    return public(auditorium)
