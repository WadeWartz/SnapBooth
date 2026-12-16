# Implementation Plan: Admin & Moderation

**Git branch**: `Backend` (Spec Kit feature: `010-admin-moderation`)  
**Date**: 2026-12-08  
**Spec**: [spec.md](./spec.md)

**Input**: Existing Feature 010 specification and five recorded clarification
decisions.

## Summary

Add a versioned, Admin-only Backend API for Host account listing and
suspension/reactivation, Photo moderation and report resolution, and the
overview data required by the administrative dashboard. Reuse the current
`User`, `Event`, `Photo`, `Report`, and `AuditLog` models, the persisted-role
`require_admin` dependency, the Feature 008 photo visibility rules and outbox,
and Feature 009's existing eligibility checks. No Admin frontend or changes to
Feature 008/009 contracts are included.

One database change is required: persist an account session revision so
suspending and later reactivating a Host cannot make credentials issued before
suspension valid again. Photo, Report, and AuditLog models already contain the
fields required by the confirmed states and audit records. Accepted Report
resolution will use a constrained same-session sequence: stage Report and
AuditLog changes in the request-scoped `AsyncSession`, then invoke the existing
Feature 008 deletion service as the final database-mutating operation. Its
existing commit flushes those changes with the Photo and outbox changes in one
transaction. This design does not modify Feature 008, duplicate deletion
logic, or commit Report state separately; focused Feature 010 tests are a
required validation gate.

## Technical Context

**Language/Version**: Python 3.10+  
**Primary Dependencies**: FastAPI, SQLAlchemy 2 async, Pydantic v2, Alembic,
PostgreSQL 16, existing Socket.IO outbox dispatcher  
**Storage**: PostgreSQL for account, Event, Photo, Report, AuditLog, and
outbox records; Cloudinary remains the existing image store  
**Testing**: `pytest`, `pytest-asyncio`, `httpx`; SQLite in-memory fixtures for
ordinary tests and a disposable PostgreSQL database for row-lock/concurrency
tests  
**Target Platform**: Existing FastAPI ASGI service and `/api/v1` router  
**Project Type**: Backend REST API service  
**Performance Goals**: No Feature 010 latency or throughput threshold is
specified. Use pagination and set-based queries; validate query plans and
measure before proposing numeric performance targets.  
**Constraints**: Zero local media storage; use existing async SQLAlchemy,
standard response envelopes, sanitized errors, current Admin identity, and
Feature 008/009 eligibility. Do not add a queue, dependency, or audit-history
API.  
**Scale/Scope**: Platform-wide Admin views over Host, Event, Photo, and Report
records; no record-volume or concurrent-Admin target is documented.

## Constitution Check

*GATE: evaluated before research and after design.*

| Principle | Result | Design evidence |
|---|---|---|
| Security and secrets governance | PASS | Reuse current JWT validation and persisted-role `require_admin`; no secrets are introduced or returned. |
| Zero local file storage | PASS | No photo bytes, report attachment, or audit payload is written to local disk. |
| Frictionless Guest experience | PASS | Guest identity and Guest routes are unchanged; Guests cannot access Admin APIs. |
| Real-time Live interaction | PASS | Reuse the existing Feature 008 outbox notification hooks for approved-photo and removal visibility changes; do not send Admin-only data to Event rooms. |
| Purposeful AI | PASS | No AI capability or dependency is added. |
| Specification-driven development | PASS | Planning artifacts trace to the existing Feature 010 spec; no tasks or implementation are created. |
| Backend architecture and async execution | PASS | FastAPI, Pydantic, async SQLAlchemy, and the configured Alembic migration tree are reused. |
| Response/error conventions | PASS | JSON endpoints use the existing `{success, data, message}` envelope and sanitized exception handlers. |
| Database transaction integrity | PASS WITH TEST GATE | Accepted Report resolution stages Report and AuditLog changes in the same request session and uses the existing Feature 008 deletion service's commit to commit Photo and outbox state in that same database transaction. Feature 010 must test this exact ordering and rollback behavior; no Feature 008 change or split-transaction workaround is proposed. |
| Audit governance | PASS WITH OPEN DECISIONS | Create the confirmed AuditLog records. Do not design immutability guarantees or an audit-history read API until the spec's Open Decision is resolved. |

No constitutional violation is proposed. Accepted-Report atomicity depends on
the explicit same-session ordering and Feature 010 validation described below,
not on weakening the confirmed report-resolution behavior.

## Project Structure

### Documentation (this feature)

```text
specs/010-admin-moderation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── admin-api.md
└── checklists/
    └── requirements.md
```

The existing quality checklist remains unchanged. This planning phase does not
create `tasks.md`.

### Backend integration points (future implementation only)

```text
src/backend/
├── app/
│   ├── api/v1/
│   │   ├── router.py                 # Register a new Admin router
│   │   └── admin.py                  # Proposed Admin-only transport layer
│   ├── core/
│   │   └── deps.py                   # Reuse require_admin; validate persisted session revision
│   ├── models/
│   │   ├── user.py                   # Persist account session revision
│   │   └── moderation.py             # Reuse Report and AuditLog without new status fields
│   ├── schemas/
│   │   └── admin.py                  # Pydantic request/response projections
│   ├── services/
│   │   ├── admin_account_service.py  # Host listing and lifecycle changes
│   │   ├── admin_moderation_service.py # Photo transitions, reports, audit
│   │   ├── admin_dashboard_service.py  # Aggregates and Live Events monitor
│   │   └── photo_outbox_service.py   # Existing Feature 008 producer, reused unchanged
├── migrations/versions/
│   └── 005_admin_session_revision.py # Proposed next migration after 004
└── tests/
    ├── contract/
    │   └── test_admin_api.py
    └── integration/
        ├── test_admin_accounts.py
        ├── test_admin_moderation.py
        ├── test_admin_reports.py
        └── test_admin_concurrency.py  # Disposable PostgreSQL only
```

These are planning touch-points, not files changed by this command. The
existing Feature 008 `photo_service.delete_photo()` is invoked unchanged as
the accepted-Report commit boundary; `photo_service.py` is not a Feature 010
edit target. The actual migration root is
`src/backend/migrations/versions/`, selected by `src/backend/alembic.ini`; the
separate `src/backend/alembic/` directory is not the configured migration path.

**Structure Decision**: Add a versioned Admin router and feature-focused
services/schemas under the existing backend. Keep route handlers thin, reuse
existing models and outbox producers, and do not modify Frontend or Feature 008
and Feature 009 contracts.

## Architecture

### 1. Authentication and Admin authorization

- Every new route is mounted under `/api/v1/admin` and protected by the
  existing `require_admin` dependency at the router boundary. Mutation routes
  also receive the returned persisted `User` as the audit actor.
- `get_current_user` authenticates the Bearer access token, reloads the User,
  rejects deleted/inactive accounts, and compares the existing password-derived
  token revision. `require_admin` then checks the current database role equals
  `admin`; the JWT role claim and request fields never grant the role.
- Missing, malformed, invalid, or expired credentials retain the existing
  `401` behavior. Guests and authenticated Hosts receive `403`; inactive
  Admins are denied by the existing active-account check. Soft-deleted accounts
  are denied as unavailable.
- Public registration hardcodes `host`; profile schemas do not accept `role`.
  Admin promotion/provisioning remains trusted seeding/operations, not a
  Feature 010 route.
- Do not add duplicated role checks to each service or rely on hiding UI
  controls. The Admin router's dependency is the consistent authorization
  boundary for all endpoints.

### 2. Host account administration

- List only persistent, non-soft-deleted `host` rows. Map the documented
  `All`, `Active`, and `Banned` filters to no status predicate, `is_active =
  true`, and `is_active = false`, respectively.
- Use the existing Event-list pagination convention (`page` 1-based, default
  1; `size` default 10, maximum 100), deterministic `created_at DESC, id DESC`
  ordering, and case-insensitive name/email search. Return name, email,
  creation date, non-deleted Event count, and `active`/`banned` status only.
  Never serialize password hashes, token claims, reset tokens, or provider
  credentials.
- Suspend only an eligible Host. Reject self-suspension and Admin/non-Host,
  missing, or soft-deleted targets without partial mutation; use a
  non-disclosing `404` for unavailable/unsupported targets and `403` for
  self-suspension.
- In one transaction, set `is_active = false`, increment the new persistent
  `session_revision`, and insert an AuditLog with actor, action, target,
  timestamp, available client IP, and supplied reason in `details`.
- Reactivation sets `is_active = true` but does not decrement or reset
  `session_revision`; the Host must authenticate again. Repeating an action
  that would not change state must not create another audit record or claim a
  new transition.
- Suspension does not update Event or Photo rows and does not change Guest
  Event eligibility. Guest access remains governed by existing Event state
  and Feature 008 rules.
- Admin-account suspension/reactivation and account deletion are not in scope.
  No User/Event/Photo/Report history is physically deleted.

The current token revision is derived from `hashed_password`; changing only
`is_active` permits a pre-suspension token to validate again after reactivation.
Add a non-null integer `User.session_revision` with server default `0`. Include
that value in access and refresh tokens and compare it with the current row on
every protected request and refresh. Treat a missing claim on an existing token
as revision `0`; increment exactly when an active Host is suspended. This keeps
existing tokens usable until a suspension occurs, then permanently invalidates
all tokens issued before it without changing the Host's password. The existing
password-derived revision remains responsible for password-change invalidation.

### 3. Photo moderation and visibility

Use the existing `Photo.status`, `status_before_hidden`, and `deleted_at`;
do not add a second moderation field or new state. Allowed transitions are
specified in [data-model.md](./data-model.md) and summarized here:

- `pending` may become `approved`, `rejected`, or `hidden`.
- `approved` and `rejected` may become `hidden`, recording their previous
  status.
- `hidden` may be restored to its saved status or explicitly approved.
- A rejected photo cannot move directly to `pending` or `approved`.
- Soft deletion remains distinct from moderation. Report acceptance uses
  Feature 008's explicit photo deletion behavior, not a new `deleted`
  moderation status.

The Admin service locks the Photo row, reloads current state, validates the
transition, updates `status` and `status_before_hidden`, and inserts the
existing outbox notification in the same transaction. Use
`enqueue_photo_status_notification`: approval produces
`new_photo_approved`; leaving `approved` for a non-approved status produces
`photo_removed`. A no-op or rejected transition writes neither state nor
notification and does not create a duplicate audit event.

Guests and the Live Wall continue to receive approved, non-deleted photos only;
the owning Host continues to see all non-deleted statuses. Restoring/approving a
hidden photo that becomes approved uses the existing Feature 008 update
notification. Pending, rejected, hidden, and soft-deleted photos remain
ineligible for Feature 009 downloads. Feature 009 currently validates every
snapshotted Photo immediately before file delivery and invalidates a ready
archive if any Photo is no longer approved/non-deleted. A moderation change
cannot recall bytes already sent by an in-flight response; this pre-existing
cross-feature race is recorded as a release/coordination limitation, not
addressed by modifying Feature 009.

For concurrent changes, use a database row lock on the Photo and re-check
`status` and `deleted_at` after acquiring it. This serializes Admin moderation,
report takedown, and the current Feature 008 `delete_photo` path, which already
locks the Photo row. A transaction conflict or newly invalid state returns a
sanitized conflict and leaves the newer state intact.

### 4. Report review and resolution

- Reuse the current `Report` relationship and its existing
  `pending`/`reviewed`/`dismissed` constraint and `resolved_at`. No report
  creation route, status, reporter identity field, or replacement model is
  planned; report intake is explicitly outside this specification.
- The Admin queue reads existing Reports with their Photo/Event context. For a
  soft-deleted Photo, return the Report fields needed to decide the record but
  omit deleted Photo metadata and media URLs.
- An accepted report uses the existing explicit Photo takedown; the Report
  becomes `reviewed` and receives `resolved_at`. A dismissed report becomes
  `dismissed` and receives `resolved_at` without changing the Photo. If the
  Photo was already soft-deleted, resolving the report does not repeat cleanup
  or return deleted Photo metadata.
- A Report already in `reviewed` or `dismissed` is terminal; reject duplicate
  resolution without another deletion or audit entry. Multiple pending
  Reports may refer to one Photo; locking the Photo serializes acceptance, so
  only the first accepted report performs the takedown and subsequent
  resolution observes the existing deletion.
- For an accepted Report with a live Photo, first lock and validate the Report,
  then stage `reviewed`/`resolved_at` and the confirmed AuditLog row in the
  endpoint's request-scoped `AsyncSession`. Do not load the Photo before the
  deletion service; let `photo_service.delete_photo()` obtain its existing
  Photo row lock and current state. Pass it the same session and Admin
  principal, and make it the final database-mutating operation in this
  workflow. Its existing `db.commit()` flushes all pending Report, AuditLog,
  Photo, and outbox changes in one database transaction. Do not call
  `db.commit()` first, wrap this in a nested `db.begin()`, stage unrelated
  writes in that session, or perform further database writes after the deletion
  call.
- If an error occurs before commit, propagate it so `get_db()` rolls back the
  request session. The existing deletion service explicitly rolls back that
  same session if its commit raises `SQLAlchemyError`. For an already-deleted
  Photo, the service returns without another takedown and the normal successful
  `get_db()` completion commits the Report and AuditLog together. For a live
  Photo, the request dependency's later completion commit has no additional
  state from this operation.
- The existing cleanup and visibility outbox producers add rows to the same
  session; the dispatcher processes only committed rows through its separate
  session. The Feature 008 service, route, behavior, tests, and contract remain
  unchanged. This sequence is not a general claim that `delete_photo()` is
  composable: Feature 010 must keep the session write set scoped to this
  operation and prove atomic success, rollback, already-deleted, and concurrent
  cases in its own tests.

### 5. AuditLog

Write one AuditLog in the same DB transaction as every committed administrative
state change. Use existing `user_id`, `action`, `target_type`, `target_id`,
`details`, `ip_address`, and `created_at` fields. Include before/after state and
a supplied suspension reason where applicable; never include passwords,
tokens, credentials, or unnecessary media content. Audit-write failure aborts
the associated mutation.

No audit immutability guarantee and no Admin-facing audit-history retrieval
endpoint are included: both remain explicit Open Decisions in `spec.md`.
Existing AuditLog storage is not itself proof of append-only enforcement, and
the feature must not claim it is immutable.

### 6. Dashboard data

- `GET /api/v1/admin/overview` returns total non-deleted Hosts (active and
  suspended), live non-deleted Events (`status = active`), non-deleted Photos
  across moderation statuses, and Reports whose stored status is `pending`.
- `GET /api/v1/admin/events/live` returns a paginated monitor of non-deleted
  active Events with the identifiers and descriptive fields needed to identify
  the Event and its Host. Do not return secrets or unrelated Photo data.
- `GET /api/v1/admin/reports` is the dashboard's reported-content queue;
  photo/Event context is included only when the Photo is not deleted.
- Compute aggregates in SQL rather than loading full tables. Use existing
  indexes where available: `events(status, deleted_at)`, `photos(event_id,
  status, created_at)`, `reports(photo_id)`, and existing User email/deletion
  indexes. The report queue filters on status without a dedicated status index;
  measure query plans before proposing an additional index.
- An empty result is a valid zero/empty response. A database failure is a
  sanitized service error, never a fabricated successful count.

The status/count interpretation above follows the existing soft-delete and
status fields. No additional dashboard metric or latency target is introduced.

## API and Response Design

All proposed routes, request/response fields, role requirements, and errors are
specified in [contracts/admin-api.md](./contracts/admin-api.md). The route
prefix follows existing `/api/v1` conventions and is registered through
`app/api/v1/router.py`. Every route is Admin-only. New JSON success and error
responses use the existing envelope; no direct model serialization is allowed.

New Pydantic schemas validate filters, action values, and responses. Services
return typed data/projections and do not expose ORM objects, hashed passwords,
token data, Cloudinary `public_id`, or raw exception details.

## Security, Failure Handling, and Transactions

- Keep the distinction explicit: authentication resolves the current active
  User; authorization checks the persisted `admin` role through
  `require_admin`.
- Cross-Event isolation is preserved for Guest/Host APIs. Admin endpoints are
  intentionally platform-wide, but each returned Photo/Report is joined to
  its actual Event and no caller-supplied Event/Host identifier grants
  additional authority.
- Missing/invalid/expired tokens return `401`; Host/Guest/inactive Admin
  attempts return the existing `403` behavior; unavailable targets use
  non-disclosing `404`; invalid transitions, terminal report changes, and
  state conflicts use sanitized `409`; request validation uses `422`; DB
  failures use the common sanitized `500`.
- `get_db` commits on normal completion and rolls back on exceptions. Admin
  services use the request session for state and AuditLog writes. The accepted
  Report flow has the explicit same-session ordering above so the existing
  Feature 008 deletion commit includes Report, Photo, AuditLog, and outbox
  state in one database transaction; it must not use split transactions or a
  nested-transaction workaround.
- Use row locks for Photo/Report state changes and re-check current persisted
  state after the lock. Audit records are inserted only when a state transition
  commits. Do not mutate report or photo state if validation or audit writing
  fails.
- Feature 008 exposes Cloudinary URLs for existing media. Admin review may
  return the existing image/thumbnail URLs only to an authorized Admin when
  needed to inspect a live Photo; this does not make the underlying Cloudinary
  URL private or revoke previously copied URLs. Changing Cloudinary access
  policy is outside this feature.

## Testing Strategy

Planning does not create or execute tests. Implementation should cover:

- **RBAC/contract**: Every Admin route with missing, malformed, expired,
  Guest, Host, active Admin, inactive Admin, soft-deleted Admin, and stale-role
  credentials; verify current persisted role is authoritative and responses
  use the standard envelope.
- **Account administration**: host-only listing, search and status filters,
  stable pagination, Event counts, secret-field exclusion, suspension reason
  audit, self-suspension, deleted/non-Host/missing targets, repeated actions,
  session revision invalidation across reactivation, and unchanged Event/Photo
  rows plus Guest access after suspension.
- **Photo transitions**: each allowed and denied transition, `status_before_hidden`
  save/restore/clear behavior, explicit hidden approval, rejected direct
  reconsideration denial, deleted-photo handling, Guest/Host visibility,
  Feature 008 outbox records, and Feature 009 individual/archive eligibility
  after each committed state change.
- **Reports**: Admin queue and cross-Event contexts, accepted/dismissed status
  and `resolved_at`, already-deleted Photo resolution without metadata or
  repeated outbox work, terminal duplicate resolution, multiple Reports for
  one Photo, and rollback when AuditLog or report/photo persistence fails.
  Specifically assert that the accepted-Report orchestration stages Report
  and AuditLog in the request session before calling `delete_photo()`, that
  successful deletion commits all state and outbox rows together, that a
  pre-commit/commit failure leaves none of those changes persisted, and that
  outbox processing cannot observe uncommitted rows.
- **Concurrency**: Two Admins changing one Photo, report acceptance racing
  with deletion/moderation, and multiple Reports referring to the same Photo.
  Use the existing disposable-PostgreSQL testing pattern; the default
  in-memory SQLite fixture does not establish PostgreSQL row-lock behavior.
- **Dashboard**: Exact aggregate and monitor results for active, suspended,
  soft-deleted, and empty records; verify errors do not return success-shaped
  defaults.
- **Audit**: Test only confirmed record fields and transactional creation.
  Do not add tests asserting immutable history or an audit query endpoint
  until the Open Decision is resolved.

## Release Dependencies and Open Decisions

1. **Confirmed spec Open Decision**: AuditLog immutability and Admin-facing
   audit-history retrieval remain unresolved. The plan creates current
   administrative audit records only; it cannot finalize retention,
   immutability, or read-access behavior.
2. **Accepted-Report transaction test gate**: D5 uses a same-session sequence
   supported by the current `get_db()`, `delete_photo()`, and outbox code and
   requires no Feature 008 change. It remains unimplemented and must be
   verified by Feature 010 success, rollback, already-deleted, and concurrency
   tests. If the exact sequence fails those tests, stop and request the
   smallest Feature 008 scope exception for a transaction-aware deletion
   primitive; do not ship a two-commit workaround.
3. **Active-download race**: Feature 009 validates eligibility immediately
   before sending an archive but cannot recall bytes already in flight. Any
   stricter guarantee requires separate cross-feature coordination; this plan
   does not alter Feature 009.
4. **Report intake**: The current backend has no report creation API/service.
   Feature 010's clarified spec does not expand report intake, so this plan
   operates on existing Report records only.

## Post-design Constitution Check

All planned design choices retain the existing backend stack, persisted-role
RBAC, Pydantic response validation, async database access, versioned migrations,
Cloudinary-only media storage, and the shared Event outbox. The only required
database addition is a session-revision field on `User`. Audit policy decisions
remain open. The same-session Report/Photo transaction sequence is a documented
design decision, not yet implemented or validated by Feature 010 tests.
**Gate: PASS WITH TEST GATE.**

## Complexity Tracking

No constitutional exception, Feature 008 source change, duplicate deletion
logic, or new infrastructure is proposed. The persistent session revision is
the smallest durable state needed to meet confirmed token revocation behavior.
Accepted-Report atomicity depends on the explicit same-session ordering and
Feature 010 tests described above.
