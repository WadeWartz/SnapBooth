# Implementation Plan: Account Authentication & Role-Based Access Control (SB-62)

**Branch**: `feature/SB-62-be-account-auth` | **Date**: 2026-11-06 | **Spec**: [spec.md](file:///C:/Users/phtun/SnapBooth/specs/001-account-auth-rbac/spec.md)

**Input**: Feature specification from `specs/001-account-auth-rbac/spec.md`

## Summary

Implement the foundational backend authentication, identity management, and Role-Based Access Control (RBAC) service for SnapBooth (`SB-62`). This includes scaffolding the asynchronous FastAPI + SQLAlchemy 2.0 (`asyncpg`) + Alembic backend in `src/backend/`, implementing Host/Admin credential registration and login (`passlib[bcrypt]`, `python-jose[cryptography]`), Google OAuth 2.0 sign-in, single-use time-limited password recovery, Host profile management (enforcing Cloudinary-only avatar URLs), stateless ephemeral Guest session token issuance with fallback nicknames, and reusable FastAPI security dependencies for `Host`, `Admin`, and `Guest` roles.

## Technical Context

**Language/Version**: Python 3.10+  
**Primary Dependencies**: `fastapi`, `uvicorn[standard]`, `sqlalchemy[asyncio]>=2.0`, `asyncpg`, `alembic`, `pydantic>=2.0`, `pydantic-settings`, `email-validator`, `passlib[bcrypt]`, `bcrypt`, `python-jose[cryptography]`, `python-multipart`, `httpx`  
**Storage**: PostgreSQL (production/development via `asyncpg`); SQLite async (`aiosqlite`) supported as isolated test fixture override for fast local `pytest` execution  
**Testing**: `pytest`, `pytest-asyncio`, `httpx` (`AsyncClient` with `ASGITransport`)  
**Target Platform**: ASGI Web Server (Linux / Windows local development, Render cloud hosting)  
**Project Type**: Backend REST API Service (`src/backend/`)  
**Performance Goals**: $\ge 95\%$ of authentication and token verification requests complete in $< 200\text{ ms}$ (well within NFR-PER-02 $< 2\text{ s}$)  
**Constraints**: Zero local file storage (avatars must be Cloudinary HTTPS URLs); 100% async I/O (`async def` / `await`); uniform JSON response envelope `{"success": bool, "data": ..., "message": str}`  
**Scale/Scope**: Supports Hosts, Admins, and $\ge 50$ concurrent ephemeral Guests per event session

## Constitution Check

*GATE: Passed prior to Phase 0 research and re-verified after Phase 1 design.*

| Constitution Principle / Standard | Status | Verification in Design |
| :--- | :---: | :--- |
| **1.1 Security & Secrets Governance** (`pydantic-settings`, no hardcoded secrets) | ✅ PASS | Managed via `app/core/config.py` using `pydantic-settings` and `.env.example`. |
| **1.2 Zero Local File Storage Policy** (Cloudinary URLs only) | ✅ PASS | Profile `avatar_url` validated via regex to accept only `https://res.cloudinary.com/...` URLs; no local disk writes. |
| **1.3 Frictionless Guest Experience** (No registration for guests) | ✅ PASS | `POST /api/v1/auth/guest` issues scoped ephemeral Guest JWTs with auto-generated fallback nicknames (`Guest_XXX`) without DB registration. |
| **2.2 Backend Stack Compliance** (FastAPI, SQLAlchemy Async, Alembic, passlib, python-jose) | ✅ PASS | Exact libraries used in `requirements.txt` and `app/` architecture. |
| **3. Directory Structure** (`src/backend/app/{api,core,db,models,schemas,services}`) | ✅ PASS | Matches Constitution Section 3 tree verbatim. |
| **4.1 Async Execution & Type Strictness** (`async def`, Pydantic schemas everywhere) | ✅ PASS | All DB queries, OAuth HTTP calls, and route handlers are asynchronous with strict Pydantic request/response models. |
| **4.1.5 Uniform API Response Format** (`{"success": true, "data": {}, "message": "..."}`) | ✅ PASS | Enforced via generic `ApiResponse[T]` schema and custom FastAPI exception handlers. |

## Project Structure

### Documentation (this feature)

```text
specs/001-account-auth-rbac/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/
│   └── auth-api.md      # Phase 1 REST API endpoint contracts
├── checklists/
│   └── requirements.md  # Spec quality validation checklist
└── tasks.md             # Phase 2 output (/speckit-tasks command)
```

### Source Code (repository root)

```text
src/backend/
├── app/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py            # Aggregates v1 routers
│   │       ├── auth.py              # /api/v1/auth/* endpoints (Host, Admin, OAuth, Reset, Guest)
│   │       └── users.py             # /api/v1/users/* endpoints (Profile, Change Password, Admin check)
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                # pydantic-settings Settings class
│   │   ├── exceptions.py            # Uniform error & HTTPException handlers
│   │   ├── responses.py             # Generic ApiResponse[T] envelope helper
│   │   ├── security.py              # bcrypt hashing, JWT encode/decode, SHA-256 reset token hashing
│   │   └── deps.py                  # OAuth2PasswordBearer & RBAC guards (require_host, require_admin, require_guest)
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py                  # DeclarativeBase and metadata convention
│   │   └── session.py               # create_async_engine, async_sessionmaker, get_db dependency
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py                  # User SQLAlchemy ORM model
│   │   └── password_reset.py        # PasswordResetToken SQLAlchemy ORM model
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py                # ApiResponse[T] schema
│   │   ├── auth.py                  # Register, Login, Token, GoogleAuth, Forgot/Reset Password, Guest schemas
│   │   └── user.py                  # UserRead, UserUpdate, ChangePassword schemas
│   └── services/
│       ├── __init__.py
│       ├── auth_service.py          # Registration, login, refresh, Google OAuth, password recovery, guest tokens
│       └── user_service.py          # Profile retrieval, Cloudinary avatar validation, password change
├── alembic/
│   ├── env.py                       # Async Alembic migration environment
│   ├── script.py.mako
│   └── versions/
│       └── 0001_create_users_and_reset_tokens.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Async test DB fixture & httpx AsyncClient fixture
│   ├── contract/
│   │   └── test_auth_contracts.py   # Response envelope & schema validation tests
│   └── integration/
│       ├── test_host_auth.py        # US1: Register, login, remember_me, refresh
│       ├── test_rbac_and_profile.py # US2: Role guards, profile update, Cloudinary check, change password
│       ├── test_guest_identity.py   # US3: Ephemeral guest token, fallback nickname, nickname update
│       └── test_recovery_oauth.py   # US4: Forgot/reset password single-use enforcement & Google OAuth
├── .env.example
├── alembic.ini
├── main.py                          # FastAPI application entrypoint & CORS middleware
├── pytest.ini
└── requirements.txt
```

**Structure Decision**: Web application backend layout rooted at `src/backend/` exactly as mandated in Section 3 of `.specify/memory/constitution.md`, keeping `src/frontend/` decoupled for the Frontend team.

## Complexity Tracking

No constitution violations exist. All design choices strictly follow the libraries and architectural patterns mandated in `.specify/memory/constitution.md`.
