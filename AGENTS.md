# AGENTS.md

## Repo state

- `src/backend/` — FastAPI + SQLAlchemy 2.0 (Async) + Alembic backend service (`SB-62` Account Authentication & RBAC, `SB-63` Photobooth Session & Event Management, and `SB-64` Sticker & Asset Management implemented; database models & seed scripts available).
- `src/frontend/` — Intended React + Vite client application (currently scaffold).
- `specs/` — Spec Kit feature specifications, architecture plans, contracts, and task lists (`001-setup-database`, `002-account-auth-rbac`, `003-sticker-asset-management`, `004-session-event-management`).
- `docs/requirement/`, `docs/analysis_and_design/`, `docs/management/`, `docs/test/` — Coursework documentation; place new docs in the matching directory.

## Backend Setup & Commands (`src/backend/`)

Backend setup files:
- Package manifest: `src/backend/requirements.txt`
- Docker compose: `docker-compose.yml` (PostgreSQL 16 Alpine on port 5432)
- Environment template: `src/backend/.env.example`

Run these commands from `src/backend/` (or repository root where specified):

- **Install dependencies**:
  ```powershell
  pip install -r requirements.txt
  ```
- **Run local database (from root)**:
  ```powershell
  docker compose up -d postgres
  ```
- **Run database migrations (Alembic)**:
  ```powershell
  alembic upgrade head
  ```
- **Run development server**:
  ```powershell
  uvicorn app.main:app --reload --port 8000
  ```
- **Run automated test suite**:
  ```powershell
  pytest -v
  ```

## Working notes

- `.gitignore` populated with Python and environment patterns.
- Backend configuration managed via `pydantic-settings` from `.env`.
