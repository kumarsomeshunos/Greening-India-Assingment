"""
Projects routes.

GET    /projects       — list projects the user owns or has tasks assigned in
POST   /projects       — create a project (current user becomes owner)
GET    /projects/:id   — get project details including its tasks
PATCH  /projects/:id   — update name/description (owner only)
DELETE /projects/:id   — delete project and all its tasks (owner only)
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.database import get_conn, dict_cursor
from app.dependencies import get_current_user
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.schemas.task import TaskResponse

log = logging.getLogger(__name__)
router = APIRouter()


def _get_project_or_404(cur, project_id: str) -> dict:
    cur.execute("SELECT * FROM projects WHERE id = %s", (project_id,))
    project = cur.fetchone()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    return dict(project)


@router.get("", response_model=list[ProjectResponse])
def list_projects(current_user: dict = Depends(get_current_user)):
    """Return projects the user owns or has at least one task assigned to them in."""
    user_id = current_user["id"]
    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            cur.execute("""
                SELECT DISTINCT p.*
                FROM projects p
                LEFT JOIN tasks t ON t.project_id = p.id AND t.assignee_id = %s
                WHERE p.owner_id = %s OR t.id IS NOT NULL
                ORDER BY p.created_at DESC
            """, (user_id, user_id))
            rows = cur.fetchall()

    return [_serialize_project(r) for r in rows]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(body: ProjectCreate, current_user: dict = Depends(get_current_user)):
    if not body.name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "validation failed", "fields": {"name": "is required"}},
        )

    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            cur.execute(
                "INSERT INTO projects (name, description, owner_id) VALUES (%s, %s, %s) RETURNING *",
                (body.name.strip(), body.description, str(current_user["id"])),
            )
            project = dict(cur.fetchone())
            conn.commit()

    log.info("Project created: %s by user %s", project["id"], current_user["id"])
    return _serialize_project(project)


@router.get("/{project_id}")
def get_project(project_id: str, current_user: dict = Depends(get_current_user)):
    """Return project details along with all its tasks."""
    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            project = _get_project_or_404(cur, project_id)

            cur.execute(
                "SELECT * FROM tasks WHERE project_id = %s ORDER BY created_at ASC",
                (project_id,),
            )
            tasks = [_serialize_task(r) for r in cur.fetchall()]

    return {**_serialize_project(project), "tasks": tasks}


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    body: ProjectUpdate,
    current_user: dict = Depends(get_current_user),
):
    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            project = _get_project_or_404(cur, project_id)

            if str(project["owner_id"]) != str(current_user["id"]):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")

            # Only update fields that were actually provided
            updates = body.model_dump(exclude_none=True)
            if not updates:
                return _serialize_project(project)

            set_clause = ", ".join(f"{k} = %s" for k in updates)
            values = list(updates.values()) + [project_id]
            cur.execute(
                f"UPDATE projects SET {set_clause} WHERE id = %s RETURNING *",
                values,
            )
            updated = dict(cur.fetchone())
            conn.commit()

    return _serialize_project(updated)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: str, current_user: dict = Depends(get_current_user)):
    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            project = _get_project_or_404(cur, project_id)

            if str(project["owner_id"]) != str(current_user["id"]):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")

            cur.execute("DELETE FROM projects WHERE id = %s", (project_id,))
            conn.commit()

    log.info("Project deleted: %s", project_id)


@router.get("/{project_id}/stats")
def get_project_stats(project_id: str, current_user: dict = Depends(get_current_user)):
    """Task counts grouped by status and by assignee."""
    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            _get_project_or_404(cur, project_id)

            cur.execute("""
                SELECT status, COUNT(*) AS count
                FROM tasks
                WHERE project_id = %s
                GROUP BY status
            """, (project_id,))
            by_status = {row["status"]: row["count"] for row in cur.fetchall()}

            cur.execute("""
                SELECT
                    COALESCE(u.name, 'Unassigned') AS assignee_name,
                    t.assignee_id,
                    COUNT(*) AS count
                FROM tasks t
                LEFT JOIN users u ON u.id = t.assignee_id
                WHERE t.project_id = %s
                GROUP BY t.assignee_id, u.name
            """, (project_id,))
            by_assignee = [dict(row) for row in cur.fetchall()]

    return {"by_status": by_status, "by_assignee": by_assignee}


def _serialize_project(row: dict) -> dict:
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "description": row.get("description"),
        "owner_id": str(row["owner_id"]),
        "created_at": row["created_at"],
    }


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
