---
description: "Task list for Account Authentication & Role-Based Access Control (SB-62)"
---

# Tasks: Account Authentication & Role-Based Access Control (SB-62)

**Input**: Design documents from `/specs/001-account-auth-rbac/` (`plan.md`, `spec.md`, `data-model.md`, `contracts/auth-api.md`, `research.md`, `quickstart.md`)

**Prerequisites**: `plan.md` (required), `spec.md` (required for user stories), `research.md`, `data-model.md`, `contracts/auth-api.md`

**Tests**: Included per `/speckit-plan` input (`pytest` and `pytest-asyncio` with `httpx.AsyncClient`).

**Organization**: Tasks are grouped by user story (`US1` through `US4`) to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (`[US1]`, `[US2]`, `[US3]`, `[US4]`)
- Exact file paths and verbatim `data-model.md` constraints are included in descriptions

---

## Phase 1: Setup (Shared Backend Infrastructure)

**Purpose**: Initialize the `src/backend/` FastAPI project directory structure, dependency manifest, and environment templates.

- [X] T001 Create backend package directory hierarchy (`app/api/v1`, `app/core`, `app/db`, `app/models`, `app/schemas`, `app/services`, `alembic/versions`, `tests/contract`, `tests/integration`) with `__init__.py` files in `src/backend/`
- [X] T002 Create Python dependency manifest (`fastapi`, `uvicorn[standard]`, `sqlalchemy[asyncio]>=2.0`, `asyncpg`, `aiosqlite`, `alembic`, `pydantic>=2.0`, `pydantic-settings`, `email-validator`, `passlib[bcrypt]`, `bcrypt`, `python-jose[cryptography]`, `python-multipart`, `httpx`, `pytest`, `pytest-asyncio`) in `src/backend/requirements.txt`
- [X] T003 [P] Create environment variable template (`APP_ENV`, `SECRET_KEY`, `DATABASE_URL`, `ACCESS_TOKEN_EXPIRE_MINUTES=30`, `REFRESH_TOKEN_EXPIRE_DAYS=7`, `REMEMBER_ME_EXPIRE_DAYS=30`, `GUEST_TOKEN_EXPIRE_HOURS=24`, `PASSWORD_RESET_EXPIRE_MINUTES=15`, `GOOGLE_CLIENT_ID`) in `src/backend/.env.example`
- [X] T004 [P] Create pytest configuration (`asyncio_mode = auto`, `testpaths = tests`, `pythonpath = .`) in `src/backend/pytest.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core configuration, database session management, base ORM model, security primitives, uniform response envelope, and base `User` entity that MUST be complete before any user story can be implemented.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Implement environment settings loader using `pydantic-settings` (`BaseSettings`) in `src/backend/app/core/config.py`
- [X] T006 [P] Implement standardized API response envelope schema `ApiResponse[T]` (`{"success": bool, "data": Optional[T], "message": str}`) in `src/backend/app/schemas/common.py` and helper functions in `src/backend/app/core/responses.py`
- [X] T007 [P] Implement global FastAPI exception handlers (`HTTPException`, `RequestValidationError`, unhandled exceptions) returning the uniform error envelope in `src/backend/app/core/exceptions.py`
- [X] T008 Implement SQLAlchemy 2.0 `DeclarativeBase` and naming conventions in `src/backend/app/db/base.py` and async engine / `async_sessionmaker` (`get_db` dependency with commit/rollback context handling) in `src/backend/app/db/session.py`
- [X] T009 Create `User` SQLAlchemy ORM model for table `users` with verbatim constraints (`id`: `UUID PRIMARY KEY default uuid4`, `email`: `String(255) UNIQUE NOT NULL INDEX`, `hashed_password`: `String(255) NULLABLE`, `full_name`: `String(120) NOT NULL`, `avatar_url`: `String(512) NULLABLE`, `contact_info`: `String(255) NULLABLE`, `role`: `String(20) NOT NULL default 'host'` for `'host' | 'admin'`, `oauth_provider`: `String(30) NOT NULL default 'local'` for `'local' | 'google'`, `oauth_sub`: `String(255) NULLABLE INDEX`, `terms_accepted_at`: `DateTime(timezone=True) NOT NULL`, `is_active`: `Boolean NOT NULL default True`, `created_at`: `DateTime(timezone=True) NOT NULL server default now()`, `updated_at`: `DateTime(timezone=True) NOT NULL server default now() onupdate=now()`) in `src/backend/app/models/user.py`
- [X] T010 Implement cryptographic utilities (`hash_password` and `verify_password` via `passlib[bcrypt]`, `create_jwt_token` and `decode_jwt_token` via `python-jose[cryptography]` supporting `"type"` in `["access", "refresh", "guest"]` and `"role"` in `["host", "admin", "guest"]`, and `hash_reset_token` via `hashlib.sha256`) in `src/backend/app/core/security.py`
- [X] T011 Configure Alembic async migration environment in `src/backend/alembic.ini`, `src/backend/alembic/env.py`, and `src/backend/alembic/script.py.mako`
- [X] T012 Create FastAPI application entrypoint with CORS middleware, exception handlers, and `/api/v1` router mount in `src/backend/app/api/v1/router.py` and `src/backend/main.py`
- [X] T013 Create async pytest fixtures (`db_session` using isolated async SQLite/test DB and `async_client` using `httpx.AsyncClient` with `ASGITransport`) in `src/backend/tests/conftest.py`

**Checkpoint**: Foundation ready — user story implementation can now proceed.

---

## Phase 3: User Story 1 - Host Account Registration & Credential Sign-In (Priority: P1) 🎯 MVP

**Goal**: Enable Hosts to register with email, password complexity validation, full name, and terms consent, and enable Hosts/Admins to log in with email/password to receive JWT access and refresh tokens (including "Remember Me" 30-day refresh tokens) and refresh expired access tokens.

**Independent Test**: Register a new Host account at `POST /api/v1/auth/register`, log in at `POST /api/v1/auth/login` with both `remember_me=false` and `remember_me=true`, and exchange the refresh token at `POST /api/v1/auth/refresh` for a new access token.

### Tests for User Story 1

> **NOTE: Write these tests FIRST and ensure they FAIL before implementation.**

- [X] T014 [P] [US1] Write contract tests verifying the `{"success", "data", "message"}` response envelope and `422`/`400`/`401` schemas for `/api/v1/auth/register`, `/api/v1/auth/login`, and `/api/v1/auth/refresh` in `src/backend/tests/contract/test_auth_contracts.py`
- [X] T015 [P] [US1] Write integration tests covering Host registration (valid registration, duplicate email rejection, weak password rejection, `terms_accepted=false` rejection, email lowercase normalization) and login/refresh (`remember_me` expiry difference, invalid credentials, deactivated account `403`) in `src/backend/tests/integration/test_host_auth.py`

### Implementation for User Story 1

- [X] T016 [P] [US1] Create Pydantic request/response schemas for registration, login, and token refresh (`RegisterRequest` enforcing `email.strip().lower()`, password complexity `8 <= len(password) <= 128` with `\d` and special character `[!@#$%^&*(),.?":{}|<>\-_=+\[\]\\;'/`~]`, `full_name` max 120 chars, and `terms_accepted == True`; `LoginRequest`; `RefreshTokenRequest`; `TokenPairResponse`) in `src/backend/app/schemas/auth.py`
- [X] T017 [P] [US1] Create `UserRead` Pydantic response schema (excluding `hashed_password`) in `src/backend/app/schemas/user.py`
- [X] T018 [US1] Implement Host registration, email/password authentication, `remember_me` refresh token lifetime selection (7 days vs 30 days), and refresh token rotation/verification in `src/backend/app/services/auth_service.py`
- [X] T019 [US1] Implement `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, and `POST /api/v1/auth/refresh` route handlers in `src/backend/app/api/v1/auth.py` and register router in `src/backend/app/api/v1/router.py`

**Checkpoint**: User Story 1 (MVP) is complete and independently testable via `pytest src/backend/tests/integration/test_host_auth.py`.

---

## Phase 4: User Story 2 - Role-Based Access Control & Host Profile Management (Priority: P1)

**Goal**: Enforce strict role-based route protection (`Host`, `Admin`, `Guest`) via reusable FastAPI dependencies and allow authenticated Hosts and Admins to view/update their profile (enforcing Cloudinary-only `avatar_url`) and change their password.

**Independent Test**: Authenticate as a Host, call `GET /api/v1/users/me`, update profile at `PATCH /api/v1/users/me` (verifying non-Cloudinary URLs are rejected), change password at `POST /api/v1/users/me/change-password`, and verify `GET /api/v1/users/admin-check` returns `403 Forbidden` for `Host`/`Guest` and `200 OK` for `Admin`.

### Tests for User Story 2

- [X] T020 [P] [US2] Write integration tests for RBAC guards (`require_host`, `require_admin`, `require_guest` with `401` and `403` verification), profile retrieval/update, Cloudinary `avatar_url` validation (`^https://res\.cloudinary\.com/.+`), and password change in `src/backend/tests/integration/test_rbac_and_profile.py`

### Implementation for User Story 2

- [X] T021 [P] [US2] Implement FastAPI security dependencies (`OAuth2PasswordBearer`, `get_current_user`, `require_host`, `require_admin`, `require_guest`) checking token `"type"`, `"role"`, and `user.is_active == True` in `src/backend/app/core/deps.py`
- [X] T022 [P] [US2] Add `UserUpdate` schema (validating `full_name` max 120 chars, `contact_info` max 255 chars, and `avatar_url` max 512 chars matching `^https://res\.cloudinary\.com/.+` if non-null) and `ChangePasswordRequest` schema (validating password complexity and `new_password == confirm_password`) in `src/backend/app/schemas/user.py`
- [X] T023 [US2] Implement profile update and password change business logic (verifying `current_password` before updating `hashed_password`) in `src/backend/app/services/user_service.py`
- [X] T024 [US2] Implement `GET /api/v1/users/me`, `PATCH /api/v1/users/me`, `POST /api/v1/users/me/change-password`, and `GET /api/v1/users/admin-check` endpoints in `src/backend/app/api/v1/users.py` and mount in `src/backend/app/api/v1/router.py`

**Checkpoint**: User Stories 1 and 2 are complete and independently verified.

---

## Phase 5: User Story 3 - Frictionless Ephemeral Guest Session Identity (Priority: P2)

**Goal**: Issue zero-registration, event-scoped Guest JWT session tokens with optional custom nicknames or creative auto-generated fallback nicknames (e.g., `Guest_842`), and allow guests to update their nickname during an active session.

**Independent Test**: Call `POST /api/v1/auth/guest` with and without a nickname, inspect the returned Guest JWT claims (`sub`, `event_id`, `nickname`, `role="guest"`, `type="guest"`), update the nickname via `PATCH /api/v1/auth/guest/nickname`, and verify a Guest token cannot access Host/Admin routes.

### Tests for User Story 3

- [X] T025 [P] [US3] Write integration tests for ephemeral guest session initialization (custom nickname vs fallback `Guest_XXX` generation), mid-session nickname update, and cross-event/cross-role isolation in `src/backend/tests/integration/test_guest_identity.py`

### Implementation for User Story 3

- [X] T026 [P] [US3] Add `GuestSessionRequest` (`event_id` required non-empty, optional `nickname` 1–50 chars), `GuestNicknameUpdateRequest` (`nickname` required 1–50 chars), `GuestPrincipal`, and `GuestTokenResponse` schemas in `src/backend/app/schemas/auth.py`
- [X] T027 [US3] Implement fallback nickname generator and ephemeral guest JWT issuance/refresh functions in `src/backend/app/services/auth_service.py`
- [X] T028 [US3] Implement `POST /api/v1/auth/guest` and `PATCH /api/v1/auth/guest/nickname` (protected by `Depends(require_guest)`) in `src/backend/app/api/v1/auth.py`

**Checkpoint**: User Stories 1, 2, and 3 are complete and independently verified.

---

## Phase 6: User Story 4 - Password Recovery & 1-Click Social Onboarding (Priority: P3)

**Goal**: Provide single-use, 15-minute password reset tokens for forgotten Host passwords and 1-click Google OAuth 2.0 sign-in for Hosts.

**Independent Test**: Trigger `POST /api/v1/auth/forgot-password`, consume the token at `POST /api/v1/auth/reset-password`, verify replay of the consumed token fails with `400 Bad Request`, and authenticate via `POST /api/v1/auth/google` with a mocked Google token verification response.

### Tests for User Story 4

- [X] T029 [P] [US4] Write integration tests for forgot-password enumeration safety, single-use reset token consumption, replay/expiration rejection, and Google OAuth 2.0 account creation/linking in `src/backend/tests/integration/test_recovery_oauth.py`

### Implementation for User Story 4

- [X] T030 [P] [US4] Create `PasswordResetToken` SQLAlchemy ORM model for table `password_reset_tokens` with verbatim constraints (`id`: `UUID PRIMARY KEY default uuid4`, `user_id`: `UUID FOREIGN KEY (users.id) ON DELETE CASCADE INDEX`, `token_hash`: `String(64) UNIQUE NOT NULL INDEX`, `expires_at`: `DateTime(timezone=True) NOT NULL`, `used_at`: `DateTime(timezone=True) NULLABLE`, `created_at`: `DateTime(timezone=True) NOT NULL server default now()`) in `src/backend/app/models/password_reset.py` and export in `src/backend/app/models/__init__.py`
- [X] T031 [P] [US4] Add `ForgotPasswordRequest`, `ResetPasswordRequest` (enforcing password complexity and `new_password == confirm_password`), and `GoogleAuthRequest` (`id_token` required, `remember_me` bool) schemas in `src/backend/app/schemas/auth.py`
- [X] T032 [US4] Implement password reset token creation (15-min expiry, SHA-256 hash storage), single-use reset consumption (`used_at` timestamp update), and asynchronous Google `id_token` verification via `httpx.AsyncClient` in `src/backend/app/services/auth_service.py`
- [X] T033 [US4] Implement `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password`, and `POST /api/v1/auth/google` endpoints in `src/backend/app/api/v1/auth.py`

**Checkpoint**: All 4 user stories (`US1`–`US4`) are functional and independently tested.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Finalize Alembic database migration script, update repository documentation in `AGENTS.md`, and run full test suite validation.

- [X] T034 Create initial Alembic migration script creating `users` and `password_reset_tokens` tables with all indexes and constraints in `src/backend/alembic/versions/0001_create_users_and_reset_tokens.py`
- [X] T035 [P] Record backend setup, `uvicorn` dev server, `alembic` migration, and `pytest` verification commands in `AGENTS.md`
- [X] T036 Execute full backend test suite (`pytest -v`) in `src/backend/` to verify 100% pass rate across all contract and integration tests

---

## Dependencies & Execution Order

### Phase Dependencies

```mermaid
flowchart TD
    P1["Phase 1: Setup (T001-T004)"] --> P2["Phase 2: Foundational (T005-T013)"]
    P2 --> P3["Phase 3: US1 - Host Register & Login (T014-T019) 🎯 MVP"]
    P3 --> P4["Phase 4: US2 - RBAC & Profile (T020-T024)"]
    P2 --> P5["Phase 5: US3 - Ephemeral Guest Identity (T025-T028)"]
    P3 --> P6["Phase 6: US4 - Password Recovery & Google OAuth (T029-T033)"]
    P4 & P5 & P6 --> P7["Phase 7: Polish & Migrations (T034-T036)"]
```

- **Phase 1 (Setup)**: No dependencies — starts immediately.
- **Phase 2 (Foundational)**: Depends on Phase 1 — blocks all User Stories.
- **Phase 3 (`US1` - P1)**: Depends on Phase 2 — delivers core Host registration, login, and refresh tokens.
- **Phase 4 (`US2` - P1)**: Depends on Phase 3 — adds RBAC dependencies and `/api/v1/users/*` profile management.
- **Phase 5 (`US3` - P2)**: Depends on Phase 2 (and `require_guest` from `T021`) — can run in parallel with `US2`/`US4`.
- **Phase 6 (`US4` - P3)**: Depends on Phase 3 — adds `PasswordResetToken` model, forgot/reset password, and Google OAuth.
- **Phase 7 (Polish)**: Depends on completion of `US1`–`US4`.

---

## Parallel Execution Examples

### Within Phase 2 (Foundational):
```text
Task T006: Implement ApiResponse[T] envelope in src/backend/app/schemas/common.py
Task T007: Implement global exception handlers in src/backend/app/core/exceptions.py
```

### Within User Story 1 (`US1`):
```text
Task T014: Write contract tests in src/backend/tests/contract/test_auth_contracts.py
Task T015: Write integration tests in src/backend/tests/integration/test_host_auth.py
Task T016: Create auth Pydantic schemas in src/backend/app/schemas/auth.py
Task T017: Create UserRead Pydantic schema in src/backend/app/schemas/user.py
```

### Across User Stories (After `T021` RBAC dependencies):
```text
Developer A: Phase 4 (US2 Profile & Password Change in app/services/user_service.py & app/api/v1/users.py)
Developer B: Phase 5 (US3 Guest Identity in app/services/auth_service.py & app/api/v1/auth.py)
```

---

## Implementation Strategy

1. **MVP First (Phase 1 + Phase 2 + Phase 3 `US1`)**: Establish the FastAPI + SQLAlchemy Async foundation and deliver working Host registration, login, and JWT refresh first.
2. **Incremental Delivery**:
   - Add `US2` (RBAC guards + Profile management) so downstream modules (`SB-63` Event Management) can immediately use `Depends(require_host)`.
   - Add `US3` (Ephemeral Guest Identity) so `SB-63` Guest Join flow can issue scoped guest tokens.
   - Add `US4` (Password Recovery + Google OAuth 2.0) and finalize Alembic migrations in Phase 7.
