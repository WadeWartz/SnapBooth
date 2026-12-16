---
description: "Implementation tasks for Feature 009 Sharing & Bulk ZIP Download"
---

# Tasks: Sharing & Bulk ZIP Download

**Input**: Design documents from `specs/009-sharing-bulk-download/`

**Prerequisites**: `spec.md`, `plan.md`, `research.md`, `data-model.md`,
`contracts/download-api.md`, and `quickstart.md`

**Tests**: Unit, contract, integration, and performance tests are required by
the feature request. Write each story's tests before its implementation.

**Organization**: Tasks are grouped by the three user stories in `spec.md`.
Feature 009 is Backend-only; it adds no frontend work, database migration,
persistent queue, persistent archive, or user-requested cancellation.

## Phase 1: Setup

**Purpose**: Prepare reusable, provider-independent media fixtures.

- [X] T001 [P] Add async HTTPX mock-transport and media-response fixtures to `src/backend/tests/conftest.py` for successful chunked JPEG/PNG/WebP responses, declared-length mismatch, timeout, unavailable source, corrupt/truncated bytes, and configurable response delay; tests must not use live Cloudinary credentials.

---

## Phase 2: Foundational

**Purpose**: Establish shared asynchronous media retrieval used by individual
and album downloads.

- [X] T002 [P] Add a lifespan-owned `httpx.AsyncClient` to `src/backend/app/main.py`, expose it through application state, and close it during shutdown; do not add dependencies or pass Cloudinary API credentials to CDN requests.
- [X] T003 Add an async original-media retrieval helper to `src/backend/app/services/cloudinary_service.py` using T002's client; retrieve only the stored `Photo.image_url`, validate HTTPS and the configured Cloudinary resource origin/path, reject unvalidated redirects, enforce response streaming/closure, and avoid returning provider URLs or `Photo.public_id` to callers. Canonical field definitions: `specs/009-sharing-bulk-download/data-model.md` — `Photo.image_url`, `Photo.thumbnail_url`, and `Photo.public_id`.

**Checkpoint**: Complete shared media infrastructure before implementing either
download flow.

---

## Phase 3: User Story 1 - Download an Individual Event Photo (Priority: P1)

**Goal**: A same-Event Guest or the owning Host can download one approved,
non-deleted original; unauthorized callers receive no media or source location.

**Independent Test**: Same-Event Guest and owning-Host requests return
byte-identical original images. Cross-Event Guests, non-owner Hosts,
Admin-only callers, unauthenticated callers, Guests viewing draft Events, and
requests for ineligible photos receive sanitized errors.

### Tests for User Story 1

- [X] T004 [P] [US1] Add contract tests for `GET /api/v1/photos/{photo_id}/download` in `src/backend/tests/contract/test_photo_download.py`; cover same-Event Guest and owning-Host success, Guest-readable `active`/`locked`/`archived` Event states, Guest denial for `draft` and soft-deleted Events, missing/deleted GuestSession, wrong-Event Guest, non-owner Host, Admin-only and unauthenticated denial, cross-Event Photo IDs, pending/rejected/hidden/deleted photos, and the standard sanitized error envelope.
- [X] T005 [P] [US1] Add Cloudinary URL/MIME/filename helper unit tests in `src/backend/tests/test_photo_download_helpers.py` and individual-download integration tests in `src/backend/tests/integration/test_photo_download.py`; verify unchanged original bytes, format and dimensions, binary attachment/media headers, private/no-store and nosniff headers, mock-transport failures, and absence of provider URLs in errors.

### Implementation for User Story 1

- [X] T006 [US1] Add the individual-download authorization helper in `src/backend/app/services/photo_service.py`; require an existing GuestSession whose Guest JWT subject/Event match the Photo's Event, or an active `host` account whose ID matches `Event.host_id`; deny Admin-only identities, cross-Event access, deleted Events, and non-approved/deleted Photos. For Guests, allow only Feature 008's `active`, `locked`, or `archived` Event states and deny `draft`; do not apply Guest upload schedule checks. Canonical field definitions: `specs/009-sharing-bulk-download/data-model.md` — `Event.id`, `Event.host_id`, `Event.status`, `Event.deleted_at`, `GuestSession.id`, `GuestSession.event_id`, `Photo.id`, `Photo.event_id`, `Photo.status`, and `Photo.deleted_at`.
- [X] T007 [US1] Add `GET /api/v1/photos/{photo_id}/download` to `src/backend/app/api/v1/photos.py`; use T003 and T006 to return the stored original as binary content with validated media type, generated safe attachment filename, private/no-store and nosniff headers, and standard sanitized errors before body delivery. Do not return Cloudinary locations, resize, or re-encode the image (FR-001–FR-004, FR-007, FR-013–FR-014).

**Checkpoint**: User Story 1 is independently testable; Guest personal export
under UC04 remains outside this route.

---

## Phase 4: User Story 2 - Download an Event Album (Priority: P1)

**Goal**: Only the owning Host can create an operation and retrieve an
in-memory ZIP containing the Event's approved, non-deleted originals.

**Independent Test**: The owning Host receives an integrity-valid ZIP with
eligible original bytes and safe names, while Guest, Admin-only, and non-owner
requests are denied. Empty albums, source failures, post-acceptance failures,
and stale eligibility have the specified outcomes.

### Tests for User Story 2

- [X] T008 [P] [US2] Add API contract tests for album create, status, and file routes in `src/backend/tests/contract/test_album_download.py`; cover Host ownership and role checks, Guest/Admin/non-owner denial, Event ID/code resolution, `202` acceptance, standard sanitized pre-acceptance errors, post-`202` status `200` with `failed` plus sanitized code/message, failed-file `409`, expired/unavailable-operation `404`, admission-exhausted `503`, binary headers, and Host-only status access.
- [X] T009 [P] [US2] Add ZIP-builder unit tests in `src/backend/tests/test_download_service.py` and endpoint integration tests in `src/backend/tests/integration/test_album_download.py`; verify ZIP integrity and exact original entry bytes, approved/non-deleted same-Event membership exactly once, safe Photo-ID filenames, private file headers, empty-album response, corrupt/truncated/unavailable source omission and counters, partial-ready versus all-source-failed outcomes, sanitized capacity failure, and no local disk writes. Include the case where a Photo is moderated/deleted or the Event is deleted/ownership changes after preparation but before file retrieval; assert the stale archive is invalidated, a sanitized failure is recorded, and no bytes are sent.

### Implementation for User Story 2

- [X] T010 [US2] Add an owning-Host album source selector in `src/backend/app/services/photo_service.py`; resolve only the active owning Host's non-deleted Event and snapshot only its approved, non-deleted Photo IDs before external media requests. Canonical field definitions: `specs/009-sharing-bulk-download/data-model.md` — `Event.id`, `Event.event_code`, `Event.host_id`, `Event.deleted_at`, `Photo.id`, `Photo.event_id`, `Photo.status`, `Photo.deleted_at`, and `Photo.image_url`.
- [X] T011 [US2] Implement the volatile operation coordinator and ZIP builder in `src/backend/app/services/download_service.py`; use `zipfile`/`BytesIO` with stored original bytes, stage and verify one complete source at a time, run Pillow verification and synchronous ZIP writes in a dedicated bounded standard-library `ThreadPoolExecutor` (never the FastAPI event loop or shared default executor), allow at most one outstanding write per preparation, and finalize the central directory before `ready`. Apply configured bounds to queued/preparing work, retained ready-archive and aggregate bytes, active archive transfers, and upstream media transfers; fail on a measured capacity breach rather than silently omit an otherwise eligible photo. Skip unavailable/corrupt/truncated sources only under the contract's partial rules; fail if no content can be included. Keep media/archive bytes off local disk and out of the database; create no persistent queue or SQLAlchemy model. Implement the canonical `DownloadOperation` fields in `specs/009-sharing-bulk-download/data-model.md`: `operation_id`, `event_id`, `owner_host_id`, `photo_ids`, `total_photos`, `processed_photos`, `skipped_photos`, `state`, `state_transitions`, `partial`, `failure_code`, `failure_message`, `archive_buffer`, `archive_size`, `etag`, `created_at`, `last_activity_at`, `expires_at`, `task_handle`, and `transfer_lock`.
- [X] T012 [P] [US2] Add Pydantic request/status response schemas in `src/backend/app/schemas/download.py` for the create, status, and file-operation contracts; represent transition history and sanitized failure fields from `specs/009-sharing-bulk-download/data-model.md` and `contracts/download-api.md`, and omit provider URLs, credentials, exception text, filesystem paths, and unnecessary internal identifiers.
- [X] T013 [US2] Add the album create, owner-authorized status, and binary file routes to `src/backend/app/api/v1/photos.py` at the paths in `specs/009-sharing-bulk-download/contracts/download-api.md`; automatically enqueue generation after valid `202` acceptance, then immediately before sending archive bytes revalidate `Event.deleted_at is None`, current active Host ownership (`Event.host_id` still matches), and every snapshotted Photo's `Photo.event_id`, `Photo.status == "approved"`, and `Photo.deleted_at is None`. On any mismatch, invalidate the whole stale archive, append sanitized `failed` state, and send no bytes. Return `409` for a failed operation's file route and non-disclosing `404` for expired/unavailable operations. Use T012 schemas, the standard response envelope for control/error responses, and direct `application/zip` attachments for file success. Do not add a DELETE/cancellation endpoint (FR-001–FR-009, FR-012, FR-014). Canonical field definitions: `specs/009-sharing-bulk-download/data-model.md` — `Event.deleted_at`, `Event.host_id`, `Photo.event_id`, `Photo.status`, `Photo.deleted_at`, `DownloadOperation.owner_host_id`, and `DownloadOperation.photo_ids`.

**Checkpoint**: User Story 2 is independently testable through its create/status/
file contract, archive tests, and stale-eligibility invalidation scenario.

---

## Phase 5: User Story 3 - Complete or Recover a Large Album Download (Priority: P2)

**Goal**: Hosts can observe the complete transient operation history and
progress, resume an interrupted archive while it exists, and receive bounded
resource behavior without disrupting normal Event service.

**Independent Test**: Exercise exactly 500 and 501 approved, non-deleted
photos, skipped and failed retrievals, observable transitions, single-range
resume, transient expiry/restart, cleanup, overlapping operations, and measured
resource impact. The 500-photo point is not a maximum supported album size.

### Tests for User Story 3

- [X] T014 [P] [US3] Add lifecycle integration tests in `src/backend/tests/integration/test_download_operations.py` for 500/501 photos; queued/preparing/ready/failed transition history observed through Host-authorized status reads; processed/skipped counts (transport retries do not inflate the per-photo count); partial-ready and all-source-failed behavior; pre-acceptance validation/admission errors and post-acceptance failure status `200`/file `409`; unknown/expired/restarted operation `404`; eligibility changes between preparation and file retrieval; single-range resume and If-Range behavior; idle expiry; completed/failed cleanup; archive-buffer release; admission exhaustion; and concurrent status/file requests. Verify Guest, Admin-only, and non-owner callers cannot inspect operation progress or retrieve its archive.
- [X] T015 [P] [US3] Add an opt-in performance harness in `src/backend/tests/performance/test_photo_download_performance.py` using synthetic media and T001's mock transport; measure 500- and 501-photo operations, larger aggregate source sizes, an unusually large source, overlapping preparations and transfers, peak memory, CPU, operation duration, event-loop lag, and normal Event API latency. Follow the disposable-database safeguards in `src/backend/tests/performance/test_photo_album_performance.py`; report observations without inventing production thresholds.

### Implementation for User Story 3

- [X] T016 [US3] Extend `src/backend/app/services/download_service.py` so every accepted album operation is queued and generation starts automatically; retain ordered `queued`, `preparing`, `ready`, and `failed` transitions for the operation's transient lifetime, expose counts for albums over 500 without an ETA, increment `processed_photos` once when each selected photo's retrieval process completes (including skipped sources; network retries do not add photo counts), increment `skipped_photos` for every omitted source, set partial archives to `ready` only when at least one entry was included, and fail when none were includable. Canonical fields: `specs/009-sharing-bulk-download/data-model.md` — `DownloadOperation.total_photos`, `DownloadOperation.processed_photos`, `DownloadOperation.skipped_photos`, `DownloadOperation.state`, `DownloadOperation.state_transitions`, and `DownloadOperation.partial`.
- [X] T017 [US3] Extend the owner-authorized status response in `src/backend/app/api/v1/photos.py` to return current state, the complete ordered transition history, progress counts, partial/skipped information, a file route only while ready, and sanitized `failure_code`/`failure_message` only while failed; return HTTP `200` for an available failed operation and never expose an ETA or allow Guest/Admin-only/non-owner access. Canonical fields: `specs/009-sharing-bulk-download/data-model.md` — `DownloadOperation.owner_host_id`, `DownloadOperation.state`, `DownloadOperation.state_transitions`, `DownloadOperation.processed_photos`, `DownloadOperation.total_photos`, `DownloadOperation.skipped_photos`, `DownloadOperation.failure_code`, and `DownloadOperation.failure_message`.
- [X] T018 [US3] Implement bounded chunk delivery and single-byte-range resume for the same immutable archive in `src/backend/app/services/download_service.py` and `src/backend/app/api/v1/photos.py`; follow `specs/009-sharing-bulk-download/contracts/download-api.md` for `200`/`206`, ETag, `If-Range`, `Content-Range`, `416`, disconnect handling, and release only after a complete transfer or another specified terminal condition. Keep range requests owner-authorized and available only while the transient operation exists.
- [X] T019 [US3] Implement idempotent cleanup for completed, failed, abandoned/expired operations and application shutdown in `src/backend/app/services/download_service.py` and `src/backend/app/main.py`; close upstream streams, await in-flight bounded ZIP writes, release staged image/archive buffers and task/transfer state, and make restart lose transient operations without restoring them from persistent storage. Do not add user-requested cancellation. Canonical field definitions: `specs/009-sharing-bulk-download/data-model.md` — `DownloadOperation.archive_buffer`, `DownloadOperation.task_handle`, `DownloadOperation.transfer_lock`, `DownloadOperation.expires_at`, and `DownloadOperation.state`.
- [ ] T020 [US3] Before treating the process-local design as deployable, confirm with the service owner the actual Render tier, CPU/RAM, Uvicorn worker count, instance topology, routing behavior, disk policy, and relevant Cloudinary limits without requesting or recording secrets; verify one application instance/one worker/no cross-process routing, then run `src/backend/tests/performance/test_photo_download_performance.py` on the confirmed deployment-like tier and record observed memory, CPU, duration, concurrency, restart behavior, and normal Event-service impact for 500/501 and larger-source cases. If the required topology or safe capacity cannot be confirmed, keep production enablement blocked; do not treat benchmark scenarios as approved limits.
- [ ] T021 [US3] After T020 produces deployment evidence and the service owner approves measured boundaries, configure source/archive/aggregate-memory limits, preparation/ready/transfer admission, upstream timeouts/retries, and transient expiry in `src/backend/app/core/config.py` and `src/backend/app/services/download_service.py`; reject pre-acceptance overload with the sanitized retryable response, fail accepted operations safely on post-acceptance capacity breach, and keep production enablement blocked until all required values and process-local compatibility are confirmed.

**Release gate**: T020 and T021 are deployment validation and configuration work,
not evidence that capacity is currently verified. Do not claim production
readiness until the intended topology and measured, approved limits are recorded.

---

## Phase 6: Polish & Cross-Cutting Validation

**Purpose**: Run Feature 009 validation and existing photo regressions without
changing adjacent feature behavior.

- [X] T022 Run the Feature 009 contract, unit, and integration suites from `src/backend/`: `pytest -v tests/contract/test_photo_download.py tests/contract/test_album_download.py`; `pytest -v tests/test_photo_download_helpers.py tests/test_download_service.py`; and `pytest -v tests/integration/test_photo_download.py tests/integration/test_album_download.py tests/integration/test_download_operations.py`. Also run existing `tests/integration/test_photo_album.py`, `tests/integration/test_photo_upload.py`, `tests/integration/test_photo_realtime.py`, `tests/integration/test_photo_concurrency.py`, and `tests/test_layouts_photos.py`; confirm Feature 008 behavior remains unchanged.
- [ ] T023 Execute all applicable scenarios in `specs/009-sharing-bulk-download/quickstart.md` from `src/backend/`, including binary/error behavior, Guest Event-state access, 500/501 and larger-source capacity measurements, state/failure history, eligibility revalidation, Range resume, expiry/restart, resource cleanup, and normal Event-service responsiveness; use only disposable test resources and confirmed non-production deployment settings.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 prepares mocked media fixtures.
- **Foundational (Phase 2)**: T002 can run alongside T001; T003 depends on T002.
  Complete shared media retrieval before download implementations.
- **User Story 1 (Phase 3)**: T004/T005 can be authored in parallel after T001.
  T006 implements authorization after the tests are defined; T007 depends on
  T003 and T006.
- **User Story 2 (Phase 4)**: T008/T009 can be authored in parallel after T001.
  T010 follows T006's Event/photo authorization conventions; T011 depends on
  T003/T010; T012 can be developed in parallel with T011; T013 depends on
  T010/T011/T012.
- **User Story 3 (Phase 5)**: T014/T015 can be prepared in parallel after the
  US2 contracts and test fixtures are defined. T016 depends on T011/T014;
  T017 depends on T013/T016; T018 depends on T011/T013; T019 depends on
  T016/T018; T020 depends on T014/T015/T019; T021 depends on T020 and service
  owner approval.
- **Polish (Phase 6)**: T022/T023 follow the required story work; T023 also
  requires the deployment-capacity release gate to have been evaluated.

### User Story Dependencies

- **US1 (P1)**: Depends on shared media retrieval; no dependency on ZIP
  operations.
- **US2 (P1)**: Depends on shared media retrieval and the established
  Event/photo authorization conventions. It has its own Host-only create/status/
  file contract and independent archive tests.
- **US3 (P2)**: Extends US2's operation lifecycle and archive delivery. It does
  not implement the Host client's automatic browser request; that handoff is a
  documented compatibility boundary outside Feature 009's Backend scope.

### Parallel Opportunities

- T001 and T002 are independent (`tests/conftest.py` versus `app/main.py`).
- T004 and T005 are independent contract versus helper/integration test work.
- T008 and T009 are independent album contract versus ZIP/integration test work.
- T011 and T012 can proceed in parallel after T010 because they target the
  service and schema files respectively.
- T014 and T015 target independent integration and performance test files.
- Do not parallelize tasks that edit the same service/router files or depend on
  unfinished operation fields/routes.

## Implementation Strategy

### MVP First

1. Complete T001-T003 shared test/media infrastructure.
2. Complete US1 (T004-T007) as the smallest independently testable delivery.
3. Validate individual Guest/Host authorization, Feature 008 Guest Event states,
   original-byte fidelity, and sanitized binary/error behavior.

### Incremental Delivery

1. Deliver and validate US1 individual downloads.
2. Add US2 Host-only operation creation, ZIP generation, and file delivery.
3. Add US3 observable progress/failures, range resume, cleanup, and measured
   deployment-capacity controls.
4. Run final regressions and quickstart validation only after release gates have
   been evaluated.

## Scope and Release Notes

- All source/test paths in this task list are under `src/backend/`; no frontend
  implementation, Feature 008/010 work, schema migration, dependency change,
  persistent queue, local media/archive file, or cancellation behavior is
  included.
- Feature 008's actual Guest album rule allows `active`, `locked`, and
  `archived` Events and denies `draft`; Feature 009 must test and preserve that
  rule without modifying Feature 008.
- The Host client must automatically request the file route after `ready`, but
  this is not a Frontend task in the Backend-only feature.
- Hosting topology and numeric resource bounds remain unverified until T020 and
  T021 are completed with deployment evidence. The 500/501 cases are benchmark
  points, not production limits.
