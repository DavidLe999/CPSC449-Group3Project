"""Showtimes: full CRUD (admin writes, public reads) and the live seat map."""
from datetime import date

from flask import Blueprint, request

from app.auth import role_required, token_required
from app.db import execute, get_db, query, transaction, update
from app.errors import ApiError, not_found
from app.web import MAX_ID, Fields, invalid, json_body, paginate, public

bp = Blueprint("showtimes", __name__)
SHOWTIME_SELECT = ("SELECT s.id, s.movie_id, m.title AS movie_title, s.auditorium_id, s.starts_at, s.price, "
                   "s.created_at FROM showtimes s JOIN movies m ON m.id = s.movie_id")


def get_showtime(showtime_id):
    showtime = query(f"{SHOWTIME_SELECT} WHERE s.id = %s", (showtime_id,), one=True)
    if showtime is None:
        raise not_found("Showtime")
    return showtime


def sweep_expired(showtime_id):
    """Lazy expiry (rule R5): mark lapsed holds expired and free their seats. Call inside a transaction."""
    execute("UPDATE holds SET status = 'expired' "
            "WHERE showtime_id = %s AND status = 'active' AND expires_at <= NOW()", (showtime_id,))
    execute("DELETE c FROM seat_claims c JOIN holds h ON h.id = c.hold_id "
            "WHERE c.showtime_id = %s AND c.ticket_id IS NULL AND h.status = 'expired'", (showtime_id,))


def showtime_fields(partial):
    data = (Fields(json_body(), partial)
            .integer("movie_id", 1, MAX_ID)
            .integer("auditorium_id", 1, MAX_ID)
            .future_datetime("starts_at")
            .money("price")
            .done())
    unknown = [{"field": f"{name}_id", "issue": "does_not_exist"}
               for name, table in (("movie", "movies"), ("auditorium", "auditoriums"))
               if f"{name}_id" in data
               and query(f"SELECT id FROM {table} WHERE id = %s", (data[f"{name}_id"],), one=True) is None]
    if unknown:
        raise invalid(unknown)
    return data


@bp.get("/showtimes")
def list_showtimes():
    where, args, errors = [], [], []
    movie_id = request.args.get("movie_id")
    if movie_id is not None:
        if not movie_id.isdigit():
            errors.append({"field": "movie_id", "issue": "must_be_positive_integer"})
        where.append("s.movie_id = %s")
        args.append(movie_id)
    day = request.args.get("date")
    if day is not None:
        try:
            args.append(date.fromisoformat(day))
        except ValueError:
            errors.append({"field": "date", "issue": "must_be_yyyy_mm_dd"})
        where.append("DATE(s.starts_at) = %s")
    if errors:
        raise invalid(errors)
    sql = SHOWTIME_SELECT + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY s.starts_at, s.id"
    return public(paginate(sql, tuple(args)))


@bp.get("/showtimes/<int:showtime_id>")
def showtime_detail(showtime_id):
    return public(get_showtime(showtime_id))


@bp.post("/showtimes")
@token_required
@role_required("admin")
def create_showtime():
    data = showtime_fields(partial=False)
    cur = execute("INSERT INTO showtimes (movie_id, auditorium_id, starts_at, price) VALUES (%s, %s, %s, %s)",
                  (data["movie_id"], data["auditorium_id"], data["starts_at"], data["price"]))
    get_db().commit()
    return get_showtime(cur.lastrowid), 201


@bp.put("/showtimes/<int:showtime_id>")
@bp.patch("/showtimes/<int:showtime_id>")
@token_required
@role_required("admin")
def update_showtime(showtime_id):
    get_showtime(showtime_id)
    data = showtime_fields(partial=request.method == "PATCH")
    with transaction():
        sweep_expired(showtime_id)
        # Held or sold seats belong to the current auditorium and time; moving them would break tickets.
        if query("SELECT 1 FROM seat_claims WHERE showtime_id = %s LIMIT 1", (showtime_id,), one=True):
            raise ApiError(409, "showtime_has_claims", "Seats are already held or sold for this showtime.")
    update("showtimes", showtime_id, data)
    return get_showtime(showtime_id)


@bp.delete("/showtimes/<int:showtime_id>")
@token_required
@role_required("admin")
def delete_showtime(showtime_id):
    get_showtime(showtime_id)
    with transaction():
        if query("SELECT 1 FROM orders WHERE showtime_id = %s LIMIT 1", (showtime_id,), one=True):
            raise ApiError(409, "showtime_has_orders", "Tickets were sold for this showtime; it cannot be deleted.")
        execute("DELETE FROM seat_claims WHERE showtime_id = %s", (showtime_id,))
        execute("DELETE FROM holds WHERE showtime_id = %s", (showtime_id,))
        execute("DELETE FROM showtimes WHERE id = %s", (showtime_id,))
    return "", 204


@bp.get("/showtimes/<int:showtime_id>/seats")
def seat_map(showtime_id):
    showtime = get_showtime(showtime_id)
    seats = query(
        "SELECT s.id, s.row_label, s.seat_number, "
        "CASE WHEN c.ticket_id IS NOT NULL THEN 'sold' WHEN h.id IS NOT NULL THEN 'held' ELSE 'available' END "
        "AS status FROM seats s "
        "LEFT JOIN seat_claims c ON c.seat_id = s.id AND c.showtime_id = %s "
        "LEFT JOIN holds h ON h.id = c.hold_id AND h.status = 'active' AND h.expires_at > NOW() "
        "WHERE s.auditorium_id = %s ORDER BY s.row_label, s.seat_number",
        (showtime_id, showtime["auditorium_id"]))
    return {"showtime_id": showtime_id, "seats": seats}  # Cache-Control: no-store (changes every second)
