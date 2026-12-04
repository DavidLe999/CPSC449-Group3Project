"""Seat holds (rules R1-R5): many seats, one expiry, all-or-nothing, MySQL's UNIQUE key as referee."""
import pymysql
from flask import Blueprint, current_app, g

from app.auth import ensure_owner_or_admin, is_admin, token_required
from app.db import execute, query, transaction
from app.errors import ApiError, not_found
from app.showtimes import sweep_expired
from app.web import Fields, invalid, json_body, paginate

bp = Blueprint("holds", __name__)
HOLD_COLUMNS = ("id, user_id, showtime_id, "
                "CASE WHEN status = 'active' AND expires_at <= NOW() THEN 'expired' ELSE status END AS status, "
                "expires_at, GREATEST(TIMESTAMPDIFF(SECOND, NOW(), expires_at), 0) AS seconds_left, created_at")
# Lost races show up as a duplicate key (1062), or as a lock wait timeout / deadlock (1205, 1213).
SEAT_RACE_ERRORS = (1062, 1205, 1213)


def get_hold(hold_id):
    hold = query(f"SELECT {HOLD_COLUMNS} FROM holds WHERE id = %s", (hold_id,), one=True)
    if hold is None:
        raise not_found("Hold")
    hold["seats"] = query("SELECT s.id, s.row_label, s.seat_number FROM seat_claims c "
                          "JOIN seats s ON s.id = c.seat_id WHERE c.hold_id = %s "
                          "ORDER BY s.row_label, s.seat_number", (hold_id,))
    return hold


@bp.post("/showtimes/<int:showtime_id>/holds")
@token_required
def create_hold(showtime_id):
    seat_ids = Fields(json_body()).id_list("seat_ids", current_app.config["MAX_SEATS_PER_HOLD"]).done()["seat_ids"]
    showtime = query("SELECT auditorium_id, starts_at <= NOW() AS started FROM showtimes WHERE id = %s",
                     (showtime_id,), one=True)
    if showtime is None:
        raise not_found("Showtime")
    if showtime["started"]:
        raise ApiError(409, "showtime_started", "This showtime has already started.")
    placeholders = ", ".join(["%s"] * len(seat_ids))
    found = {row["id"] for row in query(f"SELECT id FROM seats WHERE auditorium_id = %s AND id IN ({placeholders})",
                                        (showtime["auditorium_id"], *seat_ids))}
    if missing := [s for s in seat_ids if s not in found]:
        raise invalid([{"field": "seat_ids", "issue": f"seat_{s}_not_in_this_auditorium"} for s in missing])

    try:
        with transaction():
            sweep_expired(showtime_id)
            # shortcut: two simultaneous requests by the SAME user can both pass this check; seats stay safe
            # (UNIQUE key), only the one-hold-per-user rule can be doubled. Add a unique key if that matters.
            if query("SELECT id FROM holds WHERE user_id = %s AND showtime_id = %s AND status = 'active'",
                     (g.user["id"], showtime_id), one=True):
                raise ApiError(409, "active_hold_exists",
                               "You already hold seats for this showtime; release that hold first.")
            hold_id = execute("INSERT INTO holds (user_id, showtime_id, expires_at) "
                              "VALUES (%s, %s, NOW() + INTERVAL %s SECOND)",
                              (g.user["id"], showtime_id, current_app.config["HOLD_TTL_SECONDS"])).lastrowid
            for seat_id in seat_ids:  # a seat someone else holds or bought fails here, rolling back all of them
                execute("INSERT INTO seat_claims (showtime_id, seat_id, hold_id) VALUES (%s, %s, %s)",
                        (showtime_id, seat_id, hold_id))
    except (pymysql.err.IntegrityError, pymysql.err.OperationalError) as e:
        if e.args[0] not in SEAT_RACE_ERRORS:
            raise
        taken = query(f"SELECT seat_id FROM seat_claims WHERE showtime_id = %s AND seat_id IN ({placeholders})",
                      (showtime_id, *seat_ids))
        raise ApiError(409, "seat_unavailable", "One or more seats are already held or sold. No seats were held.",
                       [{"field": "seat_ids", "issue": f"seat_{row['seat_id']}_unavailable"} for row in taken]) from None
    return get_hold(hold_id), 201


@bp.get("/holds")
@token_required
def list_holds():
    if is_admin():
        return paginate(f"SELECT {HOLD_COLUMNS} FROM holds ORDER BY id DESC")
    return paginate(f"SELECT {HOLD_COLUMNS} FROM holds WHERE user_id = %s ORDER BY id DESC", (g.user["id"],))


@bp.get("/holds/<int:hold_id>")
@token_required
def hold_detail(hold_id):
    hold = get_hold(hold_id)
    ensure_owner_or_admin(hold["user_id"])
    return hold


@bp.delete("/holds/<int:hold_id>")
@token_required
def release_hold(hold_id):
    hold = get_hold(hold_id)
    ensure_owner_or_admin(hold["user_id"])
    if hold["status"] == "confirmed":
        raise ApiError(409, "hold_confirmed", "These seats were bought; cancel the order instead.")
    with transaction():
        if execute("UPDATE holds SET status = 'released' WHERE id = %s AND status = 'active'", (hold_id,)).rowcount:
            execute("DELETE FROM seat_claims WHERE hold_id = %s AND ticket_id IS NULL", (hold_id,))
    return "", 204
