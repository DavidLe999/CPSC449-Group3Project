"""Admin user management: list users, change a role."""
from flask import Blueprint, g

from app.auth import USER_COLUMNS, role_required, token_required
from app.db import query, update
from app.errors import ApiError, not_found
from app.web import Fields, json_body, paginate

bp = Blueprint("users", __name__)


@bp.get("/users")
@token_required
@role_required("admin")
def list_users():
    return paginate(f"SELECT {USER_COLUMNS} FROM users ORDER BY id")


@bp.patch("/users/<int:user_id>")
@token_required
@role_required("admin")
def change_role(user_id):
    data = Fields(json_body()).choice("role", ("user", "admin")).done()
    if query("SELECT id FROM users WHERE id = %s", (user_id,), one=True) is None:
        raise not_found("User")
    if user_id == g.user["id"]:  # stops the last admin from locking everyone out
        raise ApiError(409, "cannot_change_own_role", "Admins cannot change their own role.")
    update("users", user_id, data)
    return query(f"SELECT {USER_COLUMNS} FROM users WHERE id = %s", (user_id,), one=True)
