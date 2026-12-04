"""Orders (rules R6-R8): atomic checkout from a hold, ticket e-mail after commit, cancellation."""
import secrets

from flask import Blueprint, current_app, g

from app.auth import ensure_owner_or_admin, is_admin, token_required
from app.db import execute, get_db, query, transaction
from app.errors import ApiError, not_found
from app.web import MAX_ID, Fields, json_body, paginate

bp = Blueprint("orders", __name__)
ORDER_SELECT = ("SELECT o.id, o.user_id, o.showtime_id, o.hold_id, o.total, o.status, o.email_status, "
                "o.created_at, m.title AS movie_title, st.starts_at FROM orders o "
                "JOIN showtimes st ON st.id = o.showtime_id JOIN movies m ON m.id = st.movie_id")


def ticket_code():
    return secrets.token_hex(6).upper()  # 12 chars, unguessable


def get_tickets(order_id):
    return query("SELECT t.id, t.code, t.price, t.seat_id, s.row_label, s.seat_number FROM tickets t "
                 "JOIN seats s ON s.id = t.seat_id WHERE t.order_id = %s ORDER BY s.row_label, s.seat_number",
                 (order_id,))


def get_order(order_id):
    order = query(f"{ORDER_SELECT} WHERE o.id = %s", (order_id,), one=True)
    if order is None:
        raise not_found("Order")
    order["tickets"] = get_tickets(order_id)
    return order


def send_tickets(order_id):
    """After commit (R7): a failed e-mail never undoes a purchase; it is recorded for a resend."""
    order = get_order(order_id)
    email = query("SELECT email FROM users WHERE id = %s", (order["user_id"],), one=True)["email"]
    seats = "\n".join(f"  Seat {t['row_label']}{t['seat_number']}  code {t['code']}" for t in order["tickets"])
    body = (f"Order #{order['id']}: {order['movie_title']} at {order['starts_at']:%Y-%m-%d %H:%M} UTC\n"
            f"{seats}\nTotal: {order['total']}")
    try:
        current_app.extensions["email_sender"].send(email, f"Your tickets for {order['movie_title']}", body)
        status = "sent"
    except Exception:  # any delivery failure (SMTP down, bad address): keep the order, flag the e-mail
        current_app.logger.exception("Ticket e-mail for order %s failed", order_id)
        status = "failed"
    execute("UPDATE orders SET email_status = %s WHERE id = %s", (status, order_id))
    get_db().commit()


@bp.post("/orders")
@token_required
def checkout():
    hold_id = Fields(json_body()).integer("hold_id", 1, MAX_ID).done()["hold_id"]
    hold = query("SELECT id, user_id, showtime_id FROM holds WHERE id = %s", (hold_id,), one=True)
    if hold is None:
        raise not_found("Hold")
    ensure_owner_or_admin(hold["user_id"])
    with transaction():
        # The conditional UPDATE locks the hold row, so it cannot race the expiry sweep or a second checkout.
        if execute("UPDATE holds SET status = 'confirmed' "
                   "WHERE id = %s AND status = 'active' AND expires_at > NOW()", (hold_id,)).rowcount == 0:
            raise ApiError(409, "hold_expired", "This hold has expired, was released, or was already bought.")
        price = query("SELECT price FROM showtimes WHERE id = %s", (hold["showtime_id"],), one=True)["price"]
        seat_ids = [row["seat_id"] for row in query("SELECT seat_id FROM seat_claims WHERE hold_id = %s", (hold_id,))]
        order_id = execute("INSERT INTO orders (user_id, showtime_id, hold_id, total) VALUES (%s, %s, %s, %s)",
                           (hold["user_id"], hold["showtime_id"], hold_id, price * len(seat_ids))).lastrowid
        for seat_id in seat_ids:
            ticket_id = execute("INSERT INTO tickets (order_id, showtime_id, seat_id, code, price) "
                                "VALUES (%s, %s, %s, %s, %s)",
                                (order_id, hold["showtime_id"], seat_id, ticket_code(), price)).lastrowid
            execute("UPDATE seat_claims SET ticket_id = %s WHERE hold_id = %s AND seat_id = %s",
                    (ticket_id, hold_id, seat_id))
    send_tickets(order_id)
    return get_order(order_id), 201


@bp.get("/orders")
@token_required
def list_orders():
    if is_admin():
        return paginate(f"{ORDER_SELECT} ORDER BY o.created_at DESC, o.id DESC")
    return paginate(f"{ORDER_SELECT} WHERE o.user_id = %s ORDER BY o.created_at DESC, o.id DESC", (g.user["id"],))


@bp.get("/orders/<int:order_id>")
@token_required
def order_detail(order_id):
    order = get_order(order_id)
    ensure_owner_or_admin(order["user_id"])
    return order


@bp.get("/orders/<int:order_id>/tickets")
@token_required
def order_tickets(order_id):
    order = get_order(order_id)
    ensure_owner_or_admin(order["user_id"])
    return {"data": order["tickets"]}


@bp.patch("/orders/<int:order_id>")
@token_required
def cancel_order(order_id):
    Fields(json_body()).choice("status", ("cancelled",)).done()
    order = get_order(order_id)
    ensure_owner_or_admin(order["user_id"])
    with transaction():
        if query("SELECT starts_at <= NOW() AS started FROM showtimes WHERE id = %s",
                 (order["showtime_id"],), one=True)["started"]:
            raise ApiError(409, "showtime_started", "Orders can only be cancelled before the showtime starts.")
        if execute("UPDATE orders SET status = 'cancelled' WHERE id = %s AND status = 'paid'",
                   (order_id,)).rowcount == 0:
            raise ApiError(409, "order_already_cancelled", "This order is already cancelled.")
        execute("DELETE c FROM seat_claims c JOIN tickets t ON t.id = c.ticket_id WHERE t.order_id = %s",
                (order_id,))
    return get_order(order_id)
