# AGENTS.md

## Repo state

Backend setup initiated (`src/backend/`):
- Package manifest: `src/backend/requirements.txt`
- Docker compose: `docker-compose.yml` (PostgreSQL 16 Alpine on port 5432)
- Environment template: `src/backend/.env.example`

## Tooling & Commands

### Backend (`src/backend/`)
- Install dependencies: `pip install -r src/backend/requirements.txt`
- Run local database: `docker compose up -d postgres`
- Database migrations: `alembic upgrade head` (from `src/backend/`)
- Run development server: `uvicorn app.main:app --reload --port 8000` (from `src/backend/`)
- Run tests: `pytest` (from `src/backend/`)

## Layout

- `src/frontend/` and `src/backend/` — intended app split.
- `docs/requirement/`, `docs/analysis_and_design/`, `docs/management/`, `docs/test/` — documentation; place new docs in the matching directory.

## Working notes

- `.gitignore` populated with Python and environment patterns.
- Backend configuration managed via `pydantic-settings` from `.env`.
