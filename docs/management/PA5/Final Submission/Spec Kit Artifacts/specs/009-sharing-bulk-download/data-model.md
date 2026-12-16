# Feature 009 Data Model

**Feature**: Sharing & Bulk ZIP Download  
**Persistence impact**: None planned; no model change or migration.

Feature 009 uses the existing Event, GuestSession, and Photo records. The
archive operation is volatile application state, not a new database entity.

## Existing entities

### Event

| Existing field | Feature 009 use |
|---|---|
| `id` | Scopes Photos and album operations |
| `host_id` | Must match the authenticated Host for individual Host downloads and ZIP operations |
| `event_code` | Existing alternative event identifier for the operation request |
| `status` | Guests may read only the Feature 008 eligible states |
| `deleted_at` | A deleted Event cannot be downloaded |

### GuestSession

| Existing field | Feature 009 use |
|---|---|
| `id` | Must match the verified Guest JWT subject |
| `event_id` | Must match the Guest token Event and Photo Event |

The database row must still exist; the Guest JWT claim alone is not sufficient.

### Photo

| Existing field | Feature 009 use |
|---|---|
| `id`, `event_id` | Identify the requested original and enforce Event isolation |
| `guest_session_id` | Existing creator relation; not an authorization substitute |
| `public_id`, `image_url` | Resolve the stored original through the Cloudinary adapter |
| `thumbnail_url` | Not used for downloads |
| `status` | Individual and ZIP download require `approved` |
| `deleted_at` | Soft-deleted photos are ineligible |
| `layout_type` | Descriptive metadata only; does not cause re-layout or re-encoding |

The model has no dedicated size, format, or pixel-dimension column. The plan
therefore retrieves the stored original and validates its upstream MIME type;
it must not apply Cloudinary thumbnail transformations. Current Feature 008
uploads are limited to 5 MiB decoded, but historic media sizes are not established
by the model.

## Transient entity: DownloadOperation

`DownloadOperation` exists only in the process-local coordinator. It is not
stored in PostgreSQL, is not an audit record, and does not survive process
restart. Its identifier is random and is not an authorization token.

| Attribute | Meaning |
|---|---|
| `operation_id` | Opaque UUID returned by the create-operation contract |
| `event_id` | Event to which the operation is scoped |
| `owner_host_id` | Authenticated owning Host; checked on every status/file request |
| `photo_ids` | Snapshot of approved, non-deleted Photo IDs selected at operation creation |
| `total_photos` | Eligible count captured for the operation |
| `processed_photos` | Number of selected photos whose retrieval process completed, whether included or skipped; transport retries do not increment the photo count |
| `skipped_photos` | Number of unavailable/invalid source images omitted |
| `state` | Current operation state: `queued`, `preparing`, `ready`, or `failed` |
| `state_transitions` | Ordered `{sequence, state, occurred_at}` records exposed by status responses so REST polling cannot miss a brief state |
| `partial` | True when at least one source was skipped and at least one was included |
| `failure_code`, `failure_message` | Sanitized values set only after an accepted operation fails; never include provider or server details |
| `archive_buffer` | Finalized `BytesIO` ZIP, retained only while the operation is available; read in bounded chunks |
| `archive_size`, `etag` | Immutable byte length and validator used for range delivery |
| `created_at`, `last_activity_at`, `expires_at` | In-process lifecycle timestamps; retention/idle duration is deployment-specific and unconfirmed |
| `task_handle`, `transfer_lock` | Coordinator task and per-chunk buffer-read coordination for range delivery; never exposed in API responses |

Do not include provider URLs, credentials, exception text, filesystem paths, or
Cloudinary `public_id` values in status responses. A failed operation exposes
only the sanitized failure code and message confirmed in the API contract.

## State and cleanup rules

```text
created -> queued -> preparing -> ready -> removed after complete transfer
                    |             |
                    +-> failed    +-> failed if preflight eligibility check fails
                                  |
                                  +-> removed after abandonment/idle expiry
failed -> removed after operation-record expiry
```

- A network interruption during file delivery does not immediately terminate
  the operation; the immutable archive remains `ready` for a range request
  until the configured idle expiry.
- A successful full `200` response, or a successful `206` range that reaches
  the archive's final byte, counts as a completed transfer and removes the
  operation after releasing its buffer. A successful range ending earlier leaves
  it available until a later request or idle expiry.
- A partial archive is still `ready`; `partial` and `skipped_photos` communicate
  omitted source images.
- An empty eligible album fails before operation acceptance with the standard
  empty-album outcome; it does not create an empty successful operation.
- All-source retrieval failure, Event/Photo invalidation, ZIP construction or
  capacity failure, completed transfer, idle expiry, and application shutdown
  release archive bytes and task state. Failed operation metadata remains
  available only for its transient lifetime so the Host can read the failure.
- Append every applicable transition (`queued`, `preparing`, `ready`, `failed`)
  to `state_transitions`. Status responses return the complete history and the
  current state; a later poll therefore includes transitions that occurred
  between polls.
- Cleanup is idempotent. Shutdown stops new work, closes upstream responses,
  waits for in-flight ZIP writes, and releases buffers. Explicit user-requested
  cancellation is out of scope.
- A ready archive is revalidated against current Event ownership and each
  snapshotted Photo's Event membership, approved status, and deletion state
  immediately before any bytes are served. Any mismatch invalidates the whole
  archive and transitions the operation to `failed`, with no content delivered.
- A server restart discards transient operations. Subsequent operation requests
  return non-disclosing `404`; the Host starts a new request. No database
  restoration or long-term archive storage is planned.
- The process-local model requires one worker and one instance with no
  cross-process request routing. Other deployment topologies are unsupported
  unless a separately approved shared-state design is adopted.

## Relationships

```text
Event 1 ─── * Photo
Event 1 ─── * GuestSession
Event 1 ─── * transient DownloadOperation
Host 1 ─── * transient DownloadOperation
DownloadOperation * ─── * eligible Photo (captured Photo IDs)
```

No schema, Alembic revision, relationship, or persistent queue is added.
