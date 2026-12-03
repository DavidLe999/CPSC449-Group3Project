"""Movies, auditoriums, showtimes: CRUD, validation, pagination, caching headers."""
from datetime import datetime, timedelta, timezone
from tests.conftest import assert_error

MOVIES = "/api/v1/movies"
SHOWTIMES = "/api/v1/showtimes"
MOVIE = {"title": "New Film", "duration_minutes": 100}

def future(days=3):
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()

def test_movie_full_crud(client, admin):
    created = client.post(MOVIES, json={**MOVIE, "rating": "R"}, headers=admin["headers"])
    assert created.status_code == 201
    movie_id = created.get_json()["id"]

    put = client.put(f"{MOVIES}/{movie_id}", json={"title": "Renamed", "duration_minutes": 90}, headers=admin["headers"])
    assert put.get_json()["title"] == "Renamed" and put.get_json()["rating"] is None  # PUT replaces everything

    patch = client.patch(f"{MOVIES}/{movie_id}", json={"rating": "PG"}, headers=admin["headers"])
    assert patch.get_json() | {"rating": "PG"} == patch.get_json() and patch.get_json()["title"] == "Renamed"

    assert client.delete(f"{MOVIES}/{movie_id}", headers=admin["headers"]).status_code == 204
    assert_error(client.get(f"{MOVIES}/{movie_id}"), 404, "not_found")


def test_movie_writes_need_a_token_then_admin(client, user):
    assert_error(client.post(MOVIES, json=MOVIE), 401, "authentication_required")
    assert_error(client.post(MOVIES, json=MOVIE, headers=user["headers"]), 403, "forbidden")


def test_movie_validation(client, admin):
    body = assert_error(client.post(MOVIES, json={"title": " ", "duration_minutes": True}, headers=admin["headers"]),
                        422, "validation_error")
    assert {d["field"] for d in body["details"]} == {"title", "duration_minutes"}
    assert_error(client.patch(f"{MOVIES}/1", json={}, headers=admin["headers"]), 422, "validation_error")


def test_delete_movie_with_showtimes_is_409(client, admin):
    assert_error(client.delete(f"{MOVIES}/1", headers=admin["headers"]), 409, "movie_has_showtimes")


def test_movie_list_is_public_paginated_and_cacheable(client):
    response = client.get(f"{MOVIES}?limit=2&page=1")
    body = response.get_json()
    assert body["total"] == 3 and len(body["data"]) == 2
    assert body["next"] == "/api/v1/movies?limit=2&page=2" and body["prev"] is None
    assert response.headers["Cache-Control"] == "public, max-age=60"
    last = client.get(body["next"]).get_json()
    assert len(last["data"]) == 1 and last["next"] is None


def test_pagination_rejects_bad_values(client):
    for query in ("page=0", "limit=101", "page=abc"):
        assert_error(client.get(f"{MOVIES}?{query}"), 422, "validation_error")


def test_movie_search(client):
    assert [m["title"] for m in client.get(f"{MOVIES}?q=orbit").get_json()["data"]] == ["Orbit Nine"]


def test_auditoriums_list_and_detail(client):
    halls = client.get("/api/v1/auditoriums").get_json()["data"]
    assert [(h["name"], h["seat_count"]) for h in halls] == [("Hall A", 50), ("Hall B", 32)]
    assert len(client.get("/api/v1/auditoriums/2").get_json()["seats"]) == 32
    assert_error(client.get("/api/v1/auditoriums/99"), 404, "not_found")


def test_showtime_full_crud(client, admin):
    created = client.post(SHOWTIMES, json={"movie_id": 3, "auditorium_id": 1, "starts_at": future(), "price": "9.5"},
                          headers=admin["headers"])
    assert created.status_code == 201 and created.get_json()["price"] == "9.50"
    showtime_id = created.get_json()["id"]
    patch = client.patch(f"{SHOWTIMES}/{showtime_id}", json={"price": 11}, headers=admin["headers"])
    assert patch.get_json()["price"] == "11.00"
    assert client.delete(f"{SHOWTIMES}/{showtime_id}", headers=admin["headers"]).status_code == 204
    assert_error(client.get(f"{SHOWTIMES}/{showtime_id}"), 404, "not_found")


def test_showtime_validation(client, admin):
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    body = assert_error(client.post(SHOWTIMES, json={"movie_id": 99, "auditorium_id": 1, "starts_at": past,
                                                     "price": -1}, headers=admin["headers"]), 422, "validation_error")
    assert {d["field"] for d in body["details"]} == {"starts_at", "price"}
    body = assert_error(client.post(SHOWTIMES, json={"movie_id": 99, "auditorium_id": 1, "starts_at": future(),
                                                     "price": 5}, headers=admin["headers"]), 422, "validation_error")
    assert body["details"] == [{"field": "movie_id", "issue": "does_not_exist"}]


def test_showtime_filters(client):
    assert client.get(f"{SHOWTIMES}?movie_id=1").get_json()["total"] == 2
    assert_error(client.get(f"{SHOWTIMES}?date=tomorrow"), 422, "validation_error")
    assert client.get("/api/v1/movies/2/showtimes").get_json()["total"] == 1


def test_showtime_cannot_change_once_seats_are_held(client, admin, user):
    client.post(f"{SHOWTIMES}/1/holds", json={"seat_ids": [1]}, headers=user["headers"])
    assert_error(client.patch(f"{SHOWTIMES}/1", json={"price": 1}, headers=admin["headers"]),
                 409, "showtime_has_claims")


def test_showtime_with_sold_tickets_cannot_be_deleted(client, admin, user):
    hold = client.post(f"{SHOWTIMES}/1/holds", json={"seat_ids": [1]}, headers=user["headers"]).get_json()
    client.post("/api/v1/orders", json={"hold_id": hold["id"]}, headers=user["headers"])
    assert_error(client.delete(f"{SHOWTIMES}/1", headers=admin["headers"]), 409, "showtime_has_orders")
