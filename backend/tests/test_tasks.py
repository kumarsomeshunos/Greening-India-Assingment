"""
Integration tests for /projects/:id/tasks and /tasks/:id endpoints.
"""

import pytest


@pytest.fixture
def project(client, auth_headers):
    resp = client.post("/projects", json={"name": "Test Project"}, headers=auth_headers)
    return resp.json()


def test_create_task(client, auth_headers, project):
    resp = client.post(f"/projects/{project['id']}/tasks", json={
        "title": "Do something",
        "priority": "high",
    }, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Do something"
    assert data["status"] == "todo"
    assert data["priority"] == "high"


def test_list_tasks(client, auth_headers, project):
    client.post(f"/projects/{project['id']}/tasks", json={"title": "Task 1"}, headers=auth_headers)
    client.post(f"/projects/{project['id']}/tasks", json={"title": "Task 2"}, headers=auth_headers)

    resp = client.get(f"/projects/{project['id']}/tasks", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()["tasks"]) == 2


def test_filter_tasks_by_status(client, auth_headers, project):
    client.post(f"/projects/{project['id']}/tasks", json={"title": "Todo task", "status": "todo"}, headers=auth_headers)
    client.post(f"/projects/{project['id']}/tasks", json={"title": "Done task", "status": "done"}, headers=auth_headers)

    resp = client.get(f"/projects/{project['id']}/tasks?status=done", headers=auth_headers)
    assert resp.status_code == 200
    tasks = resp.json()["tasks"]
    assert len(tasks) == 1
    assert tasks[0]["status"] == "done"


def test_update_task_status(client, auth_headers, project):
    task = client.post(f"/projects/{project['id']}/tasks", json={"title": "Change me"}, headers=auth_headers).json()

    resp = client.patch(f"/tasks/{task['id']}", json={"status": "in_progress"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "in_progress"


def test_delete_task(client, auth_headers, project, registered_user):
    # The owner is also the assignee here so they can delete
    user_id = registered_user["user"]["id"]
    task = client.post(f"/projects/{project['id']}/tasks", json={
        "title": "Delete me",
        "assignee_id": user_id,
    }, headers=auth_headers).json()

    resp = client.delete(f"/tasks/{task['id']}", headers=auth_headers)
    assert resp.status_code == 204


def test_delete_task_forbidden(client, auth_headers, project):
    # Create a task not assigned to anyone
    task = client.post(f"/projects/{project['id']}/tasks", json={"title": "Protected"}, headers=auth_headers).json()

    # Second user should not be able to delete it
    second = client.post("/auth/register", json={
        "name": "Other", "email": "other@example.com", "password": "password123"
    }).json()
    second_headers = {"Authorization": f"Bearer {second['token']}"}

    resp = client.delete(f"/tasks/{task['id']}", headers=second_headers)
    assert resp.status_code == 403


def test_task_not_found(client, auth_headers):
    resp = client.patch("/tasks/00000000-0000-0000-0000-000000000000", json={"title": "X"}, headers=auth_headers)
    assert resp.status_code == 404
