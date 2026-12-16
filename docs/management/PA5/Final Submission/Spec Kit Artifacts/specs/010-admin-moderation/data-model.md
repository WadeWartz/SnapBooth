# Data Model: Admin & Moderation

**Feature**: `010-admin-moderation`  
**Database**: Existing PostgreSQL 16 / SQLAlchemy async models  
**Persistence impact**: One proposed `User.session_revision` column. No new
domain entity or status field.

## Existing entities

### User

The existing `users` row remains the Host/Admin identity. Relevant current
fields are `id`, `email`, `full_name`, `role`, `is_active`, `deleted_at`,
`created_at`, and `updated_at`. The role check permits only `host` and `admin`.

| Field | Change | Feature 010 rule |
|---|---|---|
| `role` | None | Current persisted role is authoritative. Public registration creates Host accounts only. |
| `is_active` | None | Host suspension is `false`; reactivation is `true`. |
| `deleted_at` | None | Soft-deleted accounts cannot be listed as actionable Hosts or modified. Feature 010 does not delete accounts. |
| `session_revision` | Add non-null integer, server default `0` | Included in access and refresh JWTs and compared with current User state. Increment on a committed active-Host suspension; do not decrement on reactivation. |

No suspension reason column is needed: the required reason is stored in the
existing `AuditLog.details` JSON for the corresponding transition.

### Event

No Event fields or relationships change. Existing `host_id`, `status`,
`deleted_at`, and `created_at` support Host event counts and the Live Events
monitor. Suspension does not change Events or their Guest visibility.

### Photo

No Photo fields or constraints change. Existing fields include `event_id`,
`status`, `status_before_hidden`, `deleted_at`, image URLs, `public_id`, and
timestamps.

| Current state | Admin action | Result |
|---|---|---|
| `pending` | approve | `approved`; clear `status_before_hidden`; enqueue approved-photo notification |
| `pending` | reject | `rejected`; clear `status_before_hidden` |
| `pending` | hide | `hidden`; store `pending` in `status_before_hidden` |
| `approved` | hide | `hidden`; store `approved`; enqueue removal notification |
| `rejected` | hide | `hidden`; store `rejected` |
| `hidden` | restore | Restore the saved prior state and clear `status_before_hidden` |
| `hidden` | explicitly approve | `approved`; clear `status_before_hidden`; enqueue approved-photo notification |
| `rejected` | direct transition to `pending` or `approved` | Reject; leave state and visibility unchanged |
| Any non-deleted moderation state | accepted Report takedown | Preserve moderation state; set `deleted_at`; use Feature 008 cleanup and visibility behavior |

All moderation mutations re-check the current state under a row lock. Repeating
a state transition that is not supported does not create a duplicate AuditLog
or notification. Soft deletion is independent of status; it is not represented
by an additional moderation state.

### Report

Reuse `reports` with existing `id`, `photo_id`, `reporter_name`, `reason`,
`status`, `created_at`, and `resolved_at`.

- Allowed persisted statuses remain `pending`, `reviewed`, and `dismissed`.
- Accepted report: set `reviewed` and `resolved_at`; perform the established
  Feature 008 Photo takedown once.
- Dismissed report: set `dismissed` and `resolved_at`; leave the Photo
  unchanged.
- If the Photo is already soft-deleted, resolve the Report without repeating
  the deletion/outbox work or returning Photo metadata/media URLs.
- Reports do not identify a persistent reporter account. Do not add one.
- There is no report intake API in the inspected backend; creation/intake is
  outside the Feature 010 specification.

Multiple Reports may reference the same Photo. The Feature 010 resolver locks
and validates its Report; the existing deletion service then obtains the Photo
row lock. Subsequent Report resolutions observe the Photo's current deletion
state and do not duplicate takedown work. The resolver stages the confirmed
Report/AuditLog changes in the request-scoped `AsyncSession` and passes that
same session to the deletion service. It must not load a potentially stale
Photo into the session before that service obtains its Photo row lock.

### AuditLog

Reuse existing `audit_logs` fields:

| Field | Feature 010 use |
|---|---|
| `user_id` | Acting Admin |
| `action` | Committed administrative operation |
| `target_type`, `target_id` | User, Photo, or Report target |
| `details` | Supplied suspension reason and relevant before/after state |
| `ip_address` | Client IP when available |
| `created_at` | Database-generated action timestamp |

Insert the audit row in the same transaction as the state change. Never store
passwords, tokens, credentials, or unnecessary image content. Immutability and
Admin-facing audit-history retrieval are unresolved in `spec.md`; this model
does not itself establish either guarantee.

## API projections (not persisted entities)

- **HostListItem**: user ID, name, email, join date, count of non-deleted
  Events, and `active`/`banned` status. No password, OAuth secret, token, or
  reset-token values.
- **AdminPhotoItem**: Photo ID, Event context, status, saved hidden state,
  creation time, and live image/thumbnail URLs needed for authorized
  moderation review. If soft-deleted, omit Photo metadata and media URLs.
- **AdminReportItem**: Report ID, reporter display name, reason, stored status,
  creation/resolution timestamps, and available live Photo/Event context.
  For a deleted Photo, expose no Photo metadata or media URL.
- **AdminOverview**: total non-deleted Hosts, active non-deleted Events,
  non-deleted Photos across statuses, and Reports with `status = pending`.

All projections are validated with Pydantic schemas before serialization.

## Relationships

```text
User (Host) 1 ─── * Event
Event 1 ─── * Photo
Photo 1 ─── * Report
User (Admin) 1 ─── * AuditLog
```

Existing foreign keys and soft-delete behavior remain unchanged. User
suspension does not trigger `ON DELETE` behavior. Physical User, Event, Photo,
or Report deletion is not introduced.

## Migration

Add one Alembic revision after `004_event_album_gallery` under
`src/backend/migrations/versions/`:

- Add `users.session_revision INTEGER NOT NULL DEFAULT 0`.
- Keep existing role, active, and soft-delete constraints unchanged.
- Do not modify historical migration files or the unconfigured
  `src/backend/alembic/` directory.
- No migration is needed for Report outcomes, Photo statuses, AuditLog fields,
  or suspension reasons.

The current `reports` table has an index on `photo_id` but not `status`; the
current model also has indexes for Event status/deletion and Photo
Event/status/creation time. Validate report-queue query plans before proposing
additional indexes; no speculative index is part of this design.

## Transaction boundaries and validation gate

1. **Host suspension/reactivation**: Lock the Host row, validate current
   state/role, update `is_active` and (for suspension) `session_revision`,
   add the AuditLog record, then commit through the request session. A
   rollback leaves both account and audit unchanged.
2. **Photo moderation**: Lock the Photo row, validate current transition,
   update moderation fields, enqueue the Feature 008 visibility notification,
   add AuditLog, and commit all together.
3. **Report dismissal**: Lock the Photo and Report in a consistent order,
   validate pending state, set `dismissed`/`resolved_at`, add AuditLog, and
   commit without changing Photo.
4. **Accepted report**: For a non-deleted Photo, validate and stage the Report
   as `reviewed` with `resolved_at`, stage the confirmed AuditLog row, then
   call the existing `photo_service.delete_photo()` with the same request
   `AsyncSession` and Admin principal as the final database-mutating operation.
   The existing service's `db.commit()` flushes and commits those staged
   changes together with `Photo.deleted_at` and its cleanup/visibility outbox
   rows. Do not issue an earlier commit, open a nested `db.begin()`, stage
   unrelated writes in that session, or perform later database writes after
   the deletion call. If an exception occurs before commit, propagate it so
   `get_db()` rolls the session back; the existing deletion service also
   rolls back the same session if its commit raises `SQLAlchemyError`.
   If the Photo is already soft-deleted, the existing service returns without
   a second takedown and the normal successful `get_db()` completion commits
   the Report/AuditLog changes. Feature 010 must test both paths, including
   rollback and concurrent Reports. Do not duplicate deletion logic or split
   the operation into two commits.
5. **Dashboard reads**: Use read-only SQL aggregates and paginated queries;
   never materialize full account/Event/Photo/Report tables in Python.
