# Implementation Plan: Event Album & Gallery

**Branch**: `main` | **Feature**: `008-event-album-gallery` | **Date**: 2026-12-04  
**Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/008-event-album-gallery/spec.md`

> The current Git branch is `main`. The feature specification names
> `008-event-album-gallery`; no branch switch was performed.

## Summary

Implement Event-scoped photo uploads, album reads, and approved-photo updates by
extending Feature 007's existing single photo-persistence flow. Keep
`POST /api/v1/photos` as the canonical request path and retain
`POST /api/v1/photos/upload` as a transport adapter over the same service. Require
Guest authorization on both, validate image bytes, enforce 5 MiB, deduplicate
content per Guest/Event, persist metadata in PostgreSQL, and store image files only
in Cloudinary.

Protect album reads with Guest Event scope or Host ownership, filter Guests to
approved photos, and preserve the Host's view of all non-deleted statuses. Add a
PostgreSQL outbox for committed visibility changes, Socket.IO notifications, Event
soft-delete invalidation, and retryable Cloudinary deletion. Feature 010 remains the
sole owner of moderation decisions.

## Technical Context

**Language/Version**: Python 3.10+; TypeScript/React frontend is an existing
consumer but is not changed by this plan  
**Primary Dependencies**: FastAPI, SQLAlchemy 2.0 async, Alembic, PostgreSQL,
Cloudinary SDK, Pillow, `python-jose`; add `python-socketio[asyncio]` during
implementation because it is required by the constitution but absent today  
**Storage**: PostgreSQL for metadata/state/outbox; Cloudinary for image bytes and
secure media URLs; no local image files or database blobs  
**Testing**: `pytest`, `pytest-asyncio`, `httpx`, async SQLAlchemy fixtures; use a
disposable PostgreSQL database for migration and concurrency checks  
**Target Platform**: ASGI backend running under Uvicorn; initial Socket.IO baseline
is one application instance  
**Project Type**: Backend API service with Socket.IO integration; existing frontend
consumer is outside this planning scope  
**Performance Goals**: First paginated album page for a 10,000-photo Event: p95
under 1 second; approved-photo event delivery: p95 under 2 seconds after commit;
support at least 50 concurrent distinct Guest submissions  
**Constraints**: 5 MiB decoded upload limit; validate actual format and declared
MIME; Event isolation on every API/room path; async I/O; no local image storage;
only successful DB+Cloudinary persistence may return upload success  
**Scale/Scope**: Event-scoped albums with at least 10,000 photos per Event; 50
concurrent uploaders across Events; new Socket.IO service and outbox integration

## Constitution Check

### Pre-design gate

| Principle | Result | Plan alignment |
|---|---|---|
| Secrets governance | PASS | Credentials remain in environment settings; no secrets are introduced |
| Cloudinary-only media | PASS | Image bytes are uploaded to Cloudinary; PostgreSQL holds URLs/metadata only |
| Guest experience | PASS | Existing Guest JWT session is reused; no registered Guest account is added |
| Client-side capture/editing | PASS | Camera composition remains in Feature 007; no frontend change is planned |
| Real-time interaction | PASS WITH DEPENDENCY | Socket.IO is required by the constitution but not installed in the current runtime; the plan adds it during implementation |
| AI scope | PASS | No AI Concept Advisor or Groq work is included |
| Spec Kit workflow | PASS | Research, data model, contracts, quickstart, and plan are produced; no tasks file is created |
| Async and transactions | PASS | Cloudinary and DB work use async-compatible services; outbox/state changes commit transactionally |
| API/security standards | PASS | Pydantic validation, standard response envelope, sanitized errors, Guest scope, and Host ownership are retained |

### Post-design gate

All principles remain satisfied. The outbox and one narrow Event soft-delete
integration are necessary to meet the confirmed reliability/visibility rules; no
new broker or local media store is introduced. The initial single-instance
Socket.IO deployment limitation is recorded rather than hidden.

## Project Structure

### Documentation (this feature)

```text
specs/008-event-album-gallery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── photo-api.md
│   └── realtime-events.md
├── checklists/
│   └── requirements.md
└── tasks.md                 # Not created by /speckit-plan
```

### Source code integration points (future implementation only)

```text
src/backend/
├── app/
│   ├── api/v1/photos.py                 # Authenticated transport adapters and album/delete routes
│   ├── core/deps.py                     # Reuse existing Guest/Host/Admin dependencies
│   ├── main.py                          # Mount Socket.IO and expose pagination headers via CORS
│   ├── models/photo.py                  # Hidden state and content digest fields
│   ├── schemas/photo.py                 # Validated request/response updates
│   ├── services/photo_service.py        # Single shared upload/album/deletion logic
│   ├── services/cloudinary_service.py   # Reuse async upload/destroy helpers
│   ├── services/photo_outbox_service.py # Durable dispatch and cleanup retries
│   └── services/event_service.py        # Narrow Event soft-delete invalidation hook
├── migrations/versions/
│   └── 004_event_album_gallery.py       # New revision after configured 003 chain
└── tests/
    ├── test_layouts_photos.py
    └── integration/
        ├── test_photo_upload.py
        ├── test_photo_album.py
        └── test_photo_realtime.py
```

`src/backend/alembic.ini` selects `src/backend/migrations/`; the parallel
`src/backend/alembic/` directory is not selected by the current configuration and
must not be treated as a second migration root. No frontend files, Feature 007
specification, or Feature 001–007 planning artifacts are changed by this planning
task. A future Feature 010 implementation must use the status/outbox contract in
this plan.

**Structure Decision**: Extend the existing FastAPI backend and configured
migrations tree. Keep transport-specific route code thin and use one service for
photo ingestion, authorization, deduplication, persistence, and outbox writes.

## Architecture Decisions

### 1. Reuse Feature 007's persistence path

Feature 007's `/photos` JSON contract is used by the current frontend. Keep it as
the canonical path and make the multipart `/photos/upload` route an adapter. Both
call the same validation, identity, Event-check, Cloudinary, DB, and outbox logic.
Do not introduce a second photo model or Cloudinary persistence path.

The existing unauthenticated JSON behavior is intentionally tightened:

- Require a valid Guest JWT and a matching persisted GuestSession.
- Verify any caller-supplied Event ID/code against the JWT Event.
- Derive the stored Guest and display name from the verified session.
- Apply the Feature 008 5 MiB limit to both routes.
- Return only Photo ID/status for pending, rejected, or hidden uploads/retries;
  include media URLs only for approved photos.

Preserve request field names and standard response envelopes where possible.
Feature 007 callers that lack a token or send an image over 5 MiB must be updated;
this is an explicit access-control/size requirement, not an accidental compatibility
break.

### 2. Shared upload service and content deduplication

The two route adapters produce validated in-memory image bytes and pass them to one
submission service. The service validates actual image format, enforces Event layout
and lifecycle policy, computes SHA-256, and writes to Cloudinary under a unique
public ID. It explicitly sets `pending` or `approved` based on Event moderation.

Use database uniqueness to handle races, not an application-only check:

1. Look up an existing idempotency key and content digest.
2. Return an active matching Photo, or HTTP 410 for a matching soft-deleted Photo.
3. If not found, upload a uniquely named Cloudinary object.
4. Insert Photo, key binding (if supplied), and approved-event outbox work in one
   transaction. When a new key resolves to an active content duplicate, persist it
   as an alias to the existing Photo.
5. On a uniqueness race, roll back, remove the losing Cloudinary object, load the
   winning Photo, and return it as a duplicate success.

The optional key preserves callers that do not yet send one; the content digest
still prevents duplicate photos for same-Guest/same-Event submissions. A supplied
key reused with different bytes returns 409.

### 3. Authorization and album semantics

- Upload: valid Guest JWT + persisted GuestSession + Event active/in schedule/not
  deleted, using `is_event_accepting_guests()`.
- Guest album: valid same-Event credential; only `approved` and non-deleted rows;
  Event status may be `active`, `locked`, or `archived` regardless of schedule;
  draft and soft-deleted Events are denied.
- Host album: authenticated owner of the non-deleted Event; all non-deleted statuses,
  including pending/rejected/hidden; Event schedule does not remove existing photos.
- Host Live Wall subscription: owner and active, non-deleted Event. Guest
  subscription: valid same-Event session and Guest-accepting Event.
- Admin moderation read/transition APIs remain in Feature 010. The explicit photo
  delete operation permits an Admin as required by the confirmed deletion policy.

Do not infer authorization from a path identifier or room name. Verify identity and
Event scope before querying photos or returning Cloudinary URLs.

### 4. Reversible moderation state

Add `hidden` to the Photo status constraint and `status_before_hidden` to retain the
prior status. Change the ORM/database fallback status default from `approved` to
`pending`; the shared service explicitly sets the Event-specific initial state.
`deleted_at` remains independent. Admin hide/restore/approve/reject updates are
owned by Feature 010; each visibility-changing transaction must enqueue the matching
real-time work. The current plan follows the explicit Admin-only decision even
though older PA3 documents describe Host moderation.

### 5. Durable outbox and Socket.IO rooms

Add a PostgreSQL outbox in the same transaction as Photo visibility changes,
explicit deletion, and Event soft deletion. The asynchronous dispatcher:

- Emits `new_photo_approved` only for committed approved photos.
- Emits `photo_removed` when an approved photo becomes unavailable.
- Emits `event_unavailable` when an Event is soft-deleted; connected clients clear
  photos and leave the room.
- Retries transient emission and Cloudinary destroy failures with bounded
  exponential backoff; records attempts and sanitized errors for operations.

Clients authenticate, join `event:{event_uuid}`, resynchronize through REST after
join/reconnect, and deduplicate by `photo.id`. Outbox delivery is at-least-once.
The user selected PA3's event names over PA2's older `new_photo_added` name.

Feature 004's existing Event soft-delete path needs a narrow hook to enqueue
`event_unavailable` in the same transaction. Feature 010 must similarly write
moderation status and outbox state atomically. These are implementation
coordination points only; neither is edited during this planning task.

### 6. Pagination and compatibility

Keep the album response `data` as an array to preserve the current frontend parser.
When both `page` and `size` are passed, return a bounded deterministic slice plus
`X-Page`, `X-Page-Size`, and `X-Total-Count` headers, and expose them through CORS.
A no-query request retains the existing unpaginated behavior for compatibility; new
consumers must use pagination. Sort by `created_at DESC, id DESC`.

The query plan uses an Event/status/created-time index for Guest reads and a
non-deleted Event/created-time index for Host reads. Verify the 10,000-photo
first-page performance criterion against disposable PostgreSQL data.

## Data Model Changes

See [data-model.md](./data-model.md) for field definitions, constraints, state
transitions, indexes, and transaction boundaries.

The planned Alembic revision is `004_event_album_gallery`, after
`003_create_photos_table` under the configured `src/backend/migrations/versions/`
path. It will:

1. Add `Photo.content_sha256` and `Photo.status_before_hidden`.
2. Expand `check_photo_status` to include `hidden`, add a hidden-state consistency
   constraint, and change the default Photo status from `approved` to `pending`.
3. Add a unique partial content index that includes soft-deleted Photo rows.
4. Add `photo_submission_keys` for multiple idempotency-key aliases per Photo.
5. Add `photo_event_outbox` plus due-work and Event indexes.
6. Add the album query index needed for deterministic pagination.

Historical content hashes remain null; no migration downloads Cloudinary media.
Per the user's decision, content deduplication begins with submissions accepted
after Feature 008 deployment. Some legacy rows also lack a GuestSession association
and cannot be safely matched to a Guest.
Migration scripts are planned only and must not be run against a shared or
production database as part of this task.

## API Design

See [photo-api.md](./contracts/photo-api.md).

| Operation | Authorization | Visibility/behavior |
|---|---|---|
| `POST /api/v1/photos` | Guest | Canonical Feature 007 JSON path; 5 MiB; shared service |
| `POST /api/v1/photos/upload` | Guest | Multipart adapter; same shared service |
| `GET /api/v1/photos/event/{id_or_code}` | Same-Event Guest or owning Host | Guest: approved only; Host: every non-deleted status |
| `DELETE /api/v1/photos/{photo_id}` | Owning Host or Admin | Soft-delete and durable remote cleanup |

Success uses the standard `{success,data,message}` envelope. Errors are sanitized and
do not expose Event existence, photo URLs, database details, or raw provider errors
to unauthorized callers.

## Security Considerations

- Enforce JWT type, GuestSession existence, Event claim, Host ownership, and Admin
  role using existing dependencies and service checks.
- Do not accept client-supplied Guest IDs, Event IDs, room names, or uploader names
  as authorization facts.
- Validate MIME and actual image format before Cloudinary; bound bytes in memory and
  never write uploads to disk.
- Keep non-approved statuses out of Guest list responses and approved notifications.
- Do not include an image or thumbnail URL in a Guest upload/duplicate receipt until
  the Photo is approved.
- Do not return metadata or URLs for cross-Event requests or 410 deleted-content
  dedup responses.
- Use a unique Cloudinary public ID per newly attempted upload; never overwrite a
  different photo.
- Keep provider/database exception details in logs only; use sanitized HTTP errors.
- Ensure the 5 MiB limit and authentication tightening are communicated to current
  callers and covered in regression tests.
- Socket.IO rooms are derived after authentication; Event codes/IDs from clients
  cannot join arbitrary rooms.

## Failure Handling and Consistency

| Failure | Planned behavior |
|---|---|
| Invalid, corrupt, wrong-MIME, or oversized image | Reject before Cloudinary; no Photo row |
| Invalid Guest/Event or non-accepting Event | Reject before upload; no metadata/URL disclosure |
| Cloudinary configuration unavailable | 503; no Photo row |
| Cloudinary upload failure | 502; no Photo row |
| DB failure after Cloudinary success | Roll back, attempt remote destroy, surface failure without success response; log cleanup failure for reconciliation |
| Same idempotency key, different content | 409; no second Photo |
| Same content under another key | Return existing active Photo; no second object/row |
| Matching Photo soft-deleted | 410 without metadata/URL; do not upload again |
| Concurrent same-content upload | Unique DB constraint selects one; clean up loser object; return winning Photo |
| Cloudinary delete failure | Photo remains soft-deleted; outbox retries and exposes failure for reconciliation |
| Socket emit failure/process restart | Outbox retry; at-least-once delivery; client dedup and REST resync |
| Guest disconnect/reconnect | Reauthorize, rejoin matching room, fetch REST pages, deduplicate Photo IDs |
| Event soft-deleted with active Live Wall | Outbox emits `event_unavailable`; clients clear displayed photos and leave room |

## Testing Strategy

1. **Unit**: Image data-URL/multipart parsing, actual MIME/format matching, 5 MiB
   boundaries, SHA-256 identity, key conflict, hidden-state transitions, and
   visibility filters.
2. **API contract**: Update
   `src/backend/tests/test_layouts_photos.py` and
   `src/backend/tests/integration/test_photo_upload.py`; add focused album and
   real-time integration tests. Preserve valid Feature 007 payload/response shapes
   while adding valid Guest credentials.
3. **Authorization**: Guest same-Event, cross-Event, expired, missing session;
   Host owner/non-owner; Admin-only deletion/moderation behavior; deleted Event.
4. **Consistency**: Cloudinary success followed by DB failure; cleanup failure;
   same-key retries; cross-key duplicate; soft-deleted duplicate; concurrent unique
   index race; outbox retry after restart.
5. **Realtime**: Two isolated rooms, commit-before-notify, approved/hide/delete
   transitions, Event invalidation, reconnect/resync, duplicate notifications.
6. **Performance**: Seed 10,000 photos and measure paginated first-page p95 under
   1 second; run 50 concurrent Guest submissions; measure notification p95 under
   2 seconds.
7. **Migration**: Run upgrade/downgrade only against an ephemeral local PostgreSQL
   database and verify the configured Alembic chain; no live/shared migration.

## Implementation Boundaries and Dependencies

### In scope for Feature 008 implementation

- Extend the existing backend photo routes/service with shared authorization and
  validation.
- Add the Photo fields, idempotency table, outbox, migration, album filters, and
  explicit delete/cleanup behavior.
- Add Socket.IO backend wiring, room authorization, approved/removal/invalidation
  events, dispatcher, and tests.
- Coordinate the narrow Event soft-delete hook with Feature 004 and the moderation
  transaction/outbox contract with Feature 010.

### Out of scope for this planning task

- No application code, frontend, package manifest, migration, or database changes.
- No modification to Feature 007 specification/plan/tasks or Features 001–006
  artifacts.
- No Feature 009 download implementation or public sharing.
- No Feature 010 account/moderation API implementation; its integration contract is
  documented only.
- No AI Concept Advisor / UC09.
- No `tasks.md`; `/speckit-plan` ends at Phase 1.

### Coordination dependencies

- **Feature 007**: retain its API path and final-image metadata; update test callers
  that relied on unauthenticated or >5 MiB requests only in an approved
  implementation scope.
- **Feature 004**: emit Event invalidation atomically when its existing soft-delete
  operation commits.
- **Feature 010**: use Admin-only status transitions and write notification outbox
  work in the same transaction.
- **Frontend Live Wall**: a future client must add/use `socket.io-client`, join after
  authentication, use REST resync, clear on `event_unavailable`, and deduplicate by
  Photo ID. No frontend changes are part of this plan task.

## Remaining Issues

No product-policy clarification remains open after the recorded user answers.
Implementation coordination remains for the Feature 004 and 010 transaction hooks,
the future Live Wall client, and reconciliation of the PA2/PA3 event-name and PA3
Host-moderation documentation conflicts. The current plan follows the user's
explicit selection of PA3 event names and Admin-only moderation.

The existing root `requirements.md` described in the prior context is absent; the
existing checklist is `checklists/requirements.md`. No `tasks.md` has been created.

## Complexity Tracking

No constitution gate is waived. The PostgreSQL outbox is the minimum additional
mechanism needed to make committed visibility changes retryable without adding a
separate broker.
