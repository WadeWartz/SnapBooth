# Admin & Moderation API Contract

**Base path**: `/api/v1/admin`  
**Status**: Proposed Feature 010 Backend contract; no routes are implemented by
this planning phase.  
**Response envelope**:

```json
{
  "success": true,
  "data": {},
  "message": "Operation completed successfully"
}
```

Errors use the same envelope with `success: false`, `data: null`, and a
sanitized message.

## Authentication and authorization

Every endpoint below requires `Authorization: Bearer <access_token>` for an
active, non-soft-deleted account whose **current persisted** role is `admin`.
Protect the router with the existing `require_admin` dependency. A token role
claim or request-supplied role is never sufficient.

| Caller/condition | Result |
|---|---|
| Missing, invalid, malformed, or expired access token | `401 Unauthorized` |
| Guest, Host, or inactive Admin | Existing `403 Forbidden` behavior |
| Soft-deleted or unavailable account/target | Sanitized `404 Not Found` |
| Invalid state transition, already-resolved Report, or conflicting state | Sanitized `409 Conflict` |
| Invalid query/body fields | `422 Unprocessable Entity` |
| Database failure | Sanitized `500 Internal Server Error`; no success-shaped fallback |

## Pagination convention

List routes use `page` (1-based, default `1`) and `size` (default `10`,
range `1..100`) following the existing Event API. Sort newest first with an ID
tie-breaker. Search/filter values are validated by Pydantic/query constraints.
Exact paging response metadata should follow the existing `EventListResponse`
shape: `items`, `total`, `page`, and `size`.

## Host account administration

### List Hosts

```http
GET /api/v1/admin/hosts?page=1&size=10&status=all&search=<text>
```

`status` is `all`, `active`, or `banned` (default `all`). `search` matches
Host name or email case-insensitively. Results include only non-soft-deleted
Users with `role = host`. `banned` maps to the existing `is_active = false`
state; it does not add a stored status value.

Each item contains `id`, `full_name`, `email`, `created_at`, non-deleted
`event_count`, and `status`. No password hash, token, OAuth credential, reset
token, or other authentication secret is returned.

### Suspend a Host

```http
POST /api/v1/admin/hosts/{host_id}/suspend
Content-Type: application/json
```

Request:

```json
{
  "reason": "Required suspension reason"
}
```

The reason must be non-empty after trimming. The Backend rejects self-
suspension and unavailable, non-Host, or soft-deleted targets without
disclosing protected account details. On a valid active Host, the Backend
sets `is_active = false`, increments `session_revision`, and writes an
AuditLog record in the same transaction. Existing Events, Photos, and Guest
access are unchanged.

Success returns the Host ID, `status: "banned"`, and `is_active: false`.
Repeated suspension must not create a second transition or audit record; the
request returns a sanitized no-change conflict.

### Reactivate a Host

```http
POST /api/v1/admin/hosts/{host_id}/reactivate
```

Reactivation sets `is_active = true`, keeps `session_revision` unchanged, and
inserts an AuditLog record in the same transaction. The Host must sign in
again; tokens issued before suspension remain revoked.

Success returns the Host ID, `status: "active"`, and `is_active: true`.
Repeated reactivation returns a no-change conflict without an additional
AuditLog record. Admin accounts are not targets of these Host-only operations.

## Photo moderation

### List and inspect moderation photos

```http
GET /api/v1/admin/photos?status=pending&page=1&size=10
GET /api/v1/admin/photos/{photo_id}
```

The list defaults to `pending`; a status filter may select the existing
`pending`, `approved`, `rejected`, or `hidden` states so the Admin can locate
hidden items for restoration. Deleted Photos are excluded. Results include
only the Event and Photo data needed for moderation. Detail for a live Photo
may include its existing image and thumbnail URLs for authorized Admin
inspection; it does not return the Cloudinary `public_id`. No Photo metadata
or media URL is returned for a soft-deleted Photo.

### Moderate a Photo

```http
PATCH /api/v1/admin/photos/{photo_id}/moderation
Content-Type: application/json
```

Request action is one of `approve`, `reject`, `hide`, or `restore`:

```json
{
  "action": "approve"
}
```

The allowed current-state/action pairs are:

| Current status | Action | Result |
|---|---|---|
| `pending` | `approve` | `approved` |
| `pending` | `reject` | `rejected` |
| `pending`, `approved`, `rejected` | `hide` | `hidden`, saving the prior status |
| `hidden` | `restore` | Restore `status_before_hidden` |
| `hidden` | `approve` | `approved` explicitly |

All other pairs, including direct `rejected` to `pending` or `approved`, are
rejected without changing Photo status, visibility, notification state, or
audit history. A successful response contains the Photo ID, resulting status,
and update timestamp, not media/provider identifiers. A successful transition
and its Feature 008 outbox notification are committed together.

## Report review and resolution

### List current Reports

```http
GET /api/v1/admin/reports?status=pending&page=1&size=10
```

The status filter accepts the existing `pending`, `reviewed`, and `dismissed`
values. Each item includes Report ID, reporter display name, reason, status,
creation/resolution timestamps, and available Event/Photo review context.
When the linked Photo is soft-deleted, omit Photo metadata and media URLs but
keep the Report available for resolution. The API does not create Reports.

### Resolve or dismiss a Report

```http
POST /api/v1/admin/reports/{report_id}/resolve
Content-Type: application/json
```

Request:

```json
{
  "decision": "accept"
}
```

`decision` is `accept` or `dismiss`.

- `accept`: set Report status to `reviewed` and `resolved_at`; trigger the
  existing Feature 008 explicit Photo takedown if the Photo is not already
  soft-deleted. Existing cleanup/visibility outbox behavior remains in force.
- `dismiss`: set Report status to `dismissed` and `resolved_at`; do not change
  the linked Photo.
- If the Photo was already soft-deleted, `accept` marks the Report reviewed
  without repeating Photo deletion or returning deleted Photo metadata.
- A Report already in `reviewed` or `dismissed` is terminal; reject repeated
  resolution without another takedown or audit record.

The response contains the Report ID, resulting existing status, resolution
time, and a safe takedown/cleanup state where applicable. Atomic consistency
between Report, Photo, AuditLog, and outbox uses the constrained same-session
sequence in [plan.md](../plan.md): stage Report and AuditLog changes in the
request-scoped `AsyncSession`, then call the existing Feature 008
`photo_service.delete_photo()` with that same session and Admin principal as
the final database-mutating operation for a live Photo. Its existing commit
flushes those changes with the Photo takedown and cleanup/visibility outbox
rows. Do not pre-commit Report state, open a nested transaction, or replace the
Feature 008 deletion logic. Failures before commit must propagate for rollback;
commit failures are rolled back by the existing service. For an already
soft-deleted Photo, it performs no second takedown and normal request completion
commits the Report/AuditLog update. Feature 008 code and public behavior remain
unchanged. This sequencing requires the Feature 010 atomicity tests in the
plan; it is not an implementation result.

## Dashboard

### Overview

```http
GET /api/v1/admin/overview
```

Return:

```json
{
  "total_hosts": 0,
  "live_events": 0,
  "total_photos": 0,
  "pending_reports": 0
}
```

Counts are derived from current records: non-soft-deleted Hosts (active and
suspended), non-deleted Events with `status = active`, non-deleted Photos
across moderation statuses, and Reports with `status = pending`. Empty data is
represented by actual zero counts. Source failures return sanitized errors.

### Live Events monitor

```http
GET /api/v1/admin/events/live?page=1&size=10
```

Return a paginated list of non-deleted Events with `status = active`, including
only identifiers, title, status, time fields, and owning Host display
information needed to identify the live Event. Do not return credentials or
unrelated Photo data.

## Audit history boundary

This contract writes AuditLog records as part of confirmed state-changing
operations but intentionally defines no AuditLog query route. Immutability,
retention, and Admin-facing audit-history access remain Open Decisions in the
Feature 010 specification.
