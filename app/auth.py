"""Register, log in, who-am-I, plus the JWT and decorators every protected route uses (Week 7)."""
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
import pymysql
from flask import Blueprint, current_app, g, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import execute, get_db, query
from app.errors import ApiError, forbidden
from app.web import Fields, json_body

bp = Blueprint("auth", __name__)
USER_COLUMNS = "id, email, full_name, role, created_at"  # never password_hash
# An unknown email still runs one hash check, so response time does not reveal which emails exist.
_DUMMY_HASH = generate_password_hash("timing-equalizer")


def make_token(user):
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user["id"]), "role": user["role"], "iat": now,
              "exp": now + timedelta(minutes=current_app.config["JWT_EXPIRES_MINUTES"])}
    return jwt.encode(claims, current_app.config["JWT_SECRET"], algorithm="HS256")


def token_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        scheme, _, raw = request.headers.get("Authorization", "").partition(" ")
        if scheme != "Bearer" or not raw:
            raise ApiError(401, "authentication_required", "Send the header 'Authorization: Bearer <token>'.")
        try:
            claims = jwt.decode(raw, current_app.config["JWT_SECRET"], algorithms=["HS256"],
                                options={"require": ["sub", "exp"]})
            user_id = int(claims["sub"])
        except (jwt.InvalidTokenError, ValueError):
            raise ApiError(401, "invalid_token", "The token is invalid or expired.") from None
        # Role is read from the database, not the token, so a demotion or deletion counts at once.
        g.user = query(f"SELECT {USER_COLUMNS} FROM users WHERE id = %s", (user_id,), one=True)
        if g.user is None:
            raise ApiError(401, "invalid_token", "The token is invalid or expired.")
        return fn(*args, **kwargs)
    return wrapper


def role_required(role):
    """Use below @token_required."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if g.user["role"] != role:
                raise forbidden()
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def is_admin():
    return g.user["role"] == "admin"


def ensure_owner_or_admin(owner_id):
    """Call after the row was found: 404 comes before 403."""
    if owner_id != g.user["id"] and not is_admin():
        raise forbidden()


@bp.post("/auth/register")
def register():
    data = (Fields(json_body()).email("email").string("full_name", 100)
            .password("password", current_app.config["MIN_PASSWORD_LENGTH"]).done())
    try:  # role is always 'user'; admins are promoted, never self-registered
        cur = execute("INSERT INTO users (email, full_name, password_hash) VALUES (%s, %s, %s)",
                      (data["email"], data["full_name"], generate_password_hash(data["password"])))
        get_db().commit()
    except pymysql.err.IntegrityError as e:
        get_db().rollback()
        if e.args[0] != 1062:  # only a duplicate key means "email taken"
            raise
        raise ApiError(409, "email_taken", "An account with this email already exists.",
                       [{"field": "email", "issue": "already_registered"}]) from None
    return query(f"SELECT {USER_COLUMNS} FROM users WHERE id = %s", (cur.lastrowid,), one=True), 201


@bp.post("/auth/login")
def login():
    data = Fields(json_body()).email("email").password("password", 1).done()
    user = query("SELECT id, role, password_hash FROM users WHERE email = %s", (data["email"],), one=True)
    password_ok = check_password_hash(user["password_hash"] if user else _DUMMY_HASH, data["password"])
    if user is None or not password_ok:  # one message for both cases: no user enumeration
        raise ApiError(401, "invalid_credentials", "Invalid email or password.")
    return {"access_token": make_token(user), "token_type": "Bearer",
            "expires_in": current_app.config["JWT_EXPIRES_MINUTES"] * 60}


@bp.get("/auth/me")
@token_required
def me():
    return g.user
