"""
JWT issue/verify (Week 7). 
HS256, secret from the environment, short expiry.
"""
from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app

ALGORITHM = "HS256"


def make_token(user_id, role, minutes=None):
    minutes = current_app.config["JWT_EXPIRES_MINUTES"] if minutes is None else minutes
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),  # the JWT standard says sub is a string
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(claims, current_app.config["JWT_SECRET"], algorithm=ALGORITHM)


def decode_token(raw):
    """Return the claims; raises jwt.InvalidTokenError (expired, forged, garbage)."""
    return jwt.decode(raw, current_app.config["JWT_SECRET"], algorithms=[ALGORITHM],
                      options={"require": ["sub", "exp"]})
