# Implementation Plan: Sharing & Bulk ZIP Download

**Git branch**: `Backend` (Spec Kit feature: `009-sharing-bulk-download`)  
**Date**: 2026-12-08  
**Spec**: [spec.md](./spec.md)

**Input**: Existing Feature 009 specification and recorded clarification decisions.

## Summary

Extend the existing photo API and service with authenticated original-photo
delivery and Host-owned album ZIP operations. After an authorized Host requests
an archive, the Backend starts generation automatically, exposes its status and
the completed archive through the API, and the Host client requests the file
route after observing `ready`. Feature 009 remains Backend-only.

The proposed ZIP operation is transient and process-local. A bounded coordinator
retrieves eligible Cloudinary originals asynchronously, builds an in-memory
archive, and keeps it available only while that operation exists. Status reads
return the operation's transition history as well as its current state, so brief
`preparing` transitions are not lost between REST polls. This design is viable
only when deployment routing keeps create, status, and file requests on the
same single worker and instance. The actual Render topology is unknown; verifying
that condition is a release gate, not a verified property.

This design is conditional on a capacity gate. A complete archive retained in
RAM has memory proportional to its final size, and the repository does not state
the target service's memory, CPU, worker count, archive-size limit, or concurrent
ZIP capacity. The architecture must not be treated as capacity-verified until
benchmarked on the intended deployment and its admission/size boundaries are
confirmed.

## Technical Context

**Language/Version**: Python 3.10+ (repository requirement)  
**Primary Dependencies**: FastAPI, SQLAlchemy 2 async, `httpx`, Cloudinary SDK,
Python standard-library `zipfile` and `io`  
**Storage**: PostgreSQL for existing Event/Photo/GuestSession metadata;
Cloudinary for original images; transient ZIP bytes in process memory only  
**Testing**: `pytest`, `pytest-asyncio`, `httpx` ASGI test client; isolated
PostgreSQL performance harness for load measurements  
**Target Platform**: Linux ASGI service documented as Render/Uvicorn in PA4;
actual deployment configuration and resource tier are not present in the repo  
**Project Type**: Asynchronous REST web service with an existing Socket.IO ASGI
wrapper  
**Performance Goals**: Progress is required for albums with more than 500
approved, non-deleted photos. No ZIP completion-time, memory, concurrency, or
maximum-album-size target is established.  
**Constraints**: Zero local media/archive files; no persistent archive or
durable job queue; preserve stored original bytes; enforce Event-scoped
authorization; binary success responses remain distinct from the standard JSON
error envelope  
**Scale/Scope**: Must exercise the 500-photo boundary and an album above 500.
There is no documented upper bound on album size or number of simultaneous ZIP
operations.

## Constitution Check

| Principle | Gate | Planning result |
|---|---|---|
| Security and secrets governance | Pass | Authenticate every operation, enforce same-Event/owner access, validate Cloudinary source URLs, and never return provider URLs or credentials in errors. Do not inspect runtime `.env` values. |
| Zero local file storage | Pass with constraint | Use in-memory archive bytes only. Reject `SpooledTemporaryFile` and other strategies that may spill media/archive bytes to disk. |
| Frictionless Guest experience | Pass | Same-Event Guest individual downloads use existing Guest JWT/session authorization; no Guest account or new identity model. |
| Real-Time Live interaction | Pass | Do not publish Host-only download progress to the shared Event Socket.IO room. Authenticated REST status responses include retained state transitions, avoiding missed short-lived states without adding a new transport. |
| Specification-driven development | Pass | Plan and contracts derive from the existing Feature 009 specification; no implementation, tests, or migrations are created in this phase. |

**Gate caveat**: The zero-disk policy and resume requirement imply retaining the
complete archive in RAM. The repository does not establish that this is safe for
the intended workload. Implementation must remain gated on the benchmark and
deployment decisions in [research.md](./research.md).

## Architecture

### Individual photo retrieval

Add a download route under the existing `/api/v1/photos` router. Resolve the
Photo and its Event before fetching any media. Allow either:

- an active owning Host account whose `Event.host_id` matches the authenticated
  user; or
- a valid Guest JWT whose Event claim matches the Photo's Event, whose
  `GuestSession` still exists, and whose Event is non-deleted and readable under
  Feature 008's Guest album rules (`active`, `locked`, or `archived`).

Do not treat Admin as Host for this feature; the existing `require_host`
dependency also accepts Admin, so the role and owner must be checked explicitly.
Only `approved`, non-deleted photos in non-deleted Events qualify. Cross-Event,
unknown, or unauthorized requests return a sanitized standard error without
media bytes or source locations.

Retrieve the saved original URL, not `thumbnail_url` or a transformed URL.
Extend the existing Cloudinary adapter with an async `httpx` streaming helper;
validate the URL against the configured Cloudinary host/resource path, disable
unvalidated redirects, and do not send Cloudinary API credentials to the CDN
request. Forward only an allow-listed image MIME type and safe attachment
filename. Do not resize, recompress, or otherwise transform the image.

### ZIP generation and memory management

Use the existing Cloudinary adapter boundary and an `httpx.AsyncClient` shared
through FastAPI lifespan. Fetch source media one image at a time; stage a source
only long enough to verify a complete response, then write it to the archive.
Use Python's standard-library `zipfile` with `ZIP_STORED`: photo formats are
already compressed, and this avoids unnecessary recompression while preserving
each entry's source bytes. Finalize the central directory before marking the
operation ready. Fetch media asynchronously, then send each complete, validated
source to a dedicated bounded `ThreadPoolExecutor` for serialized ZIP writes.
Do not perform synchronous ZIP writes, image verification, or large copies on
the FastAPI event loop. Keep at most one source staged per preparing operation;
await each write before fetching the next source for that operation.

The executor uses only the Python standard library. Its worker count and the
number of admitted preparations must be derived from deployment measurements.
Each operation may have at most one outstanding write, so coordinator admission
bounds queued executor work. Keep ZIP work off the default executor so it does
not contend directly with existing `asyncio.to_thread()` Cloudinary SDK calls.
At shutdown, stop new work, close upstream streams, await in-flight writes, and
then release buffers and executor resources.

Keep the completed archive in one operation-owned `BytesIO` buffer. This is
necessary for byte-range resume without regenerating the ZIP or retaining
separate copies of all source images. Serve it in bounded response chunks; do
not make a second whole-archive copy with `getvalue()`. Coordinate each
buffer-position read so simultaneous transfers cannot interfere. This is **not**
constant-memory streaming: peak memory includes each growing/retained archive,
one staged source per concurrently preparing operation, HTTP/response chunks,
and ZIP/runtime overhead. Count preparing and ready operations and active
transfers against measured admission and aggregate-memory bounds; limiting only
concurrent generation is not enough. Enforce a measured source-byte ceiling
while reading rather than trusting `Content-Length`; compare actual bytes to
the declared length when present and use Pillow verification off the event loop
to reject corrupt or truncated content before adding an entry. The existing
5 MiB upload cap applies to current submissions, but the repository does not
establish the size of historical Cloudinary media; do not assume that limit
covers existing images.

Do not select `SpooledTemporaryFile`: it may spill to local disk, contrary to
the documented RAM-only archive policy. Although Python `zipfile` supports
writing to an unseekable stream, direct one-pass delivery cannot provide
byte-range resume from the same immutable archive after disconnect without
retaining or rebuilding earlier output. A temporary Cloudinary archive is not
selected because the repository defines no raw-archive ACL, TTL, quota, or
crash-safe deletion lifecycle.

The in-process coordinator must bound queued/preparing operations, retained
ready-archive bytes, aggregate in-memory archive bytes, active archive transfers,
individual-photo upstream transfers, and upstream connections separately.
Admission exhaustion before HTTP 202 returns a sanitized retryable service
error. If a source or archive crosses a measured limit after acceptance, fail
the operation with a sanitized capacity failure; do not silently omit an
otherwise eligible photo or return an archive that appears complete.

The capacity model is intentionally expressed as bounds to measure, not as
unverified numeric targets. For each preparing operation, peak working memory
includes the growing ZIP buffer, one staged source, image-verification and ZIP
overhead, and response/executor buffers. A ready operation retains its ZIP
buffer; each active transfer adds bounded response chunks. Aggregate exposure
is the sum across admitted preparing and ready operations plus the service
baseline. `BytesIO` growth can involve transient allocation overhead, so the
actual peak must be measured on the target runtime rather than inferred from
source byte totals alone. The maximum source size, archive size, queue length,
concurrency, timeout, retry policy, and idle expiry remain unset until the
deployment benchmark and historical-media compatibility check establish them.

### Large-album operation lifecycle

1. The Host submits an album operation request. The API verifies an active Host
   owns the non-deleted Event, snapshots the approved/non-deleted Photo IDs, and
   creates a volatile `queued` operation. Empty albums and admission failures
   fail before acceptance with sanitized standard errors.
2. The lifespan-managed coordinator starts generation automatically and
   transitions to `preparing`. It fetches each original asynchronously, verifies
   the complete image, appends it to the ZIP outside the event loop, and updates
   `processed_photos` after each selected photo's retrieval process finishes,
   whether included or skipped. Transport retries do not increment the photo
   count; omitted sources increment both progress counters.
3. If at least one valid source is included, finalize the archive and transition
   to `ready`; skipped sources make it a partial archive. If no source can be
   included, or archive construction/capacity fails, discard archive bytes and
   transition to `failed`. Never write corrupt/truncated source content.
4. Record each `queued`, `preparing`, `ready`, or `failed` transition in an
   ordered in-memory history. The initial `202` includes the queued transition;
   each authenticated status response includes the current state and every
   transition so far. The Host can therefore observe brief transitions even
   when they occur between REST requests. Do not emit progress to the shared
   Event Socket.IO room, which may include Guests.
5. Once status reports `ready`, the Host client automatically requests the file
   route. The Backend exposes the completed archive and supports HTTP byte-range
   resume against the same immutable archive. The Backend cannot trigger a
   browser download without that client request.
6. Before sending any archive bytes, revalidate the non-deleted Event, current
   Host ownership, and every snapshotted Photo's Event membership, approved
   status, and non-deleted state. If any check fails, discard the archive,
   transition the operation to `failed` with a sanitized reason, return no
   content, and have the file route return `409 Conflict`. This closes the
   stale-archive case when eligibility changes after preparation; it cannot
   retract bytes already sent if a moderation/deletion change races with an
   active transfer, which remains a coordination risk for those workflows.
7. Keep a ready archive available across an interrupted transfer until its
   measured idle expiry. A complete transfer releases the archive and removes
   the operation. Failed operation metadata remains readable while its
   transient record exists, with no archive buffer; after expiry or process
   restart, operation routes return non-disclosing `404`.

The manager is deliberately not durable. Process restart loses all operations;
the Host must submit a new request. The repository has a lifespan-managed photo
outbox worker and a Socket.IO ASGI wrapper, but these do not provide shared ZIP
operation state. Render/Uvicorn is a documented target, not a verified
worker/instance topology. This process-local design is supported only when the
confirmed deployment uses one application instance and one Uvicorn worker with
no cross-process routing. Multi-worker or multi-instance deployment is a
release blocker unless an approved shared-state architecture is selected.

The state-history list makes each applicable state transition observable even
when a transition occurs between REST polls. Status requests remain owner
authorized; no progress is broadcast to a room shared with Guests.

### API contract and compatibility

Proposed paths are detailed in
[contracts/download-api.md](./contracts/download-api.md). They follow the
existing `/api/v1/photos` router and event identifier conventions:

- individual photo: `GET /api/v1/photos/{photo_id}/download`
- create album operation: `POST /api/v1/photos/event/{event_id_or_code}/downloads`
- operation status: `GET /api/v1/photos/downloads/{operation_id}`
- archive bytes: `GET /api/v1/photos/downloads/{operation_id}/file`

Create/status responses use the existing `{success, data, message}` envelope.
Successful file responses are binary, with content type and safe attachment
filename, never a JSON success envelope. Errors before binary delivery starts
use the existing sanitized JSON error envelope. A failure after the HTTP body
has started cannot be replaced with JSON; clients detect an incomplete transfer
from the connection and `Content-Length`, then resume with `Range` while the
operation remains available.

### Security and failure handling

- Re-check operation owner and current Event availability on status and
  file requests; operation UUIDs are identifiers, not credentials.
- Before generation and immediately before serving a ready archive, confirm the
  Event/Photo membership and approved/non-deleted eligibility. If any snapshotted
  Photo is no longer eligible, invalidate the entire archive and expose the
  sanitized failed state instead of constructing a new partial archive. No
  Feature 010 implementation is changed.
- Generate ZIP entry names from Photo UUIDs plus verified MIME extensions; never
  use uploader names, Event titles, Cloudinary identifiers, or path components.
- Return `Cache-Control: private, no-store` and `X-Content-Type-Options:
  nosniff`; omit Cloudinary URLs, provider errors, filesystem paths, and secrets.
- Treat unavailable, corrupt, or truncated source content as a skipped item;
  count its completed attempt and mark a non-empty archive partial. A corrupt or
  incomplete source must never be written as a ZIP entry. If all eligible
  sources are skipped, return a failed operation rather than an empty success.
- Apply HTTP connect/read/pool and total-operation timeouts; values require
  benchmark and provider/deployment confirmation. Retry policy must be bounded
  and documented before implementation; it must not inflate progress counts.
- Cleanup is idempotent on every terminal path. Explicit Host cancellation is
  out of scope; inactivity expiry, generation failure, completed transfer, and
  application shutdown still release resources.

**CDN privacy boundary**: the existing Feature 008 album API exposes approved
Cloudinary image URLs to authorized album readers. Feature 009 can keep its own
download/status responses private and avoid disclosing new URLs, but cannot make
already-public Cloudinary assets private without a separate approved storage/API
change.

## Hosting and Capacity Analysis

### Verified repository/documentation facts

- PA4 documents a Render/Uvicorn FastAPI service, managed Neon/Supabase
  PostgreSQL, and Cloudinary. Local `docker-compose.yml` runs only PostgreSQL.
- No Render service configuration, Dockerfile, worker count, CPU/memory tier,
  temporary-disk quota, or production instance count is present in the
  repository. No Cloudinary account quota or media-download rate limit is
  documented.
- `DB_POOL_SIZE=10` and `DB_MAX_OVERFLOW=20` are database pool settings, not
  safe ZIP concurrency or compute capacity.
- PA2/PA3 contain general event-concurrency figures of 30 and 50 Guests; these
  differ and do not specify simultaneous ZIP operations. Feature 008's
  opt-in performance test exercises 10,000 album rows and 50 concurrent photo
  submissions, not ZIP generation.
- The current Feature 008 upload contract caps new decoded image payloads at
  5 MiB. PA2 gives an approximate 1–2 MiB upload target. These do not describe
  all historical media or cap Event album size.

### Proposed assumptions, not verified limits

- Process-local operation state is safe only with one ASGI application instance
  and one Uvicorn worker, with no cross-process routing during an operation.
  This is a proposed deployment condition, not a verified Render configuration.
- Use a process-local bounded operation manager and one archive buffer per
  admitted operation. Do not rely on sticky sessions, multi-worker behavior, or
  multi-instance routing.
- Treat 500 and 501 photos as mandatory benchmark points, not as a maximum
  album size or memory guarantee.

### Unresolved capacity targets

The exact deployment tier, process/worker count, number of instances, CPU/RAM,
safe archive/source byte ceilings, simultaneous preparation/download limits,
queue capacity, source timeout/retry policy, idle expiry, and completion-time
target cannot be inferred from this repository. `DB_POOL_SIZE=10` and
`DB_MAX_OVERFLOW=20` are database pool settings, not ZIP limits. PA2's 30-Guest
and PA3's 50-Guest figures conflict and neither defines ZIP concurrency.
For scale context only, 500 files at 5 MiB each would total 2,500 MiB before
ZIP/runtime overhead; this is a hypothetical calculation, not an observed
album size or supported workload. No numeric service limit is verified.

The current verified configuration is limited to repository facts: PA4 names
Render/Uvicorn as the target; application settings define database pool values
but no ZIP, worker, or memory controls; no Render service manifest or Dockerfile
is present. No `.env` values or credentials were inspected. The backend source
does contain a Socket.IO ASGI wrapper and a lifespan-managed photo outbox
worker, despite PA4's statement that Socket.IO is not active. Neither feature
provides shared transient ZIP state.

### Benchmark methodology

1. Obtain the actual Render plan, instance CPU/RAM, process and worker count,
   instance topology, routing behavior, disk policy, and Cloudinary quotas from
   the service owner without requesting or recording secrets. Confirm the
   single-instance/single-worker condition or block this process-local design.
2. Use synthetic JPEG/PNG/WebP fixtures and a mocked Cloudinary-compatible
   service. Include representative aggregate source sizes, at least one
   unusually large image, and test corrupted/truncated responses. Do not log
   production URLs or credentials.
3. Measure 500 and 501 approved-photo operations, then larger albums and
   aggregate source sizes. Record peak RSS, CPU, operation duration, source and
   archive bytes, event-loop lag, executor utilization, DB pool use, and cleanup.
4. Sweep multiple simultaneous ZIP operations and active downloads while
   exercising the historical 30- and 50-Guest event-load points separately.
   Measure normal Event API latency/availability and realtime delivery impact;
   do not treat either Guest count as a ZIP concurrency target.
5. Test per-operation and aggregate memory growth, source staging, retained
   ready archives, transfer chunks, cleanup of completed/failed/abandoned
   operations, process restart, and attempted worker/instance changes.
6. Repeat on the confirmed staging tier. Derive and approve source/archive byte
   ceilings, queue and concurrency admission, timeout/retry settings, and idle
   expiry from measured capacity. Document numeric release gates and rerun
   boundary and overload tests; do not invent values in this plan.
7. Inject source 404, timeout, throttling, server errors, corrupt/truncated
   content, client disconnect, shutdown, and range resume. Verify partial versus
   failed outcomes, transition history, ZIP integrity, resource release, and no
   local disk writes.

## Testing Strategy

No test files are created or run during planning. The implementation phase should
add focused unit, contract, integration, and opt-in performance tests:

- Unit: authorization predicate, Cloudinary URL allow-list, safe filenames/MIME,
  state-transition history, progress accounting, range parsing, corrupt-source
  rejection, partial-source behavior, and cleanup on exceptions/shutdown.
- Contract/integration: authorized Guest/Host individual downloads; unauthorized
  Guest/Host/Admin; cross-Event IDs; draft/deleted Event; pending/rejected/hidden/
  deleted Photo; binary headers and unchanged bytes; empty album; ZIP membership,
  image fidelity, and `ZipFile.testzip()`.
- Lifecycle: exactly 500 and 501 approved photos; all applicable state
  transitions observable from status history; automatic client file request
  after ready; interrupted byte-range resume; expiry, process restart, and
  concurrent status/file requests.
- External failures: Cloudinary 404/timeout/5xx/throttle, partial archives,
  all-source failure, corrupt source, and error-envelope sanitization.
- Capacity: peak memory/CPU, larger aggregate sources, at least one unusually
  large source, multiple simultaneous ZIP operations, 30/50 Guest coexistence
  points, normal Event service latency, worker/instance behavior, cleanup, and
  local-disk-write detection on confirmed deployment-like infrastructure.

## Project Structure

### Documentation (this feature)

```text
specs/009-sharing-bulk-download/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── download-api.md
```

### Existing source code to extend in a later implementation phase

```text
src/backend/app/
├── api/v1/photos.py
├── core/config.py
├── main.py
├── models/
│   ├── event.py
│   ├── guest_session.py
│   └── photo.py
├── realtime/photo_socket.py
└── services/
    ├── cloudinary_service.py
    ├── photo_service.py
    └── photo_outbox_service.py

src/backend/tests/
├── contract/
├── integration/
└── performance/
```

**Structure Decision**: Add planning artifacts only under the existing Feature
009 directory. A later implementation should extend the existing photo router,
photo service, Cloudinary adapter, and app lifespan. No competing download
service, new database entity, migration, frontend change, or dependency is
selected.

## Post-Design Constitution Check

The proposed design preserves the zero-local-file policy, existing identity
systems, response conventions, and specification boundaries. The full in-memory
archive is the only selected approach that simultaneously preserves the current
RAM-only archive policy and same-operation byte-range resume without adding a
remote archive store. It is not safe to deploy without measured memory/archive
limits and bounded admission. The repository does not establish those values;
this is an explicit pre-implementation capacity gate, not a verified pass for
any deployment tier.

## Complexity Tracking

No database/schema complexity or external dependency is introduced. The
in-memory operation manager is selected to support progress and same-operation
resume under the current no-persistent-archive constraint. If deployment
measurements show that it cannot safely support the required albums, or if the
single-worker/single-instance condition cannot be met, this plan is blocked
pending an approved architecture decision; do not silently add disk, a durable
queue, shared cache, or long-term object storage.
