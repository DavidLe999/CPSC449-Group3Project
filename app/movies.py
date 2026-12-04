"""Movies: full CRUD (admin writes, public reads) and a movie's upcoming showtimes."""
import pymysql
from flask import Blueprint, request

from app.auth import role_required, token_required
from app.db import execute, get_db, query, update
from app.errors import ApiError, not_found
from app.showtimes import SHOWTIME_SELECT
from app.web import Fields, json_body, paginate, public

bp = Blueprint("movies", __name__)
MOVIE_COLUMNS = "id, title, description, duration_minutes, rating, created_at"


def get_movie(movie_id):
    movie = query(f"SELECT {MOVIE_COLUMNS} FROM movies WHERE id = %s", (movie_id,), one=True)
    if movie is None:
        raise not_found("Movie")
    return movie


def movie_fields(partial):
    return (Fields(json_body(), partial)
            .string("title", 200)
            .string("description", 2000, required=False, nullable=True)
            .integer("duration_minutes", 1, 600)
            .string("rating", 10, required=False, nullable=True)
            .done())


@bp.get("/movies")
def list_movies():
    sql, args = f"SELECT {MOVIE_COLUMNS} FROM movies", ()
    q = request.args.get("q", "").strip()
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        sql, args = sql + " WHERE title LIKE %s", (f"%{escaped}%",)
    return public(paginate(sql + " ORDER BY id", args))


@bp.get("/movies/<int:movie_id>")
def movie_detail(movie_id):
    return public(get_movie(movie_id))


@bp.post("/movies")
@token_required
@role_required("admin")
def create_movie():
    data = {"description": None, "rating": None, **movie_fields(partial=False)}
    cur = execute("INSERT INTO movies (title, description, duration_minutes, rating) VALUES (%s, %s, %s, %s)",
                  (data["title"], data["description"], data["duration_minutes"], data["rating"]))
    get_db().commit()
    return get_movie(cur.lastrowid), 201


@bp.put("/movies/<int:movie_id>")
@bp.patch("/movies/<int:movie_id>")
@token_required
@role_required("admin")
def update_movie(movie_id):
    get_movie(movie_id)
    partial = request.method == "PATCH"
    data = movie_fields(partial)
    if not partial:  # PUT replaces the whole movie: omitted optional fields become null
        data = {"description": None, "rating": None, **data}
    update("movies", movie_id, data)
    return get_movie(movie_id)


@bp.delete("/movies/<int:movie_id>")
@token_required
@role_required("admin")
def delete_movie(movie_id):
    get_movie(movie_id)
    try:
        execute("DELETE FROM movies WHERE id = %s", (movie_id,))
        get_db().commit()
    except pymysql.err.IntegrityError as e:  # FK from showtimes
        get_db().rollback()
        if e.args[0] != 1451:
            raise
        raise ApiError(409, "movie_has_showtimes", "Delete this movie's showtimes first.") from None
    return "", 204


@bp.get("/movies/<int:movie_id>/showtimes")
def movie_showtimes(movie_id):
    get_movie(movie_id)
    sql = f"{SHOWTIME_SELECT} WHERE s.movie_id = %s AND s.starts_at > NOW() ORDER BY s.starts_at, s.id"
    return public(paginate(sql, (movie_id,)))
