"""
Tasks routes.

GET    /projects/:id/tasks    — list tasks, filter by ?status= and ?assignee=
POST   /projects/:id/tasks    — create a task in the project
PATCH  /tasks/:id             — update task fields (partial)
DELETE /tasks/:id             — delete task (project owner or task assignee)
"""

import logging
from typing import Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import get_conn, dict_cursor
from app.dependencies import get_current_user
from app.schemas.task import TaskCreate, TaskUpdate

log = logging.getLogger(__name__)
router = APIRouter()

VALID_STATUSES = {"todo", "in_progress", "done"}
VALID_PRIORITIES = {"low", "medium", "high"}


def _serialize_task(row: dict) -> dict:
    return {
        "id": str(row["id"]),
        "title": row["title"],
        "description": row.get("description"),
        "status": row["status"],
        "priority": row["priority"],
        "project_id": str(row["project_id"]),
        "assignee_id": str(row["assignee_id"]) if row.get("assignee_id") else None,
        "due_date": row.get("due_date"),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _get_task_or_404(cur, task_id: str) -> dict:
    cur.execute("SELECT * FROM tasks WHERE id = %s", (task_id,))
    task = cur.fetchone()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    return dict(task)


def _get_project_or_404(cur, project_id: str) -> dict:
    cur.execute("SELECT * FROM projects WHERE id = %s", (project_id,))
    project = cur.fetchone()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    return dict(project)


@router.get("/projects/{project_id}/tasks")
def list_tasks(
    project_id: str,
    status_filter: Optional[str] = Query(None, alias="status"),
    assignee: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
):
    if status_filter and status_filter not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "validation failed", "fields": {"status": f"must be one of {sorted(VALID_STATUSES)}"}},
        )

    query = "SELECT * FROM tasks WHERE project_id = %s"
    params: list = [project_id]

    if status_filter:
        query += " AND status = %s"
        params.append(status_filter)

    if assignee:
        query += " AND assignee_id = %s"
        params.append(assignee)

    query += " ORDER BY created_at ASC"

    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            _get_project_or_404(cur, project_id)
            cur.execute(query, params)
            rows = cur.fetchall()

    return {"tasks": [_serialize_task(r) for r in rows]}


@router.post("/projects/{project_id}/tasks", status_code=status.HTTP_201_CREATED)
def create_task(
    project_id: str,
    body: TaskCreate,
    current_user: dict = Depends(get_current_user),
):
    if not body.title.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "validation failed", "fields": {"title": "is required"}},
        )

    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            _get_project_or_404(cur, project_id)

            cur.execute("""
                INSERT INTO tasks
                    (title, description, status, priority, project_id, assignee_id, due_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (
                body.title.strip(),
                body.description,
                body.status,
                body.priority,
                project_id,
                body.assignee_id,
                body.due_date,
            ))
            task = dict(cur.fetchone())
            conn.commit()

    log.info("Task created: %s in project %s", task["id"], project_id)
    return _serialize_task(task)


@router.patch("/tasks/{task_id}")
def update_task(
    task_id: str,
    body: TaskUpdate,
    current_user: dict = Depends(get_current_user),
):
    updates = body.model_dump(exclude_none=True)
    if not updates:
        with get_conn() as conn:
            with dict_cursor(conn) as cur:
                return _serialize_task(_get_task_or_404(cur, task_id))

    # Always bump updated_at
    updates["updated_at"] = datetime.now(timezone.utc)

    set_clause = ", ".join(f"{k} = %s" for k in updates)
    values = list(updates.values()) + [task_id]

    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            _get_task_or_404(cur, task_id)
            cur.execute(
                f"UPDATE tasks SET {set_clause} WHERE id = %s RETURNING *",
                values,
            )
            updated = dict(cur.fetchone())
            conn.commit()

    return _serialize_task(updated)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user["id"])

    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            task = _get_task_or_404(cur, task_id)

            # Check: is the user the project owner?
            cur.execute("SELECT owner_id FROM projects WHERE id = %s", (str(task["project_id"]),))
            project = cur.fetchone()
            is_owner = project and str(project["owner_id"]) == user_id

            # Check: is the user the assignee?
            is_assignee = task.get("assignee_id") and str(task["assignee_id"]) == user_id

            if not is_owner and not is_assignee:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")

            cur.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
            conn.commit()

    log.info("Task deleted: %s", task_id)
