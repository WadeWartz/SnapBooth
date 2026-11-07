# AGENTS.md

## Repo state

- `src/backend/` — FastAPI + SQLAlchemy 2.0 (Async) + Alembic backend service (`SB-62` Account Authentication & RBAC implemented).
- `src/frontend/` — Intended React + Vite client application (currently scaffold).
- `specs/` — Spec Kit feature specifications, architecture plans, contracts, and task lists.
- `docs/requirement/`, `docs/analysis_and_design/`, `docs/management/`, `docs/test/` — Coursework documentation; place new docs in the matching directory.

## Backend Commands (`src/backend/`)

Run these commands from `src/backend/`:

- **Install dependencies**:
  ```powershell
  pip install -r requirements.txt
  ```
- **Run database migrations (Alembic)**:
  ```powershell
  alembic upgrade head
  ```
- **Run development server**:
  ```powershell
  uvicorn main:app --reload --port 8000
  ```
- **Run automated test suite (Contract + Integration tests)**:
  ```powershell
  pytest -v
  ```
