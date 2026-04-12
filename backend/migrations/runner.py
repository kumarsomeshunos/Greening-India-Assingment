"""
Migration runner.

Reads *.up.sql files from the migrations/sql/ directory (sorted by name),
checks which ones have already run, and applies any that haven't.

Run with: python -m migrations.runner
"""

import os
import sys
import logging
from pathlib import Path

import psycopg2

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger(__name__)

SQL_DIR = Path(__file__).parent / "sql"


def get_connection():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        log.error("DATABASE_URL environment variable is not set")
        sys.exit(1)
    return psycopg2.connect(database_url)


def ensure_migrations_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            name       TEXT PRIMARY KEY,
            applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)


def get_applied_migrations(cursor):
    cursor.execute("SELECT name FROM schema_migrations ORDER BY name")
    return {row[0] for row in cursor.fetchall()}


def get_migration_files():
    """Return sorted list of .up.sql file paths."""
    files = sorted(SQL_DIR.glob("*.up.sql"))
    return files


def run():
    conn = get_connection()
    conn.autocommit = False

    try:
        with conn.cursor() as cur:
            ensure_migrations_table(cur)
            conn.commit()

            applied = get_applied_migrations(cur)
            pending = [f for f in get_migration_files() if f.name not in applied]

            if not pending:
                log.info("No new migrations to run")
                return

            for migration_file in pending:
                log.info("Applying migration: %s", migration_file.name)
                sql = migration_file.read_text()
                cur.execute(sql)
                cur.execute(
                    "INSERT INTO schema_migrations (name) VALUES (%s)",
                    (migration_file.name,),
                )
                conn.commit()
                log.info("Done: %s", migration_file.name)

        log.info("All migrations applied successfully")

    except Exception as exc:
        conn.rollback()
        log.error("Migration failed: %s", exc)
        sys.exit(1)

    finally:
        conn.close()


if __name__ == "__main__":
    run()
