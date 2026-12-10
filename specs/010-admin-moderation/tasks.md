---
description: "Implementation tasks for Feature 010 Admin & Moderation"
---

# Tasks: Feature 010 - Admin & Moderation

**Input**: Design documents in `specs/010-admin-moderation/`

**Prerequisites**: `spec.md`, `plan.md`; also use `research.md`, `data-model.md`, `contracts/admin-api.md`, and `quickstart.md`.

**Tests**: Tests are included because the approved Feature 010 plan and task request require unit, contract, integration, transaction, security, and regression coverage. Add tests before implementation and verify the relevant tests fail for the missing behavior.

**Scope**: Backend Feature 010 only. Do not edit Feature 008 or Feature 009 implementations/specifications, Frontend, or other protected work. Reuse existing `require_admin`, models, Feature 008 outbox producers, and `photo_service.delete_photo()`. Do not add account deletion, report intake, a new Report status, audit-history immutability, or an audit-history endpoint.

## Format

Every task uses `- [ ] Tnnn [P?] [USn] description with exact file path(s)`. `[P]` is used only for tasks that can proceed independently without editing the same files or depending on incomplete work. Story labels appear only in user-story phases.

## Phase 1: Setup

**Purpose**: Establish a regression baseline before Feature 010 implementation.

- [X] T001 Run the existing authentication, album-visibility, and download regression baseline from `src/backend/` using `tests/integration/test_host_auth.py`, `tests/integration/test_rbac_and_profile.py`, `tests/integration/test_photo_album.py`, and `tests/integration/test_album_download.py`; record failures as pre-existing rather than changing those tests

## Phase 2: Foundational

**Purpose**: Provide shared typed API and test support required by every Admin story.

- [X] T002 [P] After T001, extend `src/backend/tests/conftest.py` only as needed with reusable active/inactive/soft-deleted Admin principals and current-role token helpers; retain the existing `async_client`, `db_session`, and `authorization_principals` fixtures
- [X] T003 [P] After T001, define shared validated Admin pagination/request-response primitives in `src/backend/app/schemas/admin.py`, following the existing Event paging convention and the field bounds in `specs/010-admin-moderation/contracts/admin-api.md`

**Checkpoint**: Shared fixtures and typed API primitives are ready; all new Admin routes must use the single persisted-role authorization boundary established in US1.

## Phase 3: User Story 1 - Access Protected Admin Capabilities (Priority: P1)

**Goal**: Ensure only an authenticated, active, non-deleted account whose current persisted role is `admin` can enter the Admin API.

**Independent Test**: Exercise the existing current-user and `require_admin` dependencies with an active Admin, Host, Guest, missing/malformed/expired credentials, inactive and soft-deleted Admins, and a token role claim that differs from the persisted role. Verify that only the current persisted Admin role authorizes access and denials use existing sanitized authentication behavior.

### Tests for User Story 1

- [X] T004 [P] [US1] After T002, add dependency-level authorization tests for missing, invalid, malformed, and expired tokens; Guest and Host denial; inactive and soft-deleted accounts; persisted-role authority; and untrusted role claims in `src/backend/tests/test_admin_authorization.py`

### Implementation for User Story 1

- [X] T005 [US1] After T003-T004, create the `/api/v1/admin` router protected centrally by the existing `require_admin` dependency in `src/backend/app/api/v1/admin.py` and register it in `src/backend/app/api/v1/router.py`; do not add a second RBAC mechanism or an undocumented endpoint

**Checkpoint**: The shared Admin router enforces current persisted Admin authorization; each later story must add authorization contract tests for every route it introduces.

## Phase 4: User Story 2 - Govern Host Account Access (Priority: P1)

**Goal**: Let Admins find Hosts, suspend them, permanently invalidate pre-suspension credentials, and reactivate accounts without changing Events or Photos.

**Independent Test**: As an active Admin, list/search/filter Hosts and verify paging and safe fields; suspend a Host and verify login, refresh, and protected access are denied; reactivate the Host and verify old credentials remain invalid while newly issued credentials work. Verify owned Events, Photos, and Guest access are unchanged.

### Tests for User Story 2

- [X] T006 [P] [US2] After T002-T005, add account-service unit tests for Host-only listing, search/filter/pagination, Event counts, eligible target checks, self-suspension denial, suspension/reactivation transitions, repeat-action behavior, and AuditLog actor/action/target/reason/IP fields in the same transaction in `src/backend/tests/test_admin_account_service.py`
- [X] T007 [P] [US2] After T002-T005, add API integration tests for listing and account lifecycle behavior, including access/refresh-token invalidation that persists after reactivation, unavailable/non-Host targets, repeated actions, and unchanged Event/Photo/Guest access in `src/backend/tests/integration/test_admin_accounts.py`
- [X] T008 [P] [US2] After T002-T005, add migration tests in `src/backend/tests/integration/test_admin_migrations.py` proving existing User rows receive the compatible initial revision, new rows receive the default, and upgrade/downgrade preserve existing account data; use an explicitly disposable database where required
- [X] T009 [P] [US2] After T002-T005, add contract tests for every Host list/suspend/reactivate route, including missing/invalid/malformed/expired credentials, Guest/Host/inactive/soft-deleted Admin denial, request validation, filters, pagination, secret-field exclusion, and sanitized failures in `src/backend/tests/contract/test_admin_api.py`

### Implementation for User Story 2

- [X] T010 [US2] After T006-T009, add the non-null, default-zero `session_revision` field to `User` in `src/backend/app/models/user.py` as defined by `specs/010-admin-moderation/data-model.md: User.session_revision`
- [X] T011 [US2] After T010, add revision `005_admin_session_revision` after `004_event_album_gallery` in `src/backend/migrations/versions/005_admin_session_revision.py`; provide upgrade and downgrade operations and initialize existing rows to zero per `specs/010-admin-moderation/data-model.md: User.session_revision`
- [X] T012 [US2] After T010-T011, include the persistent revision in access/refresh token issuance and refresh validation in `src/backend/app/services/auth_service.py`, and validate it against the current User on protected requests in `src/backend/app/core/deps.py`; treat a missing claim as zero for pre-feature tokens, retain the password-derived `rev` check, and reject old tokens after suspension even following reactivation per `specs/010-admin-moderation/data-model.md: User.session_revision`
- [X] T013 [US2] After T009 and T003, add typed Host list, suspension/reactivation request, and response schemas in `src/backend/app/schemas/admin.py`, matching `contracts/admin-api.md` and the supported User fields in `specs/010-admin-moderation/data-model.md: User.email`, `User.full_name`, `User.created_at`, `User.role`, `User.is_active`, and `User.deleted_at`
- [X] T014 [US2] After T010-T013, implement Host listing and lifecycle operations in `src/backend/app/services/admin_account_service.py`; filter only non-deleted Hosts, use deterministic pagination/search, lock and revalidate targets, increment `User.session_revision` only for an active Host suspension, preserve it on reactivation, leave Event/Photo rows unchanged, and stage/assert actor, action, target, reason, and available IP using `specs/010-admin-moderation/data-model.md: User.role`, `User.is_active`, `User.deleted_at`, `User.session_revision`, and `AuditLog.user_id`, `AuditLog.action`, `AuditLog.target_type`, `AuditLog.target_id`, `AuditLog.details`, `AuditLog.ip_address`, `AuditLog.created_at`
- [X] T015 [US2] After T014, implement the Host list, suspend, and reactivate endpoints in `src/backend/app/api/v1/admin.py`; use the shared `require_admin` principal, request-scoped session, standard response envelope, and sanitized contract errors

**Checkpoint**: Host governance works independently through the Backend API and preserves existing account relationships and password-change token revocation.

## Phase 5: User Story 3 - Review and Moderate Event Photos (Priority: P1)

**Goal**: Let Admins review and moderate Photos and resolve existing Reports while preserving Feature 008 visibility/outbox behavior and Feature 009 download eligibility.

**Independent Test**: Exercise all approved Photo status/action pairs and rejected transitions; verify Guest/Live Wall, owning-Host, and Feature 009 individual/ZIP eligibility after committed changes. Accept and dismiss Reports, including already-deleted Photos, and verify atomic Report/Photo/AuditLog/outbox outcomes.

### Tests for User Story 3

- [X] T016 [P] [US3] After T002-T005, add moderation-service unit tests for every permitted and rejected `Photo.status` transition, hidden-state save/restore/explicit approval, repeated and deleted-photo handling, AuditLog actor/action/target attribution, and outbox effects in `src/backend/tests/test_admin_moderation_service.py`
- [X] T017 [P] [US3] After T002-T005, add Feature 008 visibility/outbox regression tests in `src/backend/tests/integration/test_admin_moderation.py` and Feature 009 individual-download and ZIP-eligibility regression tests in `src/backend/tests/integration/test_admin_download_eligibility.py`; call existing APIs and do not edit Feature 008/009 implementation or tests
- [X] T018 [P] [US3] After T002-T005, add Admin photo-list/detail/moderation contract tests for every route, including missing/invalid/malformed/expired credentials, Host/Guest/inactive/soft-deleted Admin denial, authorized Admin review across Events, input validation, status conflicts, deleted Photos, safe fields, and sanitized errors in `src/backend/tests/contract/test_admin_api.py`

### Photo moderation implementation

- [X] T019 [US3] After T016-T018, add typed Admin Photo list/detail/action/response schemas in `src/backend/app/schemas/admin.py`, reusing the existing status values and documenting constraints by `specs/010-admin-moderation/data-model.md: Photo.status`, `Photo.status_before_hidden`, `Photo.deleted_at`, and `Photo.event_id`
- [X] T020 [US3] After T019, implement locked Photo review and moderation transitions in `src/backend/app/services/admin_moderation_service.py`; re-check current state under lock, reject unsupported/rejected-photo reconsideration, preserve deleted-photo handling, stage confirmed AuditLog actor/action/target/time fields per `specs/010-admin-moderation/data-model.md: AuditLog.user_id`, `AuditLog.action`, `AuditLog.target_type`, `AuditLog.target_id`, `AuditLog.details`, `AuditLog.ip_address`, `AuditLog.created_at`, and reuse the unchanged `enqueue_photo_status_notification` producer in `src/backend/app/services/photo_outbox_service.py`
- [X] T021 [US3] After T020, implement Admin Photo list/detail/moderation routes in `src/backend/app/api/v1/admin.py`; keep all routes behind `require_admin` and commit status, audit, and approved/removal outbox changes in the request transaction

### Report management implementation

- [X] T022 [P] [US3] After T021, add Report unit tests for pending-to-reviewed and pending-to-dismissed outcomes, `resolved_at`, terminal/repeated resolution, multiple Reports per Photo, AuditLog actor/action/target attribution, audit failure rollback, and the same-session call-order contract in `src/backend/tests/test_admin_report_service.py`
- [X] T023 [P] [US3] After T021, add Report integration tests in `src/backend/tests/integration/test_admin_reports.py` for successful accepted/dismissed decisions, already-deleted Photos without repeated takedown, Report/Photo/AuditLog/outbox atomic success, failures before the deletion call and during its internal commit, rollback, duplicate processing, no database writes after the commit boundary, and dispatcher visibility only after commit
- [X] T024 [P] [US3] After T021, add Report resolution contract tests for missing/invalid/malformed/expired credentials, Guest/Host/inactive/soft-deleted Admin denial, authorized Admin access to Reports across Events, accept/dismiss decisions, terminal/invalid states, sanitized errors, and absence of deleted-Photo metadata in `src/backend/tests/contract/test_admin_api.py`
- [X] T025 [US3] After T022-T024, implement Report resolution in `src/backend/app/services/admin_moderation_service.py` using `specs/010-admin-moderation/data-model.md: Report.status`, `Report.resolved_at`, `Report.photo_id`, and existing AuditLog actor/action/target/time fields; for accepted Reports pass the exact request `AsyncSession` and Admin to the unchanged `photo_service.delete_photo()` as the final database-mutating operation, do not pre-commit or load a stale Photo, do not duplicate deletion/cleanup logic, and let request rollback handle pre-commit errors
- [X] T026 [US3] After T025, implement the Admin Report resolution endpoint in `src/backend/app/api/v1/admin.py`; use only the existing `pending`, `reviewed`, and `dismissed` states and the planned same-session transaction boundary

**Checkpoint**: Photo moderation and Report resolution preserve Feature 008 behavior and Feature 009 eligibility; the accepted-Report atomicity tests must pass before this story is considered complete.

## Phase 6: User Story 4 - Retrieve Admin Dashboard Information (Priority: P2)

**Goal**: Provide protected, current overview counts, a paginated Live Events monitor, and paginated Report queue data for the future Admin dashboard.

**Independent Test**: Seed active, suspended, deleted, empty, and mixed-status records; verify exact counts, Event/Report pages, deleted-Photo data withholding, and denial for Guest, Host, inactive Admin, and unauthenticated callers.

### Tests for User Story 4

- [X] T027 [P] [US4] After T002-T005, add dashboard-service unit tests for total non-deleted Hosts, active non-deleted Events, non-deleted Photos across statuses, pending Reports, pagination, deterministic ordering, empty results, and surfaced database errors in `src/backend/tests/test_admin_dashboard_service.py`
- [X] T028 [P] [US4] After T002-T005, add API integration tests for overview counts, Live Events pages, Report queue context, deleted-Photo data withholding, empty datasets, and sanitized service failures in `src/backend/tests/integration/test_admin_dashboard.py`
- [X] T029 [P] [US4] After T002-T005, add contract tests for overview, Live Events, and Report queue routes, including missing/invalid/malformed/expired credentials, Guest/Host/inactive/soft-deleted Admin denial on every endpoint, pagination/filter bounds, response schemas, and sanitized failures in `src/backend/tests/contract/test_admin_api.py`

### Implementation for User Story 4

- [X] T030 [US4] After T027-T029, add typed overview, Live Event, and Report queue schemas in `src/backend/app/schemas/admin.py`, using the projections and field exclusions in `specs/010-admin-moderation/data-model.md: User.deleted_at`, `Event.status`, `Event.deleted_at`, `Photo.deleted_at`, and `Report.status`
- [X] T031 [US4] After T030, implement set-based overview aggregates and paginated Live Event/Report queries in `src/backend/app/services/admin_dashboard_service.py`; use `specs/010-admin-moderation/data-model.md: User.role`, `User.deleted_at`, `Event.host_id`, `Event.status`, `Event.deleted_at`, `Photo.deleted_at`, `Report.status`, and `Report.photo_id`; do not materialize full tables or return fabricated success data on database errors
- [X] T032 [US4] After T031, implement Admin overview, Live Events monitor, and Report queue routes in `src/backend/app/api/v1/admin.py`, preserving central `require_admin`, contract paging, and safe Photo/Event projections

**Checkpoint**: All dashboard queries are Admin-only, match current eligible records, and return clear empty results or sanitized errors.

## Phase 7: Polish and Cross-Cutting Validation

**Purpose**: Validate database locking and the full Feature 010 contract without changing protected features.

- [ ] T033 After T015, T021, T026, and T032, add PostgreSQL-only concurrency tests in `src/backend/tests/integration/test_admin_concurrency.py` for repeated/concurrent Host actions, competing Photo moderation, and concurrent Reports targeting one Photo; follow the existing `SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL` safety guard and do not treat a skipped test as passing
- [ ] T034 After T001-T033, run the focused Feature 010 suite and the `quickstart.md` scenarios from `src/backend/`, including `tests/test_admin_authorization.py`, `tests/test_admin_account_service.py`, `tests/test_admin_moderation_service.py`, `tests/test_admin_report_service.py`, `tests/test_admin_dashboard_service.py`, `tests/contract/test_admin_api.py`, and `tests/integration/test_admin_*.py`; run PostgreSQL-only tests only with a confirmed disposable database and leave Feature 008/009 source and existing tests unchanged

## Dependencies and Execution Order

### Phase dependencies

- **Setup (Phase 1)**: T001 establishes the baseline; no implementation prerequisites.
- **Foundational (Phase 2)**: T002 and T003 depend on T001 and can run in parallel.
- **US1 (Phase 3)**: T004 depends on T002; T005 depends on T003-T004 and establishes the shared Admin router.
- **US2 (Phase 4)**: T006-T009 are independent test tasks after T002-T005. T010-T015 implement the model, migration, token revision, schemas, service, and routes in dependency order.
- **US3 (Phase 5)**: T016-T018 are independent Photo test tasks after T002-T005. T019-T021 implement Photo schemas/service/routes. T022-T024 then add independent Report tests; T025-T026 implement Report resolution. T025 must preserve the exact D5 same-session sequence in `plan.md`.
- **US4 (Phase 6)**: T027-T029 are independent dashboard test tasks after T002-T005. T030-T032 implement schemas, queries, and routes in order.
- **Polish (Phase 7)**: T033 requires all mutation routes; T034 requires all prior work and test tasks.

### User-story dependencies

- **US1 (P1)**: No business-story dependency; it establishes the shared authorization boundary.
- **US2 (P1)**: Depends on US1 and adds Host lifecycle/session revision.
- **US3 (P1)**: Depends on US1. Its Report resolution also depends on the Photo moderation service task T020; the Report flow may not alter Feature 008 deletion behavior.
- **US4 (P2)**: Depends on US1. It reads existing domain state and the completed Report projection; it does not depend on account lifecycle or moderation implementation beyond the shared router/schema integration.

### Parallel opportunities

- T002 and T003 can run in parallel after T001 because they edit different files.
- The test tasks T006-T009, T016-T018, T022-T024, and T027-T029 can be prepared in parallel within their respective story checkpoints because each targets distinct test files.
- The separate account, moderation, and dashboard service files can be developed independently after shared contracts are stable. Route and schema tasks touch shared files (`app/api/v1/admin.py` and `app/schemas/admin.py`) and must be coordinated rather than marked `[P]`.
- PostgreSQL concurrency validation is gated on all stories and a disposable database; it cannot be claimed as passing when skipped.

## Parallel Examples

### User Story 1

US1 is intentionally small: first establish the shared authorization tests, then implement the single protected router. There is no independent implementation task to parallelize without risking an inconsistent authorization boundary.

### User Story 2

```text
After T002-T005, prepare these separate test files in parallel:
T006 tests/test_admin_account_service.py
T007 tests/integration/test_admin_accounts.py
T008 tests/integration/test_admin_migrations.py
T009 tests/contract/test_admin_api.py
```

### User Story 3

```text
After T002-T005, prepare the Photo test files in parallel:
T016 tests/test_admin_moderation_service.py
T017 tests/integration/test_admin_moderation.py and tests/integration/test_admin_download_eligibility.py
T018 tests/contract/test_admin_api.py

After T021, prepare the separate Report unit, integration, and contract test files:
T022 tests/test_admin_report_service.py
T023 tests/integration/test_admin_reports.py
T024 tests/contract/test_admin_api.py
```

### User Story 4

```text
After T002-T005, prepare these separate dashboard test files in parallel:
T027 tests/test_admin_dashboard_service.py
T028 tests/integration/test_admin_dashboard.py
T029 tests/contract/test_admin_api.py
```

## Implementation Strategy

### Incremental delivery

1. Establish the baseline and complete shared authorization/test/schema foundations.
2. Complete US1 and US2; validate persisted Admin authorization and Host suspension/reactivation with permanent token invalidation.
3. Complete US3; validate moderation visibility/download regressions and accepted-Report transaction atomicity before release.
4. Complete US4, then run all focused and disposable-PostgreSQL validation.

US1 alone is authorization infrastructure, not a useful Admin capability. The smallest meaningful MVP is **US1 + US2**: protected Admin access plus Host account governance. US3 remains a P1 release requirement for moderation and Report handling; do not treat the MVP as completion of Feature 010.

## Validation and Scope Notes

- All new Admin endpoints require contract tests covering active Admin, Host, Guest, unauthenticated, inactive Admin, invalid credentials, and endpoint-specific invalid input/state.
- Accepted Report processing must stage Report and AuditLog in the request session and call the existing Feature 008 `delete_photo()` with that same session as the final database-mutating operation. No pre-commit, duplicate deletion implementation, compensation workflow, or post-commit write is allowed. Test both rollback-before-call and failure-during-internal-commit.
- Feature 008 visibility/outbox and Feature 009 individual/ZIP eligibility are regression-test targets only. Their specifications, source, and existing tests are protected and must not be modified.
- Reuse existing `Report.status` values `pending`, `reviewed`, and `dismissed`. Report intake remains outside this feature.
- Record only confirmed AuditLog behavior. Audit-history immutability and an Admin-facing audit-history endpoint remain unresolved and MUST NOT become implementation tasks.
- The reviewer-owned `checklists/quality.md` still contains an older CHK033 blocker statement. The approved current transaction design is in `plan.md` D5, `research.md` D5, and `data-model.md`; do not modify the reviewer checklist as part of implementation.
- No migration or test database is run during this task-generation phase.
