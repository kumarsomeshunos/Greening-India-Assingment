"""
Integration tests for /auth/register and /auth/login.
"""


def test_register_success(client):
    resp = client.post("/auth/register", json={
        "name": "Jane Doe",
        "email": "jane@example.com",
        "password": "securepassword",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "token" in data
    assert data["user"]["email"] == "jane@example.com"
    assert data["user"]["name"] == "Jane Doe"


def test_register_duplicate_email(client, registered_user):
    resp = client.post("/auth/register", json={
        "name": "Another",
        "email": "test@example.com",
        "password": "password123",
    })
    assert resp.status_code == 400
    assert "email" in resp.json()["detail"]["fields"]


def test_register_password_too_short(client):
    resp = client.post("/auth/register", json={
        "name": "Short",
        "email": "short@example.com",
        "password": "abc",
    })
    assert resp.status_code == 400


def test_login_success(client, registered_user):
    resp = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "password123",
    })
    assert resp.status_code == 200
    assert "token" in resp.json()


def test_login_wrong_password(client, registered_user):
    resp = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "wrongpassword",
    })
    assert resp.status_code == 401


def test_login_unknown_email(client):
    resp = client.post("/auth/login", json={
        "email": "nobody@example.com",
        "password": "password123",
    })
    assert resp.status_code == 401


def test_protected_route_without_token(client):
    resp = client.get("/projects")
    assert resp.status_code == 403  # FastAPI HTTPBearer returns 403 when no credentials
