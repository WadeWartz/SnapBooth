# Feature 009 Research

**Date**: 2026-12-08  
**Branch**: `Backend`  
**Scope**: Backend planning only; no code or tests changed.

## Repository findings

- The active Feature 009 spec and clarification log are the planning authority:
  [spec.md](./spec.md). The reviewer-owned checklist is
  [checklists/quality.md](./checklists/quality.md); the built-in specification
  checklist is [checklists/requirements.md](./checklists/requirements.md).
  Both are read-only in this planning update; the built-in checklist retains
  stale explanatory notes.
- The actual backend uses FastAPI, SQLAlchemy async, PostgreSQL, Cloudinary,
  and Python Socket.IO. Relevant implementation files are
  `src/backend/app/api/v1/photos.py`,
  `src/backend/app/core/deps.py`,
  `src/backend/app/services/photo_service.py`,
  `src/backend/app/services/cloudinary_service.py`,
  `src/backend/app/realtime/photo_socket.py`, and
  `src/backend/app/services/photo_outbox_service.py`.
- `photos.py` currently provides photo submission, authorized album listing,
  and deletion; no individual download or ZIP route exists. There is no
  `zipfile`, `StreamingResponse`, or Cloudinary-download helper in the backend.
- `cloudinary_service.py` wraps synchronous upload/delete SDK calls using
  `asyncio.to_thread()`. `httpx` is already a backend dependency and is used
  asynchronously for Google token verification, but not for Cloudinary media
  retrieval.
- `Photo` stores `event_id`, `guest_session_id`, Cloudinary `public_id`,
  `image_url`, `thumbnail_url`, `layout_type`, moderation `status`, and
  `deleted_at`. It does not store a separate media-format, byte-size, or
  dimension field. The `image_url` is the original upload URL; the thumbnail
  URL is built with Cloudinary transformations.
- `photo_service.list_event_photos()` validates Guest token Event scope,
  confirms the GuestSession still exists, allows Guests to read non-deleted
  `active`, `locked`, or `archived` Events, and excludes non-approved/deleted
  photos from Guest results. Host album access is limited to the owning Host
  and a non-deleted Event. Reuse these read rules; do not reuse upload's
  stricter event-acceptance/time checks.
- `require_host` admits both Host and Admin roles. Feature 009 must explicitly
  reject Admin-only callers because its clarified actors are the owning Host
  and same-Event Guest.
- Actual Socket.IO support exists in `main.py` and `realtime/photo_socket.py`;
  `main.py` mounts the Socket.IO ASGI wrapper, and album/realtime tests cover
  room authorization. This contradicts PA4's statement that Socket.IO is not
  active in the runtime. Event rooms accept Guest and Host subscribers, so they
  are not suitable for Host-only operation progress. `photo_event_outbox`
  durably dispatches photo visibility notifications and remote deletion work;
  it is not a ZIP job queue. No repository deployment file specifies Uvicorn
  workers or Render scaling.
- PA3 UC08 Alt 4a explicitly calls for background-queue processing above 500
  photos and automatic download on readiness. The clarified specification
  distinguishes Backend generation from the Host client's subsequent file
  request. A bounded in-process queue preserves automatic generation but is not
  durable and does not survive process restart.
- PA3 UC08 BR-08.2's 1200x3600-pixel/300-DPI target is conditional on the
  layout's defined stored output. The clarified Feature 009 rule preserves
  each stored image's format, dimensions, and bytes; the download path must not
  impose that target on other layouts.
- `main.py` starts the existing outbox dispatcher in FastAPI lifespan and
  cancels it at shutdown. This is a lifecycle pattern for transient
  coordination, but it does not persist in-memory archive bytes. Process-local
  ZIP state is only supported under a confirmed one-worker/one-instance
  topology; repository and Render configuration do not verify that topology.
- `cloudinary_service.py` wraps synchronous upload/delete SDK calls using
  `asyncio.to_thread()`. `httpx` and Pillow are already dependencies. The plan
  uses async HTTPX for Cloudinary CDN retrieval and offloads synchronous image
  verification and ZIP writes from the event loop; it adds no dependency.
- Feature 008 specifies Guest album reads for non-deleted `active`, `locked`,
  and `archived` Events and denies `draft`; actual
  `photo_service.list_event_photos()` implements that rule by rejecting draft
  and selecting only approved/non-deleted Guest photos. Host album access
  requires `role == "host"` and ownership; the shared `require_host` dependency
  also permits Admin and therefore needs an explicit role check in Feature 009.
- Feature 008 artifacts reserve moderation transitions to Feature 010 Admin
  workflows. Feature 009 must revalidate current status before serving a ready
  archive and invalidate it if any snapshotted photo is no longer eligible;
  no Feature 010 source or artifact is changed here.
- The backend dependency manifest already includes `httpx`, `cloudinary`,
  FastAPI, and SQLAlchemy. No dependency change is planned.

## Decisions

### D1. Fetch originals through the existing Cloudinary adapter

**Decision**: Extend `cloudinary_service` with an async media-fetch helper backed
by a lifespan-managed `httpx.AsyncClient`. Stream from the stored original
`Photo.image_url`; do not use `thumbnail_url`, Cloudinary transformations, or
provider API credentials in the CDN request. Validate that the URL is HTTPS and
belongs to the configured Cloudinary account/resource path; do not follow
unvalidated redirects.

**Rationale**: The saved original URL is already the canonical media reference,
and `httpx` is already installed. An async streaming client avoids blocking the
ASGI event loop and can enforce connection/read limits. The existing
Cloudinary adapter remains the media boundary.

**Alternatives considered**:

- Calling the synchronous Cloudinary SDK to download each image: rejected
  because it would require thread-pool work for each network operation and the
  SDK wrapper currently provides only upload/delete.
- Returning Cloudinary URLs to callers: rejected because the Backend must
  authorize and deliver the file itself, and errors/status responses must not
  expose media locations.
- Fetching caller-supplied URLs: rejected because it creates an SSRF boundary.

### D2. Retain one completed archive in RAM for resume

**Decision**: Assemble the ZIP using standard-library `zipfile` into one
operation-owned `io.BytesIO` buffer, fetching and staging only one source image
at a time. Enforce a measured source-byte ceiling while streaming, compare
received bytes with `Content-Length` when supplied, and verify image structure
with the already-installed Pillow library before adding an entry. Unavailable,
corrupt, or truncated sources are omitted and counted as skipped; no invalid
content is written. If a measured source/archive capacity bound is crossed
after `202`, fail the operation rather than silently omit an otherwise eligible
photo. Finalize the central directory before exposing `ready`. Use `ZIP_STORED`
initially so already-compressed JPEG/PNG/WebP bytes are not recompressed;
source entry bytes remain unchanged. Deliver archive data in bounded chunks
without copying the entire buffer, and synchronize per-chunk buffer reads for
concurrent range requests.

Run image verification and synchronous ZIP writes in a dedicated bounded
standard-library `ThreadPoolExecutor`, not on the FastAPI event loop or shared
default executor. Admit at most one outstanding write per preparing operation;
derive executor workers and preparing-operation limits from deployment
benchmarks. Await in-flight writes before releasing operation buffers at
shutdown.

**Rationale**: A complete immutable archive buffer allows the same operation to
serve a later `Range` request without regenerating earlier entries. It also
meets the existing RAM-only/no-temporary-file rule. It is not constant-memory:
memory grows with archive size and active operation count.

**Alternatives considered**:

- Store every source image in memory and then call `writestr`: rejected because
  this retains the full source album in addition to the ZIP.
- `SpooledTemporaryFile` or temporary files: rejected because they can spill
  generated media to local disk, conflicting with PA2/PA3's explicit RAM-only
  archive rule.
- Stream a ZIP directly to a non-seekable client response: Python's `zipfile`
  can write to unseekable streams, but this design rejects direct one-pass
  delivery because a disconnected client could not resume from the same
  immutable archive without retaining or rebuilding earlier bytes.
- Upload a temporary archive to Cloudinary: rejected because the repository
  documents no archive ACL, automatic TTL, quota, or crash-safe cleanup flow;
  it would add remote archive lifecycle and provider load.

**Capacity caveat**: This design is conditional on measuring and configuring
per-operation/archive bounds, admission concurrency, and expiry from the actual
deployment. The current repository does not prove a safe workload. See the
capacity analysis in [plan.md](./plan.md). Compare the measured source-size
ceiling with historical media; if an otherwise eligible source exceeds it,
fail the accepted operation with a sanitized capacity failure rather than
silently omit the photo or claim a complete archive.

### D3. Use a volatile operation coordinator, not a durable queue

**Decision**: Create a lifespan-managed in-process background worker queue and
coordinator that bounds preparing and ready operations, aggregate archive
bytes, active transfers, and waiting requests; it tracks status/progress and
owns each archive buffer. It retains an ordered transition history and returns
that history in every owner-authorized status response, ensuring brief states
remain observable despite REST polling. It is not written to PostgreSQL and is
lost on process restart.

**Rationale**: Feature 009 requires progress and a same-operation resumable
archive, but no audit record or durable job survives cleanup. The actual
deployment topology is unknown. This process-local design is only valid if
deployment verification confirms one application instance, one Uvicorn worker,
and no cross-process routing. The existing photo outbox is a durable
transactional notification/deletion queue; repurposing it for large file work
would mix unrelated retry and transaction semantics.

**Alternatives considered**:

- Persistent database queue or broker: rejected because no durable processing
  requirement is documented, no broker exists, and it would expand schema and
  operational scope.
- FastAPI `BackgroundTasks` per HTTP request: rejected because the operation
  needs an independently bounded queue and coordinator; it does not provide
  the required operation-state history or solve process restart/scaling.
- Socket.IO progress events: not selected. The existing room includes Guests,
  so broadcasting Host-only archive state there could disclose Host activity.
  Authenticated REST status reads return the retained transition history and
  check ownership on each read, so brief transitions remain observable without
  adding a new transport.

### D4. Keep binary delivery separate from API envelopes

**Decision**: Use the existing `{success, data, message}` JSON envelope for
operation creation/status and pre-delivery errors. Return image or ZIP bytes
directly for successful file delivery with media type, attachment filename,
and private/no-store caching headers. ZIP byte-range requests use standard
`206 Partial Content` semantics against the same operation. Initial validation
or admission failures before `202` use the sanitized error response. After
acceptance, status returns `200` with `state: failed` and sanitized failure
code/message; a failed-file request returns `409`, while an expired or
unavailable operation returns non-disclosing `404`. No cancellation endpoint
is included.

**Rationale**: This preserves the clarified binary success contract while
matching `success_response()` and global `HTTPException` sanitization for JSON
operations/errors.

### D5. Keep schema and migration unchanged

**Decision**: Model `DownloadOperation` as transient process state, not a
SQLAlchemy entity. Do not add a migration or any source-media metadata column
in this feature plan.

**Rationale**: Operation metadata and archive bytes expire together; the spec
explicitly does not require persistent audit history. Existing Photo/Event/
GuestSession fields supply the authorization and source references.

## Hosting and scale evidence

| Evidence | What it establishes | What it does not establish |
|---|---|---|
| PA4 deployment diagram identifies Render/Uvicorn, Neon/Supabase PostgreSQL, and Cloudinary | Intended service topology | Actual instance size, memory, CPU, worker count, or live plan |
| `docker-compose.yml` defines only PostgreSQL 16 | Local DB environment | A runnable/deployed backend container |
| `.env.example` defines DB pool size 10 and max overflow 20 | Existing DB pool defaults | ZIP concurrency or process memory capacity |
| PA2 NFR-03 says at least 30 concurrent Guests; PA2/PA3 architecture text also claims up to 50 | Existing event-load figures conflict | Any ZIP-generation concurrency target |
| Feature 008 opt-in performance test seeds 10,000 photos and exercises 50 concurrent submissions | Existing album-query/upload measurement pattern | ZIP time/memory or 500-photo archive capacity |
| Feature 008 upload contract sets a 5 MiB decoded limit for current uploads | A bound for new submissions | Historical Cloudinary object sizes, total album size, or archive capacity |

No Render service manifest, Dockerfile, worker configuration, Cloudinary quota,
or Cloudinary download-rate policy is checked in. Actual `.env` credentials
were not inspected.

## References

- Project principles: `.specify/memory/constitution.md`
- Feature 008 authorization/media contract:
  `specs/008-event-album-gallery/contracts/photo-api.md`
- Feature 008 data model and moderation ownership:
  `specs/008-event-album-gallery/data-model.md`
- Feature 008 real-time room contract:
  `specs/008-event-album-gallery/contracts/realtime-events.md`
- PA3 UC08: `docs/management/PA3/PA3-Group03.md`
- PA4 deployment mapping: `docs/management/PA4/PA4-Group03.md`
- Python `zipfile` reference: https://docs.python.org/3/library/zipfile.html
- Python `io` reference: https://docs.python.org/3/library/io.html
- HTTPX async streaming reference: https://www.python-httpx.org/async/#streaming-responses
- PA3 UC08: `docs/management/PA3/PA3-Group03.md` (including BR-08.2)

The Python `zipfile` documentation confirms `ZIP_STORED` is uncompressed,
`ZipFile` accepts file-like objects, and ZIP64 is enabled by default for
archives larger than 4 GiB. It also documents writing to unseekable streams,
which is a viable alternative for one-pass delivery but does not itself meet
Feature 009's resume-from-the-same-operation requirement. HTTPX recommends a
reused `AsyncClient` for connection pooling and requires streamed responses to
be closed; the proposed lifespan-managed client and response context satisfy
those constraints.
