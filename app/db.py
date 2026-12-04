"""MySQL access with PyMySQL (Week 6).

- One connection per request, stored on flask.g and closed when the
  request ends (never a module-level connection shared by every request).
- Credentials come from app.config, which reads .env.
- Autocommit is OFF: nothing is saved until commit(). Use transaction()
  for any group of statements that must succeed or fail together.
- Every connection runs in UTC so NOW() matches the stored DATETIMEs.
"""

import re
from contextlib import contextmanager

import pymysql
from flask import current_app, g


def connect(config):
    """Open a new connection from a config mapping (app.config or a dict)."""
    return pymysql.connect(
        host=config["MYSQL_HOST"],
        port=int(config["MYSQL_PORT"]),
        user=config["MYSQL_USER"],
        password=config["MYSQL_PASSWORD"],
        database=config["MYSQL_DB"],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
        charset="utf8mb4",
        connect_timeout=int(config.get("MYSQL_CONNECT_TIMEOUT", 5)),
        init_command="SET time_zone = '+00:00'",
    )


def get_db():
    """Return this request's connection, opening it on first use."""
    if "db" not in g:
        g.db = connect(current_app.config)
    return g.db


def execute(sql, params=()):
    """Execute a SQL statement without automatically committing."""
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor


def query(sql, params=(), one=False):
    """Retrieve one row or multiple rows from the database."""
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)

        if one:
            return cursor.fetchone()

        return cursor.fetchall()



def close_db(exception=None):
    """Teardown hook: close the request's connection, if one was opened.

    Anything not committed by now is rolled back by MySQL when the
    connection closes.
    """
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction():
    """Run a block of statements as one atomic unit.

        with transaction() as cur:
            cur.execute("UPDATE ...", (...))
            cur.execute("INSERT ...", (...))

    Commits once at the end; on ANY exception rolls back everything since
    the block started and re-raises, so the error handler can answer.
    """
    db = get_db()
    try:
        with db.cursor() as cursor:
            yield cursor
        db.commit()
    except Exception:
        db.rollback()
        raise


def query(sql, args=None, one=False):
    """Read rows as dicts; one=True returns the first row or None."""
    with get_db().cursor() as cursor:
        cursor.execute(sql, args)
        return cursor.fetchone() if one else cursor.fetchall()


def execute(sql, args=None):
    """Run one write without committing; returns the cursor (lastrowid, rowcount)."""
    with get_db().cursor() as cursor:
        cursor.execute(sql, args)
        return cursor


def update(table, row_id, data):
    """Update columns of one row and commit. table and the keys of data must come from code, never from input."""
    columns = ", ".join(f"{column} = %s" for column in data)
    with transaction() as cursor:
        cursor.execute(f"UPDATE {table} SET {columns} WHERE id = %s", (*data.values(), row_id))


def init_app(app):
    app.teardown_appcontext(close_db)


# ---------------------------------------------------------------------------
# Running .sql files (schema/seed scripts and the test suite)
# ---------------------------------------------------------------------------

_LINE_COMMENT = re.compile(r"^\s*--.*$", re.MULTILINE)


def split_sql_statements(sql_text):
    """Split a .sql file into single statements.

    Our .sql files keep semicolons out of comments and string literals,
    so stripping '--' comment lines and splitting on ';' is enough.
    """
    without_comments = _LINE_COMMENT.sub("", sql_text)
    return [stmt.strip() for stmt in without_comments.split(";") if stmt.strip()]


def run_sql_file(connection, path):
    """Execute every statement of a .sql file on an open connection."""
    with open(path, encoding="utf-8") as f:
        statements = split_sql_statements(f.read())
    with connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)
    connection.commit()
