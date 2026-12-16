# Photo API Contract: Event Album & Gallery

**Base path**: `/api/v1`  
**Response envelope**: `{ "success": true, "data": ..., "message": "..." }`

All photo upload routes use one shared submission service. The route body selects
the transport adapter only; it does not select a different persistence flow.

## Authentication and ownership

- Upload: `Authorization: Bearer <Guest JWT>` is required. The token must identify
  an existing GuestSession scoped to the target Event.
- Album read: allow either (a) a valid Guest JWT scoped to the requested Event or
  (b) an active Host JWT whose account owns the requested, non-deleted Event.
- Guest reads allow `active`, `locked`, or `archived` Events regardless of schedule,
  but deny `draft` and soft-deleted Events. Guest uploads and Guest subscriptions
  use the Event-acceptance rule.
- Host reads allow locked and archived Events but not soft-deleted Events.
- Admin moderation queue and detail APIs belong to Feature 010. The explicit photo
  delete operation below permits an Admin.
- Verify the Guest session and Event before processing image bytes or Cloudinary
  calls. Caller-supplied IDs/names never override the authenticated identity.

## Upload a photo — canonical Feature 007 request path

`POST /api/v1/photos`

Headers:

```http
Authorization: Bearer <Guest JWT>
Content-Type: application/json
Idempotency-Key: <optional, 1..128 characters>
```

Request retains the Feature 007 JSON body:

```json
{
  "event_code": "ABCD2345",
  "uploader_name": "Guest display name",
  "image_data": "data:image/jpeg;base64,...",
  "layout_type": "1x4",
  "canvas_metadata": {
    "frame_id": null,
    "filter": "original"
  }
}
```

`event_id` may be used instead of `event_code`; if both are supplied, both must
resolve to the token's Event. A supplied `guest_session_id` must match the token.
The persisted Guest identity and display name are read from the verified
GuestSession; the caller-provided `uploader_name` is not authoritative.

Validation:

- Decoded image bytes are at most 5 MiB.
- Allowed actual formats are JPEG, PNG, and WebP; declared MIME and file format must
  agree.
- Invalid base64, empty data, unsupported formats, corrupt images, or unsupported
  layout values are rejected before Cloudinary upload.
- Event layout restrictions continue to apply.
- New status is `pending` for moderated Events and `approved` otherwise.

Responses:

- `201 Created`: first successful submission.
- `200 OK`: same-key retry or active content duplicate; returns the existing
  result in the standard envelope. Approved photos may return their `PhotoRead`;
  pending, rejected, and hidden photos return only a safe receipt with `id` and
  `status`, never `public_id`, `image_url`, or `thumbnail_url`.
- `400 Bad Request` / `422 Unprocessable Entity`: invalid body, encoding, MIME,
  image, or layout.
- `401 Unauthorized`: absent, invalid, expired token or missing GuestSession.
- `403 Forbidden`: identity/Event mismatch or Guest upload to a non-accepting Event.
- `404 Not Found`: Event does not exist or is soft-deleted.
- `409 Conflict`: an existing idempotency key is bound to different image bytes.
- `410 Gone`: the matching same-Guest/Event content is already soft-deleted; response
  contains no Photo metadata or URL.
- `413 Payload Too Large`: decoded bytes exceed 5 MiB.
- `502 Bad Gateway`: Cloudinary upload failure.
- `503 Service Unavailable`: Cloudinary configuration/service unavailable.
- `500 Internal Server Error`: persistence failed; response does not imply success.

If a Cloudinary upload succeeds but database persistence fails, roll back database
work and attempt to destroy the unreferenced Cloudinary object. If cleanup also
fails, emit a structured operator-visible reconciliation error. Do not expose
provider or database internals in the API response.

## Upload a photo — multipart compatibility adapter

`POST /api/v1/photos/upload`

Headers are the same as the JSON route. Body is multipart with `file` and
`layout_type`. The adapter enforces the same 5 MiB decoded limit, actual image
validation, Guest/Event checks, content hash, idempotency behavior, persistence,
moderation status, and outbox work. Preserve its existing minimal `data` fields
for approved photos. For pending, rejected, or hidden photos, return only the safe
receipt (`id`, `status`) with no media URL or public identifier.

## Read an Event album

`GET /api/v1/photos/event/{event_id_or_code}`

Authentication is either an authorized same-Event Guest or the owning Host. A
Guest receives approved, non-deleted photos only. The Host receives all
non-deleted statuses. Responses remain an array at `data` to preserve the existing
frontend parser.

For paginated requests, pass both query parameters:

```http
GET /api/v1/photos/event/{event_id_or_code}?page=1&size=10
```

- `page` is 1-based; `size` is 1–100.
- Supplying only one parameter is `422`.
- Results sort by `created_at DESC, id DESC`.
- The response includes `X-Page`, `X-Page-Size`, and `X-Total-Count`.
- The FastAPI CORS configuration exposes these response headers to browser clients.
- With neither parameter, retain the current unpaginated response for compatibility.
  New album clients must request pagination.
- Empty results return `data: []` and valid pagination headers when pagination is
  requested.

Cross-Event Guest requests return a sanitized `403`; missing/soft-deleted Events
return `404`. No metadata or URL is returned on denied requests.

## Explicit photo delete

`DELETE /api/v1/photos/{photo_id}`

Allowed for the owning Host or an Admin. The transaction sets `deleted_at` and
enqueues Cloudinary destruction plus `photo_removed`. Return `202 Accepted` in the
standard envelope with the Photo identifier and cleanup state; do not return the
deleted image URL. Repeated deletion is idempotent. Cleanup failures remain
retryable and visible in outbox/operator state.

## Compatibility matrix

| Existing behavior | Planned behavior |
|---|---|
| Feature 007 `POST /photos` JSON route | Path and field names retained; Guest JWT required |
| Frontend Axios attaches a token when present | Guest token authorizes the same request; no client change in this planning task |
| JSON data URL may be up to 15 MiB | Feature 008 5 MiB decoded limit applies to both routes |
| Caller may send Event/name without authentication | Rejected; verified GuestSession supplies identity |
| `GET /photos/event/...` is public and unpaginated | Authentication required; legacy no-query array remains; paginated requests are additive |
| `/photos/upload` multipart flow | Retained as adapter; shared validation/persistence flow |
| Feature 007 upload returns `PhotoRead` | Retained for `/photos`; duplicate is `200` and first creation is `201` |
| Upload response for non-approved photo includes media URLs | Return only `id` and `status` until approval, as explicitly clarified |

These authentication and file-size changes are required by the clarified Feature
008 policy. Any caller without a Guest token or whose export exceeds the new limit
must be updated in a separately approved integration scope.
