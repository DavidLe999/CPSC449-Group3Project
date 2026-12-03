"""Checkout (one transaction + e-mail after commit), ownership, cancellation."""
import pymysql
import pytest

import app.orders
from tests.conftest import assert_error, sql

ORDERS = "/api/v1/orders"


def hold_seats(client, who, seat_ids=(1, 2)):
    return client.post("/api/v1/showtimes/1/holds", json={"seat_ids": list(seat_ids)}, headers=who["headers"]).get_json()


def counts(db):
    return {t: sql(db, f"SELECT COUNT(*) AS n FROM {t}")[0]["n"] for t in ("orders", "tickets")}


def test_checkout_creates_order_tickets_and_sends_one_email(client, app, user):
    hold = hold_seats(client, user)
    response = client.post(ORDERS, json={"hold_id": hold["id"]}, headers=user["headers"])
    assert response.status_code == 201
    order = response.get_json()
    assert order["total"] == "25.00" and order["status"] == "paid" and order["email_status"] == "sent"
    assert len(order["tickets"]) == 2
    sent = app.extensions["email_sender"].sent
    assert len(sent) == 1 and sent[0]["to"] == user["email"]
    assert all(t["code"] in sent[0]["body"] for t in order["tickets"])
    statuses = {s["id"]: s["status"] for s in client.get("/api/v1/showtimes/1/seats").get_json()["seats"]}
    assert statuses[1] == statuses[2] == "sold"


def test_checkout_twice_is_409(client, user):
    hold = hold_seats(client, user)
    client.post(ORDERS, json={"hold_id": hold["id"]}, headers=user["headers"])
    assert_error(client.post(ORDERS, json={"hold_id": hold["id"]}, headers=user["headers"]), 409, "hold_expired")


def test_checkout_someone_elses_hold_is_403(client, user, other):
    hold = hold_seats(client, user)
    assert_error(client.post(ORDERS, json={"hold_id": hold["id"]}, headers=other["headers"]), 403, "forbidden")
    assert_error(client.post(ORDERS, json={"hold_id": 999}, headers=user["headers"]), 404, "not_found")


def test_failure_mid_checkout_rolls_everything_back(client, db, user, monkeypatch):
    hold = hold_seats(client, user)

    def broken():
        raise pymysql.err.OperationalError(2013, "Lost connection during query")
    monkeypatch.setattr(app.orders, "ticket_code", broken)

    assert_error(client.post(ORDERS, json={"hold_id": hold["id"]}, headers=user["headers"]), 500, "internal_error")
    assert counts(db) == {"orders": 0, "tickets": 0}
    assert sql(db, "SELECT status FROM holds WHERE id = %s", (hold["id"],))[0]["status"] == "active"


def test_email_failure_keeps_the_order(client, app, user):
    app.extensions["email_sender"].fail = True
    hold = hold_seats(client, user)
    response = client.post(ORDERS, json={"hold_id": hold["id"]}, headers=user["headers"])
    assert response.status_code == 201 and response.get_json()["email_status"] == "failed"


def test_cancel_frees_seats_and_only_once(client, user, other):
    order = client.post(ORDERS, json={"hold_id": hold_seats(client, user)["id"]}, headers=user["headers"]).get_json()
    assert_error(client.patch(f"{ORDERS}/{order['id']}", json={"status": "cancelled"}, headers=other["headers"]),
                 403, "forbidden")
    assert_error(client.patch(f"{ORDERS}/{order['id']}", json={"status": "paid"}, headers=user["headers"]),
                 422, "validation_error")
    response = client.patch(f"{ORDERS}/{order['id']}", json={"status": "cancelled"}, headers=user["headers"])
    assert response.status_code == 200 and response.get_json()["status"] == "cancelled"
    assert_error(client.patch(f"{ORDERS}/{order['id']}", json={"status": "cancelled"}, headers=user["headers"]),
                 409, "order_already_cancelled")
    assert hold_seats(client, other)["status"] == "active"  # seats 1 and 2 are free again


@pytest.mark.parametrize("path", ["", "/tickets"])
def test_order_reads_are_owner_or_admin(client, user, other, admin, path):
    order = client.post(ORDERS, json={"hold_id": hold_seats(client, user)["id"]}, headers=user["headers"]).get_json()
    assert_error(client.get(f"{ORDERS}/{order['id']}{path}", headers=other["headers"]), 403, "forbidden")
    assert client.get(f"{ORDERS}/{order['id']}{path}", headers=admin["headers"]).status_code == 200


def test_list_orders_mine_vs_admin(client, user, other, admin):
    client.post(ORDERS, json={"hold_id": hold_seats(client, user, [1])["id"]}, headers=user["headers"])
    client.post(ORDERS, json={"hold_id": hold_seats(client, other, [2])["id"]}, headers=other["headers"])
    assert client.get(ORDERS, headers=user["headers"]).get_json()["total"] == 1
    assert client.get(ORDERS, headers=admin["headers"]).get_json()["total"] == 2
