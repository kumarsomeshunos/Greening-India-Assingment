"""
Database connection pool.

Uses a thread-safe connection pool so each request gets its own connection
without the overhead of reconnecting each time.

Usage in route handlers:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(...)
"""

from contextlib import contextmanager

import psycopg2
import psycopg2.pool
import psycopg2.extras

from app.config import settings

# Created once on startup; see lifespan() in main.py
_pool: psycopg2.pool.ThreadedConnectionPool | None = None


def init_pool():
    global _pool
    _pool = psycopg2.pool.ThreadedConnectionPool(
        minconn=1,
        maxconn=10,
        dsn=settings.database_url,
    )


def close_pool():
    global _pool
    if _pool:
        _pool.closeall()
        _pool = None


@contextmanager
def get_conn():
    """Yield a connection from the pool and return it when done."""
    conn = _pool.getconn()
    try:
        yield conn
    except Exception:
        conn.rollback()
        raise
    finally:
        _pool.putconn(conn)


def dict_cursor(conn):
    """Return a cursor that gives rows as plain dicts."""
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
