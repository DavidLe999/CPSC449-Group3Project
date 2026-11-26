"""Registration and login rules."""
import pymysql
from werkzeug.security import check_password_hash, generate_password_hash

from app.auth.tokens import make_token
#from app.errors import Conflict, Unauthorized
from app.errors import AuthenticationError, ConflictError 
from app.users.repository import UserRepository


class AuthService:
    def __init__(self, conn, jwt_minutes):
        self.conn = conn
        self.users = UserRepository(conn)
        self.jwt_minutes = jwt_minutes

    def register(self, email, full_name, password):
        # salted scrypt hash; the plain password is never stored or logged
        pw_hash = generate_password_hash(password)
        try:
            user_id = self.users.create(email, full_name, pw_hash)
            self.conn.commit()
        except pymysql.err.IntegrityError:
            self.conn.rollback()
            raise ConflictError("An account with this email already exists.", code="email_taken",
                           details=[{"field": "email", "issue": "already_registered"}])
        return self.users.get(user_id)

    def login(self, email, password):
        user = self.users.get_with_hash_by_email(email)
        # one message for unknown email and wrong password (no user enumeration)
        if user is None or not check_password_hash(user["password_hash"], password):
            raise AuthenticationError("Invalid email or password.", code="invalid_credentials")
        token = make_token(user["id"], user["role"], self.jwt_minutes)
        return user, token
