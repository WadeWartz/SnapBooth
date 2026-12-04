# Phase 0 Research: Event Album & Gallery

**Feature**: `008-event-album-gallery`  
**Date**: 2026-12-04

## Repository findings

- The constitution requires PostgreSQL metadata, Cloudinary-only image storage,
  async FastAPI operations, versioned Alembic migrations, standardized response
  envelopes, and a Socket.IO room-based Live Wall. It names
  `python-socketio[asyncio]` and `socket.io-client`; neither is present in the
  current backend requirements nor frontend package manifest.
- Feature 007 specifies `POST /api/v1/photos` as the edited-photo persistence API.
  The current frontend's `uploadPhoto()` calls `/photos` with JSON and its shared
  Axios client attaches the stored Bearer token when present. Its album helper calls
  `GET /photos/event/{eventIdentifier}` and expects `data` to remain an array.
- The backend currently has two independent upload paths:
  - `POST /photos` is unauthenticated, accepts a JSON data URL up to 15 MiB, accepts
    caller-supplied Event/uploader values, auto-approves, and uses
    `photo_service.create_photo()`.
  - `POST /photos/upload` requires a Guest token, applies a 5 MiB multipart limit and
    Event acceptance checks, sets status according to Event moderation, and uses a
    separate Cloudinary/ORM path. It checks the declared MIME type but not the image
    bytes. Its Cloudinary cleanup exception is swallowed.
- `GET /photos/event/{event_id_or_code}` is currently unauthenticated, unpaginated,
  and returns every non-soft-deleted moderation status.
- `require_guest` validates Guest JWT claims. Upload code additionally verifies that
  the referenced `GuestSession` still exists and belongs to the Event. Host
  dependencies and Event ownership helpers are already available.
- `is_event_accepting_guests()` rejects soft-deleted, non-active, pre-start, and
  post-end Events. This is appropriate for new uploads and Guest subscriptions, but
  not for Guest album reads: the accepted policy permits reads for locked, archived,
  and out-of-schedule Events while the credential is valid.
- `Photo.status` currently permits `pending`, `approved`, and `rejected`; `deleted_at`
  is a separate soft-delete field. Migration `003_create_photos_table` is the latest
  revision in the configured migration chain.
- `src/backend/alembic.ini` sets `script_location = migrations` and points to
  `src/backend/migrations/versions`. The separate `src/backend/alembic/` directory
  contains an unchained legacy migration and is not the path selected by that
  configuration.
- PA3 documents REST resynchronization, auto-reconnect, Event-room isolation,
  `new_photo_approved`, and `photo_removed`. PA2 also uses `new_photo_added`. PA4
  confirms Socket.IO is planned and absent from the current runtime.
- PA3 describes Host moderation, while the current Feature 008 clarification assigns
  moderation changes to Admins in Feature 010. The explicit current user decision is
  the planning basis; the older PA3 moderation ownership is recorded as a
  documentation conflict and is not silently carried forward.
- The requested root file `specs/008-event-album-gallery/requirements.md` is absent.
  The existing quality checklist is
  `specs/008-event-album-gallery/checklists/requirements.md`.

## Decisions

### D1. One Feature 007 pipeline, with compatible route adapters

**Decision**: Keep `POST /api/v1/photos` as the canonical public request path because
it is specified by Feature 007 and used by the current frontend. Keep
`POST /api/v1/photos/upload` as a compatibility adapter. Both handlers must validate
their transport-specific input and delegate to one shared submission service for
Guest/Event authorization, image validation, content deduplication, Cloudinary
storage, persistence, and outbox creation.

**Rationale**: This preserves the existing Feature 007 request path and avoids a
second persistence pipeline. The frontend's Axios client already attaches the Guest
token when available.

**Alternatives considered**:

- Make `/photos/upload` canonical: rejected because the Feature 007 contract and
  current caller use `/photos`.
- Keep independent storage services: rejected because status, validation, cleanup,
  and authorization already diverge between the paths.

**Compatibility boundary**: Both routes now require a valid Guest credential, and
all payloads are subject to the 5 MiB Feature 008 limit. These are intentional
security/size tightenings; old anonymous clients and payloads above 5 MiB will fail.
The existing JSON field names, route, response envelope, and `data` representation
remain compatible for valid callers. The Guest/Event identity and uploader display
name are derived from the verified Guest session, not trusted from the body.

### D2. Authorization and Event lifecycle

**Decision**:

- Guest uploads and Guest Socket.IO subscriptions require a valid Guest session for
  the Event and the existing Event-acceptance rule (not deleted, active, and within
  schedule).
- Guest REST album reads require a valid same-Event credential and an Event whose
  status is `active`, `locked`, or `archived`, regardless of schedule; draft and
  soft-deleted Events are denied.
- Host album reads require an authenticated Host who owns the non-deleted Event and
  include all non-deleted statuses regardless of Event schedule/status.
- Host Socket.IO subscriptions require ownership and an active, non-deleted Event.
- An unknown or soft-deleted Event is not exposed through album reads. Guest
  cross-Event requests are rejected before photo lookup.

**Rationale**: This reuses existing authentication and lifecycle helpers while
respecting the clarified distinction between write/subscription eligibility and
read access.

### D3. Image validation and content deduplication

**Decision**: Decode either JSON data-URL or multipart input to the same in-memory
byte sequence. Enforce a decoded size of at most 5 MiB, verify the declared MIME
type against the image format, and use Pillow verification for JPEG, PNG, or WebP
before Cloudinary upload. Compute SHA-256 over those exact validated bytes.

Deduplicate by `(event_id, guest_session_id, content_sha256)`, including soft-deleted
photo rows. A live duplicate returns its existing photo as success. Approved photo
responses may include image URLs; pending/rejected/hidden responses return only a
safe receipt containing Photo ID and status. A duplicate whose matching row is
soft-deleted is not re-uploaded and returns HTTP 410 without the deleted photo's
metadata or URLs. A supplied `Idempotency-Key` is optional for legacy clients,
limited to 128 characters, and is unique per Guest session. Reuse with the same
digest returns the stored result; reuse with a different digest is a 409 conflict.

**Rationale**: Exact-byte hashing is deterministic and does not require perceptual
image processing. The database unique index is the concurrency backstop; a losing
concurrent upload removes its unreferenced Cloudinary object and returns the
winning photo.

**Alternatives considered**:

- Perceptual/pixel-equivalence hashing: rejected because it requires canonical image
  decoding/re-encoding and a product-level definition of "same content".
- Deduplication only while a photo is active: rejected by the user's decision to
  block re-submission after explicit deletion.

Legacy photo rows retain a null content hash because a migration must not fetch
Cloudinary media or perform remote content hashing. The user confirmed that
deduplication begins with uploads accepted after Feature 008 deployment; historical
rows are not backfilled. This is necessary because some current Feature 007 rows
also have no persisted Guest session identity.

### D4. Moderation visibility and reversible `hidden`

**Decision**: Extend the existing status constraint to include `hidden`. Add
`status_before_hidden`, which records the non-hidden status when an Admin hides a
photo. A restore action without a new target restores that prior state; an explicit
Admin approval may transition it to `approved`. Clear the prior-state field whenever
the photo leaves `hidden`. Keep `deleted_at` independent. Change the ORM/database
fallback status default from `approved` to `pending`; the shared service explicitly
sets the Event-specific initial state.

**Rationale**: This provides a reversible state without conflating moderation with
soft deletion. Guest/Live Wall queries remain restricted to `approved`; Hosts see
all non-deleted statuses. Only Feature 010's Admin workflows change moderation.

**Coordination**: Feature 010 must update status and write the corresponding outbox
record in the same database transaction. PA3's planned Host moderation is a
documented conflict with the current explicit Admin-only decision.

### D5. Durable real-time and media-cleanup work

**Decision**: Add a PostgreSQL outbox written in the same transaction as photo
creation, moderation visibility changes, explicit photo deletion, and Event
soft-deletion invalidation. An asynchronous dispatcher emits PA3's selected event
names (`new_photo_approved`, `photo_removed`) and a small Event invalidation event.
Cloudinary deletion is retried from the same durable work table. Use at-least-once
delivery, stable outbox IDs, bounded backoff, and client deduplication by photo ID.

The approved event is emitted only after commit. Pending/rejected/hidden photos are
never sent as approved. Soft-deleting an Event immediately sends an invalidation to
connected clients, clears the displayed album, and closes the Event subscription.
That requires a narrow integration from Feature 004's existing soft-delete service
to the outbox; it does not change Event lifecycle policy.

**Rationale**: A direct post-commit Socket.IO emit can be lost when the process
fails. The outbox makes the database commit and the intent to notify atomic, permits
retry, and also records failed remote-media deletion for reconciliation.

**Alternatives considered**:

- Emit directly after commit: rejected because a process crash can permanently lose
  an update.
- Add Redis or another message broker: rejected for the initial single-instance
  50-concurrent-client target because no broker exists in the current stack.

**Deployment boundary**: The initial plan targets one Socket.IO application
instance. Horizontal Socket.IO fan-out needs a shared manager and deployment
service and is outside this feature's current baseline.

### D6. Real-time reconnect and synchronization

**Decision**: A client authenticates during Socket.IO connection, requests
`join_event` for the Event, and the server derives/validates the room key
`event:{event_uuid}` from its credential and database ownership check. After a
successful join, the client fetches the authorized REST album and deduplicates
in-flight socket events by `photo.id`. On reconnect, it repeats join then REST
resynchronization. The `photo_removed` event removes the photo from Live Wall
results; `event_unavailable` clears the entire event view and disconnects it.

**Rationale**: The room name is never treated as authority, REST remains the
source-of-truth recovery mechanism, and photo-ID deduplication follows PA3.

### D7. Migration and persistence

**Decision**: The future migration is revision `004_event_album_gallery`, following
`003_create_photos_table` under the path configured by `src/backend/alembic.ini`.
It adds the content digest, hidden-state restoration field, idempotency-key table,
outbox table, status constraints, and supporting indexes. Do not alter the separate
unchained `src/backend/alembic/` directory. Do not run a migration against any
database as part of planning.

**Rationale**: This follows the active migration chain and avoids editing historical
migrations or inventing a second migration root.

### D8. Album pagination and response compatibility

**Decision**: Preserve the existing list response body as a `data` array. New
paginated requests pass both `page` (1-based) and `size` (1–100); the response
includes `X-Page`, `X-Page-Size`, and `X-Total-Count` headers. A request without
pagination parameters retains the existing unpaginated behavior for compatibility.
New album clients must use pagination. Order by `created_at DESC, id DESC`.

**Rationale**: This keeps the current frontend array parser working while allowing
bounded first-page requests and pagination metadata for new consumers.

### D9. Deletion behavior

**Decision**: `DELETE /api/v1/photos/{photo_id}` is authorized for the owning Host
or an Admin. It soft-deletes the row and enqueues Cloudinary destruction plus
`photo_removed`. The API returns accepted/deletion-pending state; retries are
tracked durably. A failed Cloudinary destroy is visible in structured logs and
outbox state for operator reconciliation. Repeated deletion is idempotent.

**Rationale**: Database visibility changes immediately, while remote deletion can
be retried without restoring a removed photo to the album.

## Conflicts and coordination notes

1. **Socket event name**: PA2 says `new_photo_added`; PA3 uses
   `new_photo_approved` and `photo_removed`. The user selected PA3's names. Preserve
   this record so the older PA2 diagrams can be reconciled separately.
2. **Moderation actor**: PA3 assigns moderation to the Host; the current clarified
   Feature 008 decision assigns it to Admin/Feature 010. Plan to the explicit
   current decision and flag the PA3 document inconsistency; do not edit PA3 here.
3. **Upload size/auth**: Feature 007's API accepts data URLs up to 15 MiB and is
   currently unauthenticated. Feature 008 requires Guest authorization and 5 MiB.
   The route and payload shape are retained, but this intentional security/size
   tightening must be reflected in integration tests and communicated to any caller
   that does not attach a valid Guest token or compresses above the limit.
4. **Migration roots**: `alembic.ini` selects `migrations/`; the parallel
   `alembic/versions` directory is not selected by this configuration.
5. **Requirements artifact**: The root `requirements.md` named in earlier context
   is absent; the existing checklist is under `checklists/requirements.md`.

## Remaining coordination

No unresolved product-policy decision remains after the recorded answers. Before
implementation, coordinate the Feature 010 status-transition/outbox transaction,
the Feature 004 Event soft-delete invalidation hook, and the future frontend Socket.IO
consumer. No implementation, dependency installation, or database migration was
performed during planning.
