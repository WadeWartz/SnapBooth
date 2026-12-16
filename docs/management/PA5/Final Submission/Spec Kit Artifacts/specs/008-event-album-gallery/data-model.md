# Data Model: Event Album & Gallery

**Feature**: `008-event-album-gallery`  
**Database**: PostgreSQL 16, SQLAlchemy async  
**Migration**: `004_event_album_gallery` after `003_create_photos_table`

## Existing entities

### Event

No Event columns are required. The existing Event supplies owner, lifecycle status,
schedule, moderation configuration, soft deletion, and Event code. All photo reads,
uploads, subscriptions, and outbox records are scoped to its UUID.

### GuestSession

No GuestSession columns are required. The verified Guest JWT identifies the session
and Event. Submission authorization also verifies that the GuestSession row still
exists and belongs to the token's Event.

### Photo

Existing columns include `id`, `event_id`, `guest_session_id`, Cloudinary
`public_id`, secure image and thumbnail URLs, uploader display name, layout,
`canvas_metadata`, moderation `status`, timestamps, and `deleted_at`.

| Field | Change | Rule |
|---|---|---|
| `status` | Expand check constraint and change default | `pending`, `approved`, `rejected`, `hidden`; the shared service sets moderation-derived status explicitly, and the model/database fallback becomes `pending` |
| `content_sha256` | Add nullable `CHAR(64)` | SHA-256 hex of validated submitted image bytes; null for historical rows |
| `status_before_hidden` | Add nullable `VARCHAR(20)` | Prior non-hidden status while `status='hidden'`; must be null otherwise |
| `deleted_at` | Existing | Remains distinct from moderation status and is not changed by hide/restore |

Constraints and indexes:

- `status_before_hidden` is null unless the current status is `hidden`; when hidden,
  its value is one of `pending`, `approved`, or `rejected`.
- Preserve `idx_photos_event_status_created`. Add unique partial index
  `uq_photos_event_guest_content_sha256` on
  `(event_id, guest_session_id, content_sha256)` where `guest_session_id` and
  `content_sha256` are non-null. It intentionally includes soft-deleted rows so
  explicit deletion cannot be bypassed by re-uploading the same content.
- Add album index `idx_photos_album_page` on
  `(event_id, created_at DESC, id DESC) WHERE deleted_at IS NULL`, suitable for
  deterministic pagination. Guest reads filter to `approved`; Host reads do not
  filter moderation state.
- Do not backfill `content_sha256` by downloading historical Cloudinary objects.

State rules:

```text
new photo (moderated Event)   -> pending
new photo (unmoderated Event) -> approved
pending/approved/rejected     -> hidden  [Admin stores prior status]
hidden                        -> prior status [Admin restore]
hidden                        -> approved [Admin explicitly approves]
any non-deleted state          -> soft-deleted [owning Host or Admin]
```

Only Feature 010's Admin workflows may transition moderation status. A soft-delete
does not overwrite the moderation status or hidden-state restoration value.

## New entities

### PhotoSubmissionKey (`photo_submission_keys`)

Stores idempotency-key bindings and aliases for content-deduplicated submissions.
This is necessary because one Photo may be returned for multiple distinct keys.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | Primary key |
| `guest_session_id` | UUID | Required; references the GuestSession |
| `idempotency_key` | `VARCHAR(128)` | Required; non-empty |
| `payload_sha256` | `CHAR(64)` | Required; exact submitted bytes |
| `photo_id` | UUID | Required; references Photo; remains linked when Photo is soft-deleted |
| `created_at` | timestamptz | Required, server-generated |

Unique constraint: `(guest_session_id, idempotency_key)`.

Foreign keys: `guest_session_id` references `guest_sessions.id`; `photo_id`
references `photos.id`. The unique constraint is named
`uq_photo_submission_keys_guest_key` in the migration and ORM metadata.

On reuse, a matching payload resolves to the referenced photo. A different payload
returns a conflict. If the referenced Photo is soft-deleted, return a non-disclosing
HTTP 410 without its metadata or URLs. When no header is supplied, content-level
deduplication still applies through `Photo.content_sha256`.

### PhotoEventOutbox (`photo_event_outbox`)

Durable work queue for post-commit Socket.IO notifications and Cloudinary deletion.
Outbox insertion is in the same PostgreSQL transaction as the state change it
represents.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | Primary key and stable notification ID |
| `event_id` | UUID | Required Event scope |
| `photo_id` | UUID | Nullable for Event-wide invalidation |
| `work_type` | `VARCHAR(40)` | `new_photo_approved`, `photo_removed`, `event_unavailable`, or `delete_cloudinary_media` |
| `payload` | JSONB | Required; contains only the data needed by the dispatcher |
| `attempt_count` | integer | Non-negative, default 0 |
| `available_at` | timestamptz | Required; retry scheduling |
| `lease_until` | timestamptz | Nullable claim lease for worker recovery |
| `delivered_at` | timestamptz | Nullable completion time |
| `last_error` | text | Sanitized operational failure detail; never returned to clients |
| `created_at` | timestamptz | Required, server-generated |

Indexes:

- `idx_photo_event_outbox_due` on `(available_at, created_at)` where
  `delivered_at IS NULL`.
- `idx_photo_event_outbox_event_created` on `(event_id, created_at)` for Event-scoped
  operational inspection.

Foreign keys: required `event_id` references `events.id`; nullable `photo_id`
references `photos.id`. The nullable Photo reference supports Event-wide
invalidation. Migration and ORM metadata must define the same targets and nullability.

Outbox consumers are at-least-once. Clients use photo ID to deduplicate gallery
items; dispatchers use outbox ID to correlate retries. A successful Cloudinary
destroy of an already-missing object is considered complete.

### Outbox processing lifecycle

The table is shared durable storage, but `work_type` selects distinct side-effect
handlers: `delete_cloudinary_media` performs Cloudinary destruction only; the three
notification types perform Socket.IO emission only. Do not combine a media delete
with a notification handler's success/failure result.

One long-lived asynchronous dispatcher is started and stopped with the FastAPI
application lifespan in the initial single-application-instance deployment. It
claims due, undelivered rows in a short database transaction with
`SELECT ... FOR UPDATE SKIP LOCKED`, writes a lease, commits the claim, then
performs the external side effect outside that transaction. A successful handler
marks the row delivered; a failed handler stores a sanitized error, increments
`attempt_count`, schedules a capped exponential-backoff retry in `available_at`,
and releases/lets expire the lease. A process restart can reclaim expired leases.
Repeated failures remain visible for operator reconciliation rather than being
silently discarded. The implementation must choose and test explicit polling,
lease, and backoff bounds. Multi-instance Socket.IO fan-out or worker
high-availability is not included; it requires a separately approved shared
Socket.IO manager/deployment design.

## Relationships

```text
Event 1 ─── * Photo
GuestSession 1 ─── * Photo
GuestSession 1 ─── * PhotoSubmissionKey
Photo 1 ─── * PhotoSubmissionKey
Event 1 ─── * PhotoEventOutbox
Photo 0..1 ─── * PhotoEventOutbox
```

## Transaction boundaries

1. **Create**: validate request and authorize; upload to Cloudinary; in one DB
   transaction insert Photo, optional key binding, and any approved-photo outbox
   row; commit before returning success. If database persistence fails, roll back
   and attempt Cloudinary cleanup. If cleanup also fails, log an operational
   reconciliation error.
2. **Content duplicate**: resolve under the unique index. For an active match,
   persist a supplied new key as an alias, then return a successful response (media
   URLs only if the existing status is `approved`). Return 410 for a soft-deleted
   match; never upload another object.
3. **Moderation transition**: Feature 010 updates status/restoration field and
   inserts the corresponding notification outbox row atomically.
4. **Explicit photo delete**: set `deleted_at`, enqueue Cloudinary destroy and
   `photo_removed` work in the same transaction; return accepted state.
5. **Event soft-delete**: Feature 004's existing deletion operation additionally
   records `event_unavailable` atomically with the Event state change. Connected
   clients clear the display and leave the room.

## Migration notes

- Add one revision under `src/backend/migrations/versions/`; do not edit prior
  revisions or the unconfigured `src/backend/alembic/versions/` directory.
- Existing rows receive null content hashes and null hidden restoration values.
- Content deduplication applies to Feature 008 uploads accepted after deployment;
  no historical Cloudinary hash backfill is performed. Some legacy `/photos` rows
  also have no GuestSession association, so they cannot be reliably deduplicated by
  Guest identity.
- Existing rows with status `pending`, `approved`, or `rejected` remain unchanged.
- Change the model and database default from `approved` to `pending` so any future
  insert that omits an explicit moderation decision fails closed.
- For downgrade, map any still-hidden photo back to its saved prior state before
  removing the hidden constraint/column. Downgrade drops submission-key and outbox
  history and is therefore an operational rollback, not a lossless history export.
- Do not execute migrations against a shared or production database as part of
  planning.
