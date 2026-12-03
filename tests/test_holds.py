"""Seat holds: the core rules R1-R5 (one owner per seat, shared expiry, all-or-nothing, lazy expiry)."""
import threading

from tests.conftest import assert_error, sql

HOLDS = "/api/v1/showtimes/1/holds"


def seat_status(client, showtime_id=1):
    return {s["id"]: s["status"] for s in client.get(f"/api/v1/showtimes/{showtime_id}/seats").get_json()["seats"]}


def test_hold_several_seats_with_one_shared_expiry(client, user):
    response = client.post(HOLDS, json={"seat_ids": [1, 2, 3]}, headers=user["headers"])
    assert response.status_code == 201
    hold = response.get_json()
    assert hold["status"] == "active" and 0 < hold["seconds_left"] <= 600
    assert [s["id"] for s in hold["seats"]] == [1, 2, 3]
    statuses = seat_status(client)
    assert [statuses[i] for i in (1, 2, 3, 4)] == ["held", "held", "held", "available"]


def test_seat_map_is_never_cached(client):
    assert client.get("/api/v1/showtimes/1/seats").headers["Cache-Control"] == "no-store"


def test_all_or_nothing_when_one_seat_is_taken(client, user, other):
    client.post(HOLDS, json={"seat_ids": [2]}, headers=user["headers"])
    body = assert_error(client.post(HOLDS, json={"seat_ids": [1, 2, 3]}, headers=other["headers"]),
                        409, "seat_unavailable")
    assert body["details"] == [{"field": "seat_ids", "issue": "seat_2_unavailable"}]
    statuses = seat_status(client)
    assert statuses[1] == statuses[3] == "available"


def test_hold_input_validation(client, user):
    for seat_ids in ([], [1, 1], [0], list(range(1, 10)), "1"):
        assert_error(client.post(HOLDS, json={"seat_ids": seat_ids}, headers=user["headers"]), 422, "validation_error")
    body = assert_error(client.post(HOLDS, json={"seat_ids": [60]}, headers=user["headers"]), 422, "validation_error")
    assert body["details"][0]["issue"] == "seat_60_not_in_this_auditorium"  # seat 60 is in Hall B


def test_hold_requires_login_and_existing_showtime(client, user):
    assert_error(client.post(HOLDS, json={"seat_ids": [1]}), 401, "authentication_required")
    assert_error(client.post("/api/v1/showtimes/99/holds", json={"seat_ids": [1]}, headers=user["headers"]),
                 404, "not_found")


def test_only_one_active_hold_per_showtime(client, user):
    client.post(HOLDS, json={"seat_ids": [1]}, headers=user["headers"])
    assert_error(client.post(HOLDS, json={"seat_ids": [5]}, headers=user["headers"]), 409, "active_hold_exists")


def test_release_frees_seats_for_others(client, user, other):
    hold = client.post(HOLDS, json={"seat_ids": [1, 2]}, headers=user["headers"]).get_json()
    assert_error(client.delete(f"/api/v1/holds/{hold['id']}", headers=other["headers"]), 403, "forbidden")
    assert client.delete(f"/api/v1/holds/{hold['id']}", headers=user["headers"]).status_code == 204
    assert client.post(HOLDS, json={"seat_ids": [1, 2]}, headers=other["headers"]).status_code == 201


def test_expired_hold_frees_every_seat_at_once(client, db, user, other):
    hold = client.post(HOLDS, json={"seat_ids": [1, 2]}, headers=user["headers"]).get_json()
    sql(db, "UPDATE holds SET expires_at = NOW() - INTERVAL 1 SECOND WHERE id = %s", (hold["id"],))
    assert seat_status(client)[1] == "available"
    assert client.get(f"/api/v1/holds/{hold['id']}", headers=user["headers"]).get_json()["status"] == "expired"
    assert client.post(HOLDS, json={"seat_ids": [1, 2]}, headers=other["headers"]).status_code == 201
    assert_error(client.post("/api/v1/orders", json={"hold_id": hold["id"]}, headers=user["headers"]),
                 409, "hold_expired")


def test_list_holds_mine_vs_admin(client, user, other, admin):
    client.post(HOLDS, json={"seat_ids": [1]}, headers=user["headers"])
    client.post(HOLDS, json={"seat_ids": [2]}, headers=other["headers"])
    assert client.get("/api/v1/holds", headers=user["headers"]).get_json()["total"] == 1
    assert client.get("/api/v1/holds", headers=admin["headers"]).get_json()["total"] == 2


def test_hold_detail_is_owner_or_admin(client, user, other, admin):
    hold = client.post(HOLDS, json={"seat_ids": [1]}, headers=user["headers"]).get_json()
    assert_error(client.get(f"/api/v1/holds/{hold['id']}", headers=other["headers"]), 403, "forbidden")
    assert client.get(f"/api/v1/holds/{hold['id']}", headers=admin["headers"]).status_code == 200


def test_ten_users_race_for_one_seat_and_exactly_one_wins(app, make_user):
    users = [make_user(f"racer{i}@example.com") for i in range(10)]
    barrier, results = threading.Barrier(len(users)), []

    def attempt(racer):
        client = app.test_client()
        barrier.wait()  # all ten requests start together
        results.append(client.post(HOLDS, json={"seat_ids": [7]}, headers=racer["headers"]).status_code)

    threads = [threading.Thread(target=attempt, args=(racer,)) for racer in users]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [201] + [409] * 9
