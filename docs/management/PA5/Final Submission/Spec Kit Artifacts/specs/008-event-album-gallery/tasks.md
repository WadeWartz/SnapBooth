# Tasks: Event Album & Gallery

**Input**: Design documents in `specs/008-event-album-gallery/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, and `quickstart.md`

**Organization**: Tasks are grouped by user story. Feature 007 remains the owner of the single photo-submission and persistence pipeline; Feature 008 tasks add its authorization/consistency requirements and own album access and real-time updates.

## Phase 1: Setup

**Purpose**: Add the planned backend real-time dependency without changing the frontend.

- [x] T001 Add `python-socketio[asyncio_client]>=5.11.0,<6.0` to `src/backend/requirements.txt`; the base package provides the async server and the client extra supports the opt-in Socket.IO performance harness. Install and import verification completed without frontend dependencies.

---

## Phase 2: Foundational

**Purpose**: Create the shared persistence and test prerequisites that block all user stories.

- [x] T002 [P] Re-ran configured Alembic `heads`/`history`; the chain still ends at 003. Created revision `004_event_album_gallery` with `down_revision = "003_create_photos_table"` in `src/backend/migrations/versions/004_event_album_gallery.py`. No revision collision or historical migration edit; the unconfigured legacy migration remains untouched. Implemented the Photo status/default/hidden-state check, nullable hash/restore fields and partial indexes; created submission-key and outbox tables with documented keys, foreign keys, checks, and indexes. Preserved historical Photo rows without hash backfill and did not alter `reports.status`. Offline `003:head` SQL generation passed; database upgrade/rollback execution is tracked in T004.
- [x] T003 [P] Updated `src/backend/app/models/photo.py`; added and exported `PhotoSubmissionKey` and `PhotoEventOutbox` in `src/backend/app/models/photo_submission_key.py`, `src/backend/app/models/photo_event_outbox.py`, and `src/backend/app/models/__init__.py`. Model metadata includes the documented checks, defaults, indexes, and FK targets; SQLite-backed tests create the full metadata successfully. `Report.status` is unchanged. PostgreSQL catalog parity remains subject to T004's disposable-database verification.
- [ ] T004 Added the isolated migration-chain/upgrade/downgrade test in `src/backend/tests/integration/test_photo_migration.py`; it rejects non-PostgreSQL URLs, requires `SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL`, and never falls back to `.env`/`DATABASE_URL`. BLOCKED: no disposable database URL is configured, so PostgreSQL upgrade, catalog assertions, rollback, and re-upgrade were not run.
- [x] T005 Added reusable persisted Guest, Host, Admin, and two-Event authorization fixtures in `src/backend/tests/conftest.py`; album, upload, and Socket.IO authorization tests exercised same-Event and cross-Event relationships.

**Checkpoint**: The configured migration and ORM metadata agree, migration rollback is covered, and tests can exercise Guest/Host/Admin and Event-isolation scenarios.

---

## Phase 3: User Story 1 - Submit a Completed Event Photo (Priority: P1)

**Goal**: Accept a validated Guest photo through either existing upload adapter using one shared Feature 007 persistence flow, with safe moderation receipts and retry/deduplication behavior.

**Independent Test**: With a persisted Guest session for an accepting Event and Cloudinary mocked, submit a supported photo through both routes; verify one Event/Guest-associated Photo, the correct initial status, no URLs for non-approved results, and stable retry/duplicate outcomes.

### Tests for User Story 1

- [x] T006 [P] [US1] Updated Feature 007 photo regression coverage in `src/backend/tests/test_layouts_photos.py`; the legacy JSON envelope is retained and tests require Guest auth and enforce the decoded 5 MiB limit.
- [x] T007 [US1] Added upload acceptance/failure tests in `src/backend/tests/integration/test_photo_upload.py`; both adapters, supported JPEG/PNG/WebP, MIME mismatch, empty/corrupt/oversized files, Guest/Event mismatch, Event lifecycle, moderation-safe receipts, provider failures, database failure, and cleanup failure are covered. Focused upload tests pass.
- [ ] T008 [US1] Added same-key retry/conflict, cross-key deduplication, and deleted-match tests in `src/backend/tests/integration/test_photo_upload.py`; added the PostgreSQL concurrency test in `src/backend/tests/integration/test_photo_concurrency.py` and historical-row hash assertion in `src/backend/tests/integration/test_photo_migration.py`. BLOCKED: PostgreSQL race/retained-object and migration checks are opt-in and skipped because no disposable database URL is configured.

### Implementation for User Story 1

- [x] T009 [US1] Implemented shared parsing and image validation in `src/backend/app/schemas/photo.py` and `src/backend/app/services/photo_service.py`; both formats use the same validated bytes, actual MIME/format agreement and size limits are enforced before Cloudinary.
- [x] T010 [US1] Implemented shared persistence in `src/backend/app/services/photo_service.py` with exact-byte SHA-256, Event-derived moderation state, optional idempotency binding, approved-photo outbox work, unique-race recovery, and compensation through `src/backend/app/services/cloudinary_service.py`. Functional and database-failure compensation tests pass; PostgreSQL race execution remains under T008.
- [x] T011 [US1] Updated `src/backend/app/api/v1/photos.py` so both upload adapters call the shared service, require a persisted scoped Guest session before provider I/O, ignore body identity as authority, and return sanitized URL-free non-approved receipts. Focused upload/regression tests pass.

**Checkpoint**: Feature 007's canonical JSON request and the multipart adapter share one authorized, validated, deduplicating persistence path.

---

## Phase 4: User Story 2 - View an Event's Album (Priority: P1)

**Goal**: Let the owning Host view every non-deleted moderation state and a same-Event Guest view approved photos only, with deterministic pagination and authorized deletion.

**Independent Test**: Seed two Hosts and Events with photos in each moderation state; verify owner/non-owner, same-Event/cross-Event Guest, Admin, locked/archived/out-of-schedule, draft, soft-deleted Event, pagination, and photo-deletion outcomes.

### Tests for User Story 2

- [x] T012 [US2] Added album authorization, visibility, and Event lifecycle tests in `src/backend/tests/integration/test_photo_album.py`; Guest/Host status filters, Event isolation, Guest schedule/lifecycle, and soft-delete behavior pass.
- [x] T013 [US2] Added pagination contract tests in `src/backend/tests/integration/test_photo_album.py`; bounds, paired arguments, deterministic order, empty pages, legacy response shape, and CORS headers pass.
- [x] T014 [US2] Added delete and cleanup tests in `src/backend/tests/integration/test_photo_album.py` and `src/backend/tests/integration/test_photo_outbox.py`; ownership, idempotency, immediate metadata removal, separate cleanup work, retry/lease recovery, and already-missing media behavior pass.

### Implementation for User Story 2

- [x] T015 [US2] Implemented Event-scoped album queries in `src/backend/app/services/photo_service.py` with Guest/Host status visibility, soft-delete rules, authorization-before-photo lookup, and deterministic pagination.
- [x] T016 [US2] Implemented the Event album GET route and CORS pagination headers in `src/backend/app/api/v1/photos.py` and `src/backend/app/main.py`; sanitized error/envelope and pagination tests pass.
- [x] T017 [US2] Implemented authorized Photo soft deletion in `src/backend/app/services/photo_service.py` and `src/backend/app/api/v1/photos.py`; visibility changes and cleanup/removal work are committed transactionally, with URL-free accepted responses.
- [x] T018 [US2] Implemented only `delete_cloudinary_media` in `src/backend/app/services/photo_outbox_service.py`; missing media is idempotent, retries are preserved, and cleanup emits no Socket.IO notification. Outbox tests pass.

**Checkpoint**: Album visibility and deletion are Event-scoped; remote cleanup is durable and retryable.

---

## Phase 5: User Story 3 - Receive Event-Scoped Gallery Updates (Priority: P2)

**Goal**: Deliver committed approved-photo, removal, and Event-unavailable notifications only to authenticated clients in the matching Event room, with retry and reconnect recovery.

**Independent Test**: After User Stories 1 and 2 provide committed outbox work, connect authorized clients for two Events; verify room isolation, commit-before-notify, retry after dispatcher failure, REST resynchronization, and Event invalidation.

### Tests for User Story 3

- [x] T019 [US3] Added Socket.IO authorization/lifecycle tests in `src/backend/tests/integration/test_photo_realtime.py`; same-Event Guest/Host, cross-Event and non-owner rejection, invalid/expired/Admin credentials, Event lifecycle, derived rooms, disconnect/rejoin, and room leave are covered.
- [x] T020 [US3] Added outbox delivery/recovery tests in `src/backend/tests/integration/test_photo_outbox.py` and rejoin-before-REST-resync tests in `src/backend/tests/integration/test_photo_realtime.py`; commit-before-notify, hidden-photo suppression, Event-scoped removal, retry/stable IDs, expired-lease recovery, worker lifespan, and deduplication identifiers pass. Live notification latency remains unmeasured under T025.

### Implementation for User Story 3

- [x] T021 [US3] Added authenticated Socket.IO handlers in `src/backend/app/realtime/photo_socket.py` and mounted the wrapped ASGI app in `src/backend/app/main.py`; credentials, DB-derived Event rooms, lifecycle rules, join/leave/disconnect, and legacy FastAPI HTTP export are covered by focused tests.
- [x] T022 [US3] Implemented the leased outbox worker in `src/backend/app/services/photo_outbox_service.py` and tied worker startup/shutdown to FastAPI lifespan in `src/backend/app/main.py`; bounded polling/backoff, expired-lease recovery, handler separation, sanitized retry state, and shutdown are tested. Initial deployment remains single-instance.
- [x] T023 [US3] Added only the `soft_delete_event()` outbox enqueue hook in `src/backend/app/services/event_service.py`; Event lifecycle tests verify same-transaction invalidation without changing route policy or retention.
- [ ] T024 [US3] Implemented and tested the Feature 008 transactional notification seam in `src/backend/app/services/photo_outbox_service.py` and `src/backend/tests/integration/test_photo_outbox.py`. BLOCKED end-to-end: Feature 010 moderation service/route and its same-transaction contract do not exist; no Admin API/RBAC or substitute service was added.

**Checkpoint**: Real-time updates are authenticated, Event-isolated, post-commit, recoverable, and coordinated with Event soft deletion and Admin moderation.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Validate compatibility, security, migration safety, and measurable performance across the completed stories.

- [ ] T025 Added the opt-in 10,000-photo/50-concurrent-Guest/real-Socket.IO-client benchmark harness in `src/backend/tests/performance/test_photo_album_performance.py`, with p95 and event-loop assertions and output reporting; focused regression tests passed. BLOCKED: the harness was skipped because `SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL` is unset, so performance thresholds have no measured result.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 adds the planned backend Socket.IO dependency.
- **Foundational (Phase 2)**: T002 and T003 can proceed in parallel; T004 requires the migration, and T005 supplies shared authorization fixtures. Complete the foundation before story implementation.
- **User Stories (Phases 3–5)**: US1 and US2 can start after the foundation. Their work touches shared `photos.py` and `photo_service.py`, so tasks modifying those files must be sequenced or integrated rather than edited concurrently. US3's full end-to-end delivery depends on the approved-submission and deletion outbox producers from US1 and US2. The Feature 010 status-transition integration in T024 remains blocked until that feature supplies its service path and same-transaction contract; no such implementation exists in the current repository.
- **Polish (Phase 6)**: T025 follows the stories and the Feature 004/010 coordination tasks.

### User Story Dependencies

- **US1 (P1)**: Depends on Setup and Foundational phases; no dependency on another user story.
- **US2 (P1)**: Depends on Setup and Foundational phases; album reads can be validated independently of US1. Delete cleanup uses the shared outbox model and cleanup worker from this phase.
- **US3 (P2)**: Depends on Setup and Foundational phases and integrates the outbox work created by US1/US2. Event soft-delete invalidation is limited to `src/backend/app/services/event_service.py::soft_delete_event()` plus regression coverage in `src/backend/tests/integration/test_event_lifecycle.py`. Admin moderation notifications use the Feature 008 Photo model/outbox helper and existing `src/backend/app/core/deps.py::require_admin`; the Feature 010-owned route/service path is absent, so its end-to-end status-transition integration is an unresolved external dependency.

### Parallel Opportunities

- T002 migration authoring and T003 ORM model authoring use separate files and can proceed in parallel.
- T004 migration validation and T005 authorization fixture work can proceed independently once their referenced schema/model prerequisites are available.
- Within US1, the initial Feature 007 regression tests and upload-contract tests can be prepared independently; tasks editing the shared upload test module should be integrated before implementation.
- US1 and US2 test design can proceed in parallel after the foundation, but implementation tasks touching the same routes/service files should be sequenced.
- US3 room-auth and outbox-delivery tests share `test_photo_realtime.py` and should be integrated sequentially before Socket.IO implementation.

### Independent Test Criteria

- **US1**: A valid Guest uploads through either adapter; Event/Guest association and status are correct; invalid or unauthorized requests do not call Cloudinary; retries and duplicates create no extra Photo/object; provider/database failure never returns success.
- **US2**: Guest and Host visibility differ as specified across two Events; lifecycle and pagination rules hold; only owning Host/Admin may delete; outbox retries remote cleanup without restoring visibility.
- **US3**: Authenticated Event rooms remain isolated; events emit after commit and only for eligible visibility transitions; reconnect/restart recovers through outbox and REST resynchronization; Event soft deletion clears connected clients.

## Parallel Example: Foundational Schema

```text
Task T002: Create the configured Alembic revision in src/backend/migrations/versions/004_event_album_gallery.py
Task T003: Add SQLAlchemy fields/models and exports in src/backend/app/models/
```

## Parallel Example: User Story 1

```text
Task T006: Update Feature 007 upload regression tests in src/backend/tests/test_layouts_photos.py
Task T007: Add upload validation and failure tests in src/backend/tests/integration/test_photo_upload.py
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational tasks, including migration rollback validation on a disposable PostgreSQL database.
2. Complete US1 and its Feature 007 regression tests.
3. Validate both upload adapters, authorization, deduplication, and failure compensation before proceeding.

### Incremental Delivery

1. Add US2 album authorization, pagination, deletion, and retryable cleanup; validate Guest, Host, Admin, and soft-deleted Event cases.
2. Add US3 Socket.IO delivery and reconnect recovery after US1/US2 outbox producers are ready.
3. Complete Feature 004 and Feature 010 coordination, then run the cross-cutting performance and regression checks.

### Scope Boundaries

- Tasks are limited to Feature 008 implementation and its explicitly identified Feature 004/010 integration points.
- Do not change the frontend, Feature 007 specification/plan/tasks, Features 001–006 artifacts, Feature 010 Admin endpoints/RBAC, or implement Feature 009 downloads/public sharing.
- Do not run migrations except against a disposable local PostgreSQL database for the explicit migration validation task; never run one against shared or production data.
- Do not implement AI Concept Advisor / UC09.
