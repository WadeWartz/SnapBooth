---
description: "Task list for Photobooth Session & Event Management (SB-63)"
---

# Tasks: Photobooth Session & Event Management (SB-63)

**Input**: Design documents from `/specs/004-session-event-management/` (`plan.md`, `spec.md`, `data-model.md`, `contracts/event-api.md`, `research.md`, `quickstart.md`)

**Prerequisites**: `plan.md` (required), `spec.md` (required for user stories), `research.md`, `data-model.md`, `contracts/event-api.md`

**Tests**: Included per `plan.md` (`pytest` and `pytest-asyncio` with `httpx.AsyncClient` and mocked Cloudinary uploads).

**Organization**: Tasks are grouped by user story (`US1` through `US4`) to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (`[US1]`, `[US2]`, `[US3]`, `[US4]`)
- Exact file paths and verbatim `data-model.md` constraints are included in descriptions

---

## Phase 1: Setup (Shared Backend Infrastructure & Dependencies)

**Purpose**: Ensure QR generation dependencies and environment configuration for Guest join URLs are registered in `src/backend/`.

- [X] T001 Add `qrcode[pil]>=7.4.2` alongside `Pillow>=10.2.0` in `src/backend/requirements.txt`
- [X] T002 [P] Add `FRONTEND_URL: str = "http://localhost:5173"` setting to `Settings` class in `src/backend/app/core/config.py` and document `FRONTEND_URL` in `src/backend/.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Ensure SQLAlchemy `JSONB` compatibility with in-memory SQLite test fixtures, verify `Event` and `GuestSession` ORM models, and establish shared Pydantic schemas and QR/code generation helpers before user story endpoints are built.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Register SQLAlchemy `@compiles(JSONB, "sqlite")` compiler adapter rendering `"JSON"` in `src/backend/app/models/base.py` so `Base.metadata.create_all` works seamlessly with `sqlite+aiosqlite:///:memory:` in `pytest`
- [X] T004 [P] Verify `Event` (`events` table with `id`: `UUID PK`, `host_id`: `UUID FK(users.id, ondelete="CASCADE") NOT NULL INDEX`, `title`: `VARCHAR(150) NOT NULL`, `description`: `TEXT NULL`, `event_code`: `VARCHAR(8) UNIQUE NOT NULL INDEX`, `qr_code_url`: `TEXT NOT NULL`, `status`: `VARCHAR(20) NOT NULL default="draft" CHECK IN ('draft', 'active', 'locked', 'archived')`, `is_moderated`: `BOOLEAN NOT NULL default=False`, `countdown_sec`: `INTEGER NOT NULL default=5 CHECK IN (3, 5, 10)`, `allowed_layouts`: `JSONB NOT NULL default=["1x4", "2x2"]`, `start_time`: `TIMESTAMPTZ NULL`, `end_time`: `TIMESTAMPTZ NULL`, `created_at`, `updated_at`, `deleted_at`) in `src/backend/app/models/event.py` and `GuestSession` (`guest_sessions` table with `id`: `UUID PK`, `event_id`: `UUID FK(events.id, ondelete="CASCADE") NOT NULL INDEX`, `display_name`: `VARCHAR(60) NOT NULL default="Khách tham gia"`, `device_fingerprint`: `TEXT NULL`, `token_hash`: `VARCHAR(255) UNIQUE NOT NULL INDEX`, `joined_at`, `last_active_at`) in `src/backend/app/models/guest_session.py`
- [X] T005 Create Pydantic schemas in `src/backend/app/schemas/event.py` (`AllowedLayout = Literal["1x4", "2x2", "polaroid", "single"]`, `EventStatus = Literal["draft", "active", "locked", "archived"]`, `CountdownSec = Literal[3, 5, 10]`, `EventCreateRequest` with `title` trimmed `1..150` chars, `description` max `2000` chars, `status` default `"draft"`, `is_moderated` default `False`, `countdown_sec` default `5`, `allowed_layouts` non-empty deduplicated list default `["1x4", "2x2"]`, optional `start_time` / `end_time` with validator `end_time > start_time`, `EventUpdateRequest`, `EventStatusUpdateRequest`, `EventRead`, `EventListResponse`, `EventPublicRead`, `GuestJoinRequest` with optional `display_name` max `60` chars and `device_fingerprint` max `255` chars, and `GuestJoinResponse`) and export them in `src/backend/app/schemas/__init__.py`
- [X] T006 Implement foundational helpers in `src/backend/app/services/event_service.py` for: (a) cryptographically random 8-character uppercase alphanumeric `event_code` generation (`ABCDEFGHJKLMNPQRSTUVWXYZ23456789`) with database uniqueness check and up to 10 retries, and (b) in-memory PNG QR code generation (`qrcode[pil]` + `io.BytesIO` encoding `{settings.FRONTEND_URL}/join/{event_code}`) uploaded directly via `cloudinary_service.upload_asset_image(file_bytes, public_id=f"qr_{event_code}", folder="snapbooth/qrcodes")` with zero local disk writes

**Checkpoint**: Foundation ready — user story implementation can now proceed.

---

## Phase 3: User Story 1 - Host Event Creation & Automatic QR Code Provisioning (Priority: P1) 🎯 MVP

**Goal**: Enable authenticated Hosts and Admins to create photobooth event sessions with studio configuration (`countdown_sec`, `allowed_layouts`, `is_moderated`, optional `start_time`/`end_time`), automatically generating a unique 8-character `event_code` and uploading a static QR code PNG to Cloudinary.

**Independent Test**: Authenticate as a Host, call `POST /api/v1/events` with valid and invalid payloads, and verify `201 Created` returns a persisted event with an 8-character uppercase `event_code`, a Cloudinary `qr_code_url`, default or custom studio settings, and proper `422`/`401`/`403` error handling.

### Tests for User Story 1

> **NOTE: Write these tests FIRST and ensure they FAIL before implementation.**

- [X] T007 [P] [US1] Write contract tests verifying the `{"success", "data", "message"}` response envelope and `422`/`401`/`403` error responses for `POST /api/v1/events` (invalid `countdown_sec=7`, empty `allowed_layouts=[]`, invalid layout `"3x3"`, `end_time <= start_time`, unauthenticated/guest rejection) in `src/backend/tests/contract/test_event_contracts.py`
- [X] T008 [P] [US1] Write integration tests for Host event creation (custom studio parameters, default studio parameters, 8-char uppercase `event_code` uniqueness, mocked in-memory QR upload to Cloudinary without local file creation) in `src/backend/tests/integration/test_event_crud.py`

### Implementation for User Story 1

- [X] T009 [US1] Implement `create_event(db: AsyncSession, host: User, payload: EventCreateRequest) -> Event` in `src/backend/app/services/event_service.py`
- [X] T010 [US1] Create `router = APIRouter(prefix="/events", tags=["Events"])` with `POST /api/v1/events` endpoint (`status_code=201`, `Depends(require_host)`) in `src/backend/app/api/v1/events.py` and mount `events.router` in `src/backend/app/api/v1/router.py`

**Checkpoint**: User Story 1 (MVP) is complete and independently testable via `pytest tests/contract/test_event_contracts.py tests/integration/test_event_crud.py -v`.

---

## Phase 4: User Story 2 - Host Event Dashboard Listing, Configuration Updates & QR Regeneration (Priority: P1)

**Goal**: Enable Hosts to list their own non-deleted events with pagination and status filtering, inspect event details, update mutable event configurations, and regenerate the Cloudinary QR code image, while enforcing strict owner-or-admin authorization.

**Independent Test**: Create events under two different Host accounts, verify `GET /api/v1/events` isolates each Host's own events and supports `page`, `size`, and `status` filters, verify `GET /api/v1/events/{event_id}`, `PATCH /api/v1/events/{event_id}`, and `POST /api/v1/events/{event_id}/qr` succeed for the owner (and Admin) and return `403 Forbidden` for another Host.

### Tests for User Story 2

- [X] T011 [P] [US2] Expand integration tests in `src/backend/tests/integration/test_event_crud.py` covering paginated listing (`page`, `size`, `status` filter, owner isolation, Admin visibility), event detail retrieval (`GET /api/v1/events/{event_id}`), partial configuration updates (`PATCH /api/v1/events/{event_id}` including time window validation against existing timestamps), QR regeneration (`POST /api/v1/events/{event_id}/qr`), and `403 Forbidden` cross-host protection

### Implementation for User Story 2

- [X] T012 [US2] Implement `list_events`, `get_event_for_host_or_admin` (enforcing `event.deleted_at is None` and `event.host_id == user.id or user.role == "admin"`), `update_event` (blocking standard Host edits when `event.status == "archived"` and validating `end_time > start_time`), and `regenerate_event_qr` in `src/backend/app/services/event_service.py`
- [X] T013 [US2] Implement `GET /api/v1/events`, `GET /api/v1/events/{event_id}`, `PATCH /api/v1/events/{event_id}` (and `PUT /api/v1/events/{event_id}`), and `POST /api/v1/events/{event_id}/qr` endpoints in `src/backend/app/api/v1/events.py`

**Checkpoint**: User Stories 1 and 2 are complete and independently verified.

---

## Phase 5: User Story 3 - Event Lifecycle State Management & Soft Deletion (Priority: P2)

**Goal**: Enable owning Hosts (and Admins) to transition event lifecycle status across `draft`, `active`, `locked`, and `archived`, and soft-delete events (`deleted_at` timestamp).

**Independent Test**: Transition an event across `draft` → `active` → `locked` → `archived` via `PATCH /api/v1/events/{event_id}/status`, verify standard Hosts cannot reopen an `archived` event (`400 Bad Request`) while Admins can, and soft-delete an event via `DELETE /api/v1/events/{event_id}` to confirm it disappears from listings and returns `404 Not Found` on subsequent access.

### Tests for User Story 3

- [X] T014 [P] [US3] Write integration tests for lifecycle state transitions (`draft` → `active` → `locked` → `archived`, `archived` immutability for non-admin Hosts, Admin override) and soft deletion (`DELETE /api/v1/events/{event_id}` setting `deleted_at` and excluding from list/detail/public lookup) in `src/backend/tests/integration/test_event_lifecycle.py`

### Implementation for User Story 3

- [X] T015 [US3] Implement `update_event_status(db: AsyncSession, event_id: uuid.UUID, user: User, payload: EventStatusUpdateRequest) -> Event` and `soft_delete_event(db: AsyncSession, event_id: uuid.UUID, user: User) -> None` in `src/backend/app/services/event_service.py`
- [X] T016 [US3] Implement `PATCH /api/v1/events/{event_id}/status` and `DELETE /api/v1/events/{event_id}` endpoints in `src/backend/app/api/v1/events.py`

**Checkpoint**: User Stories 1, 2, and 3 are complete and independently verified.

---

## Phase 6: User Story 4 - Frictionless Guest Event Lookup & Session Onboarding (Priority: P1)

**Goal**: Allow unauthenticated Guests to look up public event studio configuration by `event_code` (case-insensitive) and join an `active`, in-schedule event to receive a persisted `GuestSession` record and a signed, event-scoped Guest JWT token.

**Independent Test**: Look up an active event at `GET /api/v1/events/code/{event_code}` using lowercase/padded code, join at `POST /api/v1/events/code/{event_code}/join` with and without `display_name`, verify `GuestSession` is stored in PostgreSQL with SHA-256 `token_hash` and `device_fingerprint`, and verify join attempts on `draft`, `locked`, `archived`, soft-deleted, or out-of-schedule events are rejected.

### Tests for User Story 4

- [X] T017 [P] [US4] Write integration tests for public event lookup (`GET /api/v1/events/code/{event_code}` case-insensitivity, `is_accepting_guests` calculation, `404` on deleted/unknown code) and guest session onboarding (`POST /api/v1/events/code/{event_code}/join` custom `display_name`, fallback nickname, `GuestSession` DB persistence with `token_hash` and `device_fingerprint`, and `403`/`404` rejection for `draft`, `locked`, `archived`, soft-deleted, future `start_time`, and past `end_time`) in `src/backend/tests/integration/test_guest_join.py`

### Implementation for User Story 4

- [X] T018 [US4] Implement `is_event_accepting_guests(event: Event, now: datetime) -> Tuple[bool, Optional[str]]`, `get_public_event_by_code(db: AsyncSession, event_code: str) -> EventPublicRead`, and `join_event_by_code(db: AsyncSession, event_code: str, payload: GuestJoinRequest) -> GuestJoinResponse` in `src/backend/app/services/event_service.py`
- [X] T019 [US4] Update `_find_event_for_guest` and `create_guest_session` in `src/backend/app/services/auth_service.py` so `POST /api/v1/auth/guest` also enforces `status == "active"`, `not event.is_deleted`, and schedule window (`start_time` / `end_time`) when the referenced `Event` exists in the database
- [X] T020 [US4] Implement `GET /api/v1/events/code/{event_code}` and `POST /api/v1/events/code/{event_code}/join` (`status_code=201`) in `src/backend/app/api/v1/events.py`

**Checkpoint**: All 4 user stories (`US1`–`US4`) are functional and independently tested.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Verify full regression suite across `001-setup-database`, `002-account-auth-rbac`, `003-sticker-asset-management`, and `004-session-event-management`, and update `AGENTS.md`.

- [X] T021 [P] Update `AGENTS.md` repo state summary to note that `SB-63` Photobooth Session & Event Management (`004-session-event-management`) is implemented
- [X] T022 Execute full backend test suite (`pytest -v`) in `src/backend/` to verify 100% pass rate across all existing and new contract/integration tests

---

## Dependencies & Execution Order

### Phase Dependencies

```mermaid
flowchart TD
    P1["Phase 1: Setup (T001-T002)"] --> P2["Phase 2: Foundational (T003-T006)"]
    P2 --> P3["Phase 3: US1 - Host Event Creation & QR (T007-T010) 🎯 MVP"]
    P3 --> P4["Phase 4: US2 - Host Listing, Update & QR Regen (T011-T013)"]
    P3 --> P5["Phase 5: US3 - Event Lifecycle & Soft Delete (T014-T016)"]
    P3 --> P6["Phase 6: US4 - Guest Lookup & Join Onboarding (T017-T020)"]
    P4 & P5 & P6 --> P7["Phase 7: Polish & Full Test Suite (T021-T022)"]
```

- **Phase 1 (Setup)**: No dependencies — starts immediately.
- **Phase 2 (Foundational)**: Depends on Phase 1 — blocks all User Stories.
- **Phase 3 (`US1` - P1 MVP)**: Depends on Phase 2 — delivers event creation with 8-char `event_code` and Cloudinary QR upload.
- **Phase 4 (`US2` - P1)**: Depends on Phase 3 — adds paginated listing, detail view, updates, and QR regeneration.
- **Phase 5 (`US3` - P2)**: Depends on Phase 3 — adds lifecycle status transitions and soft deletion.
- **Phase 6 (`US4` - P1)**: Depends on Phase 3 — adds public lookup by `event_code` and Guest session onboarding.
- **Phase 7 (Polish)**: Depends on completion of `US1`–`US4`.

---

## Parallel Execution Examples

### Within Phase 1 & 2 (Setup & Foundational):
```text
Task T001: Add qrcode[pil] in src/backend/requirements.txt
Task T002: Add FRONTEND_URL in src/backend/app/core/config.py and .env.example
Task T003: Register SQLite JSONB compiler in src/backend/app/models/base.py
Task T004: Verify Event & GuestSession models in src/backend/app/models/
```

### Within User Story 1 (`US1`):
```text
Task T007: Write contract tests in src/backend/tests/contract/test_event_contracts.py
Task T008: Write integration tests in src/backend/tests/integration/test_event_crud.py
```

### Across User Stories (After `US1` Event Creation):
```text
Developer A: Phase 4 (US2 Listing, Update & QR Regen in tests/integration/test_event_crud.py)
Developer B: Phase 5 (US3 Status Lifecycle & Soft Delete in tests/integration/test_event_lifecycle.py)
Developer C: Phase 6 (US4 Guest Lookup & Join in tests/integration/test_guest_join.py)
```

---

## Implementation Strategy

1. **MVP First (Phase 1 + Phase 2 + Phase 3 `US1`)**: Configure `qrcode[pil]`, SQLite `JSONB` test compatibility, `app/schemas/event.py`, and `POST /api/v1/events` so Hosts can create events with Cloudinary QR codes immediately.
2. **Incremental Delivery**:
   - Add `US2` (Listing, Detail, Update, QR Regeneration) for full Host dashboard CRUD.
   - Add `US3` (Lifecycle transitions `draft`/`active`/`locked`/`archived` and soft delete).
   - Add `US4` (Public lookup `GET /api/v1/events/code/{event_code}` and Guest onboarding `POST /api/v1/events/code/{event_code}/join`).
3. **Final Verification (Phase 7)**: Run `pytest -v` across the entire backend suite to confirm zero regressions.
