import importlib.util
from pathlib import Path
import pymysql

from config import get_config_class

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_MODULE_PATH = PROJECT_ROOT / "app" / "db.py"
SCHEMA_FILE = PROJECT_ROOT / "db" / "schema.sql"
SEED_FILE = PROJECT_ROOT / "db" / "seed.sql"


def load_run_sql_file():
    spec = importlib.util.spec_from_file_location("app_db_standalone", DB_MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run_sql_file


def initialize_database(cfg, run_sql_file):
    conn = pymysql.connect(
        host=cfg.MYSQL_HOST,
        port=cfg.MYSQL_PORT,
        user=cfg.MYSQL_USER,
        password=cfg.MYSQL_PASSWORD,
        database=cfg.MYSQL_DB,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
        charset="utf8mb4",
        connect_timeout=cfg.MYSQL_CONNECT_TIMEOUT,
        init_command="SET time_zone = '+00:00'",
    )
    try:
        run_sql_file(conn, SCHEMA_FILE)
        if not cfg.TESTING:
            run_sql_file(conn, SEED_FILE)
        print(f"Initialized database '{cfg.MYSQL_DB}' successfully.")
    finally:
        conn.close()


def main():
    cfg = get_config_class()
    run_sql_file = load_run_sql_file()
    initialize_database(cfg, run_sql_file)


if __name__ == "__main__":
    main()