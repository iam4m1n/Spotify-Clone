import os
import time

import psycopg


def main():
    host = os.environ.get("POSTGRES_HOST", "db")
    port = int(os.environ.get("POSTGRES_PORT", "5432"))
    user = os.environ.get("POSTGRES_USER", "postgres")
    password = os.environ.get("POSTGRES_PASSWORD", "postgres")
    db_name = os.environ.get("ANALYTICS_DB") or os.environ.get("POSTGRES_DB", "spotify")

    dsn = f"host={host} port={port} dbname={db_name} user={user} password={password}"
    for _ in range(30):
        try:
            with psycopg.connect(dsn, connect_timeout=2) as conn:
                conn.execute("SELECT 1")
            return
        except Exception:
            time.sleep(1)
    raise SystemExit("Database not ready")


if __name__ == "__main__":
    main()
