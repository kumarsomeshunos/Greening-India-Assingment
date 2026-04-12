"""
Test fixtures.

Uses a real PostgreSQL database (TEST_DATABASE_URL env var).
Each test function gets a fresh set of tables via a transaction rollback.
"""

import os
import pytest
import psycopg2
import psycopg2.extras
from fastapi.testclient import TestClient

from app.main import app
from app import database as db_module


TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://taskflow:taskflow_secret@localhost:5432/taskflow_test",
)


@pytest.fixture(scope="session", autouse=True)
def setup_schema():
    """Run migrations once for the whole test session."""
    from pathlib import Path
    import migrations.runner as runner

    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
    runner.run()


@pytest.fixture(autouse=True)
def clean_tables():
    """Truncate data tables before each test so tests are isolated."""
    conn = psycopg2.connect(TEST_DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("TRUNCATE tasks, projects, users RESTART IDENTITY CASCADE")
    conn.close()


@pytest.fixture(scope="session")
def client():
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
    os.environ.setdefault("JWT_SECRET", "test_secret_key_for_testing")
    db_module.init_pool()
    with TestClient(app) as c:
        yield c
    db_module.close_pool()


@pytest.fixture
def registered_user(client):
    """Register a test user and return the response data."""
    resp = client.post("/auth/register", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "password123",
    })
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
def auth_headers(registered_user):
    return {"Authorization": f"Bearer {registered_user['token']}"}
