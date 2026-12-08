# Feature 009 Download API Contract

**Base path**: `/api/v1`  
**Existing router**: `src/backend/app/api/v1/photos.py` (`/photos`)  
**Status**: Proposed planning contract; no routes are implemented in this phase.

## Common conventions

- Operation creation, status, and errors use the existing
  `{ "success": true|false, "data": ..., "message": ... }` envelope.
- Successful image and ZIP responses are direct binary content, not JSON.
- A download operation UUID identifies transient state but is never a bearer
  credential. Revalidate the authenticated Host and Event ownership for every
  operation request.
- Only an active owning Host (`role == "host"`) may create, read, or retrieve
  an album operation. Admin-only credentials are not an owning-Host substitute.
- `Cache-Control: private, no-store` applies to file responses. Do not return
  Cloudinary URLs, `public_id`, server paths, credentials, or raw provider
  errors.
- Routes use existing UUID/event-code resolution patterns. Exact path additions
  require implementation review against router ordering and OpenAPI output.

## Individual photo download

```http
GET /api/v1/photos/{photo_id}/download
Authorization: Bearer <Host access token or Guest JWT>
```

Authorization:

| Caller | Required checks |
|---|---|
| Guest | Valid Guest JWT; GuestSession still exists; token Event matches the Photo Event; Event is non-deleted and Guest-readable under Feature 008; Photo is approved and non-deleted |
| Host | Active Host account; Event is non-deleted; `Event.host_id` matches the Host; Photo belongs to that Event and is approved/non-deleted |
| Admin | An Admin-only role is denied; the Host allowance requires an authenticated Host identity that owns the Event |

Success:

- `200 OK`, direct original-image bytes.
- `Content-Type` is the validated, allow-listed upstream type (`image/jpeg`,
  `image/png`, or `image/webp`), not a guessed transformation type.
- `Content-Disposition: attachment` uses a generated safe filename such as
  `snapbooth_photo_<photo-id>.<verified-extension>`. Do not use uploader text
  or Cloudinary identifiers in the filename.
- Include `Content-Length` when known and `X-Content-Type-Options: nosniff`.
- Never substitute the thumbnail, resize, or re-encode the source.

## Create an album archive operation

```http
POST /api/v1/photos/event/{event_id_or_code}/downloads
Authorization: Bearer <owning Host access token>
```

Only the owning Host may create the operation. Require an active `host` role;
the existing `require_host` dependency also accepts Admin and is insufficient
by itself. Guests, unauthenticated callers, Admin-only callers, and non-owner
Hosts are denied. Select only approved, non-deleted Photos for the non-deleted
Event. The operation includes one entry per selected Photo and no cross-Event
entries.

Return `202 Accepted` in the standard JSON envelope:

```json
{
  "success": true,
  "data": {
    "operation_id": "opaque-uuid",
    "event_id": "event-uuid",
    "state": "queued",
    "processed_photos": 0,
    "total_photos": 501,
    "state_transitions": [
      {"sequence": 1, "state": "queued", "occurred_at": "2026-12-08T12:00:00Z"}
    ],
    "partial": false,
    "skipped_photos": 0,
    "download_url": null
  },
  "message": "Album download operation accepted."
}
```

The Backend starts generation automatically after accepting the request; it
does not itself trigger a browser download. Do not provide an ETA. The values
above illustrate the response shape only; the count is example data, not a
performance limit. When ready, `download_url` identifies the Backend file route
and the Host client automatically requests it.

## Read operation state and progress

```http
GET /api/v1/photos/downloads/{operation_id}
Authorization: Bearer <owning Host access token>
```

Return `200 OK` with the standard envelope and:

- `state`: `queued`, `preparing`, `ready`, or `failed`;
- `processed_photos` and `total_photos`;
- `partial` and `skipped_photos`;
- `state_transitions`: all applicable transitions since creation, in order,
  each with a sequence, state, and timestamp;
- `failure`: sanitized `{code, message}` only when the operation is failed;
- `download_url` only while the operation is ready.

`processed_photos` counts each selected photo once when its bounded retrieval
process finishes, whether included or skipped; transport retries do not inflate
the photo count. Each omitted source increments `skipped_photos`. If some valid
sources were included, the operation is ready and partial. If none can be
included, the operation is failed. For more than 500 eligible photos, the Host
must be able to observe each applicable `queued`, `preparing`, `ready`, and
`failed` transition. Returning the full retained transition history ensures
later REST polls still expose brief transitions; polling alone without that
history is insufficient. Do not broadcast Host-only state to the shared Event
Socket.IO room. Poll cadence and operation retention are deployment-specific
and are not numeric limits in this contract.

After HTTP 202, generation failures do not change the already-issued response.
While the transient operation exists, status remains HTTP 200 and reports
`state: failed` with a sanitized failure code/message. Initial validation or
admission failures before HTTP 202 use the standard sanitized error response.

## Download or resume the archive

```http
GET /api/v1/photos/downloads/{operation_id}/file
Authorization: Bearer <owning Host access token>
Range: bytes=<start>-
If-Range: "<etag>"
```

The `Range` and `If-Range` headers are used only when resuming the same
operation's immutable archive. Support a single byte range. If a valid range
is supplied and `If-Range` is absent or matches the current ETag, return
`206 Partial Content` with `Accept-Ranges: bytes`, `Content-Range`,
`Content-Length`, and the same ETag. If `If-Range` does not match, ignore the
range and return the full archive as `200 OK`. Reject malformed, unsupported
multi-range, or unsatisfiable ranges before sending bytes with `416 Range Not
Satisfiable`.

Successful file headers:

```http
Content-Type: application/zip
Content-Disposition: attachment; filename="snapbooth_event_<event-id>.zip"
Cache-Control: private, no-store
X-Content-Type-Options: nosniff
ETag: "<operation-specific-validator>"
Accept-Ranges: bytes
```

The archive uses generated Photo-ID-based entry names and verified image
extensions. It does not contain Event titles, uploader names, or provider URLs.
The status response communicates `partial` and `skipped_photos` before the
client starts the automatic download.

A client disconnect leaves the operation available for resume until idle
expiry. A completed full response or range reaching the archive's final byte
releases the buffer and removes the operation. A successful range that ends
before the archive's final byte leaves it available for another request. A file
request for a failed operation returns sanitized `409 Conflict`; an expired or
unavailable operation returns a non-disclosing `404 Not Found`. After cleanup,
the client starts a new operation rather than attempting resume.

Before any archive bytes are sent, revalidate that the Event is non-deleted,
the authenticated Host still owns it, and every snapshotted Photo still belongs
to that Event and is approved and non-deleted. If any check fails, invalidate
the whole archive, discard its buffer, append a `failed` transition with a
sanitized failure, and return no file content. The failed operation remains
readable through status while its transient record exists.

Explicit Host-requested cancellation and a DELETE route are out of scope.
Abandonment is handled by the operation's deployment-configured idle expiry;
generation failure, completed transfer, expiry, and application shutdown still
release resources.

## Error behavior

Errors before binary delivery starts use the existing sanitized JSON error
envelope from `app/core/exceptions.py` and `app/core/responses.py`.

| Condition | Planned HTTP behavior |
|---|---|
| Missing, invalid, or expired credentials | `401 Unauthorized` |
| Guest cross-Event request, non-owner Host, or Guest ZIP request | `403 Forbidden` without media details |
| Unknown or soft-deleted Event/Photo | `404 Not Found` without media details |
| Empty eligible album or file requested before `ready` | Sanitized `409 Conflict` with a clear standard message |
| Generation fails after HTTP 202 | Status `200` with `state: failed` and sanitized failure code/message |
| File requested for a failed operation | Sanitized `409 Conflict` |
| Unknown, expired, restarted, or unavailable operation | Non-disclosing `404 Not Found` |
| Upstream source unavailable/corrupt/truncated but other entries succeed | Ready partial ZIP; each omitted source increments processed and skipped counts |
| No source can be included or archive generation/capacity fails after acceptance | Failed operation; status remains `200` while available, file request is `409` |
| Configured admission capacity exhausted before acceptance | Sanitized retryable `503 Service Unavailable`; include `Retry-After` only if a retry time is known |
| Invalid/unsatisfiable range | `416 Range Not Satisfiable` before body delivery |

If failure occurs after binary bytes have started, the Backend cannot replace
those bytes with a JSON error envelope. The connection ends incomplete; the
client validates the expected length and may resume using `Range` while the
operation remains available.

## Frontend compatibility boundary

No frontend source is changed by this plan. The existing Host client must later
call the operation endpoint, poll its status, display state and processed/total
counts, show partial status when present, and automatically request the binary
file when ready. The Guest client can call only the single-photo route. The
Backend remains the authorization boundary even when the caller uses a direct
browser download.
