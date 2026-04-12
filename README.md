# TaskFlow

A minimal but real task management system. Users can register, log in, create projects, add tasks, and assign them to team members.

---

## 1. Overview

**What it does:** Authenticated users manage projects and tasks. Tasks have a status (todo / in_progress / done), priority (low / medium / high), an optional assignee and due date. Changing task status updates the UI immediately (optimistic update) and reverts if the API call fails.

**Tech stack:**

| Layer | Technology |
|---|---|
| Backend | Python 3.9 + FastAPI |
| Package manager | [UV](https://github.com/astral-sh/uv) |
| Database | PostgreSQL 16 |
| Migrations | Custom SQL runner (`backend/migrations/runner.py`) |
| Auth | JWT (PyJWT) + bcrypt |
| Frontend | Next.js 14 (App Router) + TypeScript |
| UI library | [shadcn/ui](https://ui.shadcn.com/) (Radix primitives + Tailwind) |
| Container | Docker Compose |

> **Note on language choice:** The assignment suggests Go; this submission uses Python + FastAPI instead. The API surface, data model, and auth behaviour are identical to the spec.

---

## 2. Architecture Decisions

### Backend

**FastAPI over Flask/Django:** FastAPI gives us automatic request validation via Pydantic, a clean dependency-injection system (used for auth), and self-documenting endpoints — without the ceremony of Django or the manual work of Flask.

**Raw SQL over an ORM:** The assignment explicitly forbids ORM auto-migration. Using `psycopg2` with a `RealDictCursor` keeps the database layer transparent and easy to audit. Every query is visible in the router file; nothing is hidden behind ORM magic.

**Custom migration runner:** Rather than pulling in Alembic (which is heavy and typically used with ORM models), we have a 60-line Python script that reads numbered `.up.sql` files, tracks applied migrations in a `schema_migrations` table, and runs any that are pending. Up and down files are both provided for every migration. It's simple enough to read in two minutes.

**Connection pool:** A `psycopg2.pool.ThreadedConnectionPool` (min 1, max 10) avoids the overhead of reconnecting on every request while staying thread-safe with FastAPI's synchronous route handlers.

**What was intentionally left out:**
- No refresh tokens — the 24-hour JWT is sufficient for an assignment.
- No role system beyond "owner" — the spec only needs owner vs. non-owner checks.
- No rate limiting — out of scope.

### Frontend

**Next.js App Router instead of plain React + React Router:** Next.js gives us server-side redirects via middleware (no flash of unauthenticated content), file-based routing, and a better developer experience. The middleware reads a cookie set at login time to decide whether to redirect.

**localStorage + cookie dual storage:** The JWT is stored in `localStorage` for client-side reads and mirrored to a cookie so the Next.js middleware can redirect server-side before the page renders. The cookie is cleared on logout.

**Optimistic status updates:** Changing a task's status updates the UI immediately. If the API returns an error, the previous value is restored and a toast is shown. This makes the app feel snappy on a fast connection and transparent on a slow one.

**shadcn/ui:** Ships accessible Radix primitives with Tailwind styling. Components live in `frontend/components/ui/` and are copy-pasted (not a runtime dependency), so there's no shadcn runtime overhead.

**What was intentionally left out:**
- No global state library (Redux, Zustand) — local hook state is enough for this scope.
- No server components for data fetching — all data fetching is done client-side to keep the auth flow simple (token is in localStorage, not available to server components without extra work).

---

## 3. Running Locally

Requirements: Docker and Docker Compose. Nothing else needs to be installed.

```bash
git clone https://github.com/your-name/taskflow-somesh
cd taskflow-somesh
cp .env.example .env
docker compose up
```

- API: http://localhost:8000
- Frontend: http://localhost:3000
- API docs (Swagger): http://localhost:8000/docs

The backend container automatically runs migrations and then seeds the database on first start.

---

## 4. Running Migrations

Migrations run automatically when the backend container starts. If you want to run them manually (e.g. against a local Postgres instance):

```bash
cd backend
DATABASE_URL=postgresql://taskflow:taskflow_secret@localhost:5432/taskflow \
  python -m migrations.runner
```

To apply seed data manually:

```bash
psql postgresql://taskflow:taskflow_secret@localhost:5432/taskflow \
  -f seeds/seed.sql
```

---

## 5. Test Credentials

The seed script creates one user:

```
Email:    test@example.com
Password: password123
```

Log in at http://localhost:3000/login to see a pre-populated project with three tasks in different states.

---

## 6. API Reference

Base URL: `http://localhost:8000`  
All endpoints except `/auth/*` require `Authorization: Bearer <token>`.

### Auth

**POST /auth/register**
```json
// Request
{ "name": "Jane Doe", "email": "jane@example.com", "password": "secret123" }

// Response 201
{ "token": "<jwt>", "user": { "id": "uuid", "name": "Jane Doe", "email": "jane@example.com" } }
```

**POST /auth/login**
```json
// Request
{ "email": "jane@example.com", "password": "secret123" }

// Response 200
{ "token": "<jwt>", "user": { "id": "uuid", "name": "Jane Doe", "email": "jane@example.com" } }
```

### Projects

| Method | Endpoint | Description |
|---|---|---|
| GET | `/projects` | List projects you own or have tasks in |
| POST | `/projects` | Create a project |
| GET | `/projects/:id` | Get project + its tasks |
| PATCH | `/projects/:id` | Update name/description (owner only) |
| DELETE | `/projects/:id` | Delete project and tasks (owner only) |
| GET | `/projects/:id/stats` | Task counts by status and assignee |

**POST /projects**
```json
// Request
{ "name": "Website Redesign", "description": "Q2 project" }

// Response 201
{ "id": "uuid", "name": "Website Redesign", "description": "Q2 project", "owner_id": "uuid", "created_at": "..." }
```

### Tasks

| Method | Endpoint | Description |
|---|---|---|
| GET | `/projects/:id/tasks` | List tasks; supports `?status=` and `?assignee=` |
| POST | `/projects/:id/tasks` | Create a task |
| PATCH | `/tasks/:id` | Update any task field (partial) |
| DELETE | `/tasks/:id` | Delete task (owner or assignee) |

**POST /projects/:id/tasks**
```json
// Request
{ "title": "Design homepage", "priority": "high", "assignee_id": "uuid", "due_date": "2026-05-01" }

// Response 201
{
  "id": "uuid", "title": "Design homepage", "status": "todo", "priority": "high",
  "project_id": "uuid", "assignee_id": "uuid", "due_date": "2026-05-01",
  "created_at": "...", "updated_at": "..."
}
```

**PATCH /tasks/:id**
```json
// Request (all fields optional)
{ "status": "in_progress", "priority": "medium", "due_date": "2026-05-15" }

// Response 200 — returns updated task object
```

### Error responses

```json
// 400
{ "error": "validation failed", "fields": { "email": "already in use" } }

// 401
{ "error": "unauthorized" }

// 403
{ "error": "forbidden" }

// 404
{ "error": "not found" }
```

---

## 7. What I'd Do With More Time

**Testing**
- The integration tests require a live Postgres instance; I'd add a `pytest` fixture that spins one up via Docker or `testcontainers-python` so CI works without manual setup.
- Add frontend tests with Playwright for the golden paths: login, create project, create task, change status.

**Auth UX**
- Token refresh — currently the app logs users out after 24 hours; a short-lived access token + refresh token pattern would be cleaner.
- Forgot password flow.

**Features**
- A `/users` endpoint so the task assignee picker shows all project members, not just the current user.
- Notifications when a task is assigned to you.
- Drag-and-drop Kanban board (the data model already supports it).

**Production readiness**
- The CORS `allow_origins` is hardcoded to `localhost:3000`; it should come from an environment variable.
- Add request IDs to log lines so distributed traces are easy to correlate.
- Database connection health-checks and retry logic at startup (currently the backend retries via Docker `depends_on: service_healthy`, which is good enough for local dev).
- The frontend Docker build doesn't pass `NEXT_PUBLIC_API_URL` at build time, so it defaults to `localhost:8000`. For a real deployment this should be set as a build arg or via Next.js runtime config.

**Code quality**
- Extract the `_serialize_*` helpers in the routers into a shared `serializers.py` — I duplicated the task serializer between `projects.py` and `tasks.py`.
- Add `mypy` strict checking to the backend.
