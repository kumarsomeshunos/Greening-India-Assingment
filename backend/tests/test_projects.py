"""
Integration tests for /projects endpoints.
"""


def test_create_project(client, auth_headers):
    resp = client.post("/projects", json={"name": "My Project"}, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "My Project"
    assert "id" in data


def test_list_projects(client, auth_headers):
    client.post("/projects", json={"name": "Project A"}, headers=auth_headers)
    client.post("/projects", json={"name": "Project B"}, headers=auth_headers)

    resp = client.get("/projects", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_get_project_with_tasks(client, auth_headers):
    proj = client.post("/projects", json={"name": "With Tasks"}, headers=auth_headers).json()
    client.post(f"/projects/{proj['id']}/tasks", json={"title": "First task"}, headers=auth_headers)

    resp = client.get(f"/projects/{proj['id']}", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()["tasks"]) == 1


def test_update_project(client, auth_headers):
    proj = client.post("/projects", json={"name": "Old Name"}, headers=auth_headers).json()
    resp = client.patch(f"/projects/{proj['id']}", json={"name": "New Name"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "New Name"


def test_update_project_forbidden(client, auth_headers):
    # Create a second user
    second = client.post("/auth/register", json={
        "name": "Other", "email": "other@example.com", "password": "password123"
    }).json()
    second_headers = {"Authorization": f"Bearer {second['token']}"}

    proj = client.post("/projects", json={"name": "Owner's Project"}, headers=auth_headers).json()
    resp = client.patch(f"/projects/{proj['id']}", json={"name": "Hijack"}, headers=second_headers)
    assert resp.status_code == 403


def test_delete_project(client, auth_headers):
    proj = client.post("/projects", json={"name": "To Delete"}, headers=auth_headers).json()
    resp = client.delete(f"/projects/{proj['id']}", headers=auth_headers)
    assert resp.status_code == 204

    resp = client.get(f"/projects/{proj['id']}", headers=auth_headers)
    assert resp.status_code == 404


def test_project_not_found(client, auth_headers):
    resp = client.get("/projects/00000000-0000-0000-0000-000000000000", headers=auth_headers)
    assert resp.status_code == 404
