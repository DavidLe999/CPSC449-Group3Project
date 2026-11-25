"""
- **Mọi giá trị đều đi qua `%s`** (truy vấn tham số). Không bao giờ dùng f-string để ghép giá trị người dùng vào SQL. Đây là biện pháp chống SQL injection.
- Hằng `USER_COLUMNS = "id, email, full_name, role, created_at"` **không có** `password_hash`. Chỉ đúng một hàm, `get_with_hash_by_email`, là lấy cột hash, và chỉ login dùng hàm đó. Nhờ vậy hash không thể vô tình lọt ra JSON.
- Hàm `update` có ghép **tên cột** vào SQL. Điều này chỉ an toàn vì route đã chặn mọi trường lạ bằng `reject_unknown({"full_name", "role"})`. Hãy ghi rõ điều này trong comment (dòng 44 đã có).
- SQL for the users table. Parameterized queries only.
"""

USER_COLUMNS = "id, email, full_name, role, created_at"


class UserRepository:
    def __init__(self, conn):
        self.conn = conn

    def create(self, email, full_name, password_hash, role="user"):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (email, full_name, password_hash, role) VALUES (%s, %s, %s, %s)",
                (email, full_name, password_hash, role),
            )
            return cur.lastrowid

    def get(self, user_id):
        with self.conn.cursor() as cur:
            cur.execute(f"SELECT {USER_COLUMNS} FROM users WHERE id = %s", (user_id,))
            return cur.fetchone()

    def get_with_hash_by_email(self, email):
        with self.conn.cursor() as cur:
            cur.execute(f"SELECT {USER_COLUMNS}, password_hash FROM users WHERE email = %s", (email,))
            return cur.fetchone()

    def list(self, limit, offset, role=None):
        where, params = "", []
        if role:
            where, params = "WHERE role = %s", [role]
        with self.conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) AS n FROM users {where}", params)
            total = cur.fetchone()["n"]
            cur.execute(
                f"SELECT {USER_COLUMNS} FROM users {where} ORDER BY id LIMIT %s OFFSET %s",
                params + [limit, offset],
            )
            return cur.fetchall(), total

    def update(self, user_id, fields):
        if not fields:
            return
        assignments = ", ".join(f"{col} = %s" for col in fields)  # column names are whitelisted by callers
        with self.conn.cursor() as cur:
            cur.execute(f"UPDATE users SET {assignments} WHERE id = %s", [*fields.values(), user_id])
