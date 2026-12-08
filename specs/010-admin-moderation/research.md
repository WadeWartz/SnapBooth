# Phase 0 Research: Admin & Moderation

**Feature**: `010-admin-moderation`  
**Date**: 2026-12-08  
**Scope**: Backend planning only. No source, tests, migrations, or other
feature artifacts were changed.

## Repository findings

- The active pointer in `.specify/feature.json` names
  `specs/010-admin-moderation/`. `setup-plan.ps1` copied the plan template into
  that existing directory. The actual Git branch is `Backend`; the setup
  script's `BRANCH` value is the feature slug and did not switch Git branches.
- Only the root `AGENTS.md` exists. Root and Backend READMEs describe a FastAPI
  service with async SQLAlchemy, PostgreSQL, Alembic, Pydantic, Cloudinary, and
  the standard response envelope. No files were found under
  `docs/analysis_and_design/` or `docs/requirement/`; relevant coursework
  requirements are in PA2, PA3, and PA4 management documents.
- The Feature 010 quality checklist is
  `checklists/requirements.md`; there is no root `specs/010-admin-moderation/requirements.md`.
  Its closing Notes still name older clarification questions that the current
  spec has resolved. This planning task does not edit the checklist.
- `User` supports `role` (`host`/`admin`), `is_active`, `deleted_at`,
  timestamps, and a relationship to owned Events. Public registration creates
  Hosts; profile update fields do not include role.
- `get_current_user` reloads the current User and rejects deleted/inactive
  accounts. `require_admin` checks the persisted role. Existing access and
  refresh token claims contain a password-derived `rev`; no persistent
  suspension/session revision exists. Setting `is_active = false` alone
  therefore blocks tokens only while suspended; after reactivation the same
  password-derived revision would allow old tokens again.
- There is no Admin API router. Existing Admin capabilities are limited to
  `/api/v1/users/admin-check` and Admin-specific branches inside Asset/Event
  routes; all should remain unchanged. The versioned router aggregates
  `auth`, `users`, `events`, `photos`, `layouts`, and `assets`.
- `Photo` already has `pending`, `approved`, `rejected`, `hidden`,
  `status_before_hidden`, and `deleted_at`, with database constraints for
  allowed status and hidden-state invariants. Feature 008's contract assigns
  moderation changes to Feature 010 Admin workflows.
- The existing outbox exposes `enqueue_photo_status_notification`,
  `enqueue_cloudinary_cleanup`, and notification types for approved-photo,
  removal, and Event-unavailable work. Approved transitions emit
  `new_photo_approved`; an approved Photo leaving approved emits
  `photo_removed`.
- Feature 008's `photo_service.delete_photo(db, photo_id, user)` locks the
  Photo, validates the Event and actor, handles repeat deletion, sets
  `deleted_at`, adds Cloudinary cleanup and (for an approved Photo) removal
  notification rows to the supplied session, then calls `db.commit()`. On a
  commit `SQLAlchemyError`, it rolls back that same session and raises a
  sanitized HTTP error. The existing `/api/v1/photos/{photo_id}` DELETE route
  passes its request `db` session directly to this function.
- `get_db()` yields one request-scoped `AsyncSession` (`autoflush=False`),
  commits on normal completion, rolls back on propagated exceptions, and
  closes the session. `AsyncSession.commit()` flushes all pending objects in
  that session before committing its active transaction. The outbox producer
  functions add rows to the caller's session; the dispatcher claims committed
  work through its own session.
- Existing Feature 008 tests cover deletion authorization, idempotency, and
  exactly one cleanup/removal outbox row for repeated deletion. The outbox
  tests cover transactional enqueue and dispatch behavior. Repository search
  found no Report resolution service or AuditLog writer to reuse, so Feature
  010 must own the orchestration and its atomicity tests.
- `Report` already stores `photo_id`, `reporter_name`, `reason`, status
  (`pending`, `reviewed`, `dismissed`), `created_at`, and `resolved_at`.
  There is no report creation/read/resolution service, schema, or API. No new
  status or reporter identity is defined.
- `AuditLog` stores actor `user_id`, `action`, `target_type`, `target_id`,
  JSON `details`, optional client IP, and timestamp. The model was added in
  the initial migration; no audit writer, immutability enforcement, or
  Admin-facing audit query route exists. The spec leaves immutability and
  history retrieval unresolved, so this plan does not decide either.
- Admin account suspension is represented by `is_active`; current User
  soft-delete semantics are separate. Existing User-to-Event relationships
  must not be changed by suspension. The Feature 010 spec expressly excludes
  account deletion.
- Feature 008 allows Guests/Live Wall to see only approved, non-deleted
  Photos and the owning Host to see every non-deleted status. Feature 009
  downloads only approved, non-deleted Photos. Existing ZIP delivery
  revalidates the Event and every snapshotted Photo immediately before serving
  bytes, but a response already in flight cannot be recalled.
- The configured migration location is `src/backend/migrations/versions/`,
  with `004_event_album_gallery` as the current head; the parallel
  `src/backend/alembic/` tree is not configured.
- The ordinary backend test fixture uses in-memory SQLite. The repository's
  `test_photo_concurrency.py` demonstrates the guarded disposable PostgreSQL
  pattern using `SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL`.
- Existing API conventions use `/api/v1`, Pydantic schemas, a standard JSON
  envelope, sanitized HTTP exceptions, and paginated lists. Events use
  `page` (default 1), `size` (default 10, max 100), and deterministic ordering.
  `get_db` commits on normal completion and rolls back on an exception; most
  feature services therefore flush rather than commit.

## Project-document findings

- PA2 section 5.10 and NFR-SEC requirements call for Admin governance,
  Host suspension/activation, report takedown, role-based authorization, and
  persistent audit logging.
- PA3 UC12 describes Host search/status filters, a required suspension reason,
  `is_active = false`, incrementing `session_revision`, self-suspension
  denial, reported-photo takedown, dismissal, and platform overview counts.
  Its older hidden-photo flow assigns restore/approve to a Host; this conflicts
  with the clarified Feature 008 and Feature 010 Admin-only decision and is
  not followed.
- PA4 UC12 says a Report for an already-deleted Photo can be resolved without
  a 404 and names `Resolved` for the display state. The clarified Feature 010
  decision maps an accepted report to the existing persisted `reviewed`
  status plus `resolved_at`; no `resolved` status is added.
- The user-pasted request cites `specs/010-admin-moderation/requirements.md`,
  but the actual quality checklist is the nested file above. The only
  Feature 010 specification used as intent is `spec.md`; its current
  Clarifications section and Open Decision are preserved.

## Decisions

### D1. Reuse one centralized Admin dependency

**Decision**: Mount all new routes under a single `/api/v1/admin` router
protected with `require_admin`; mutation handlers receive the persisted Admin
principal from that same dependency for AuditLog attribution.

**Rationale**: `require_admin` already uses the verified current User role and
active-account checks. Central router protection prevents a route from
accidentally omitting the role guard and avoids hand-written role checks.

**Alternatives considered**:

- Check `role` separately in every endpoint: rejected because it duplicates
  authorization logic and risks inconsistent coverage.
- Trust the JWT role or frontend guard: rejected because the persisted role
  and Backend dependency are authoritative.

### D2. Persist a suspension-specific token revision

**Decision**: Add a persistent integer `User.session_revision`, default `0`.
Include it in new access/refresh tokens and compare it to the current User on
protected requests and refresh. On a committed Host suspension, increment it
once; reactivation leaves it unchanged.

**Rationale**: The existing `rev` claim is derived from `hashed_password`.
Suspension does not change that hash, so old credentials would work again
after reactivation. A separate account session revision meets the confirmed
permanent invalidation rule without changing the Host password or the existing
password-change revocation behavior. Missing claims on pre-feature tokens map
to `0`, so they remain compatible until a suspension increments the row.

**Alternatives considered**:

- Only check `is_active`: rejected because it is reversible and does not
  permanently revoke pre-suspension tokens.
- Change the Host password hash during suspension: rejected because it changes
  user credentials and prevents the Host from using the original password
  after reactivation.
- Add Redis or per-token persistence: rejected because no new infrastructure
  is needed for account-wide revocation.

### D3. Use current User/Photo/Report/AuditLog models

**Decision**: Reuse the existing domain entities and add typed Pydantic
projections. Add no new moderation status, Report status, reporter identity,
deletion entity, or audit-history entity.

**Rationale**: Existing fields already encode the confirmed account state,
moderation state, Report outcome, and administrative event data. The only
missing persistence needed for a confirmed behavior is the suspension session
revision.

### D4. Preserve confirmed Photo transitions and outbox semantics

**Decision**: Validate transitions under a Photo row lock, update the existing
status fields, and use Feature 008's outbox producer for approved-photo and
removal notifications in the same transaction.

**Rationale**: Feature 008 already defines the only Guest/Host/Live Wall
visibility rules. Reusing its outbox preserves notification timing and avoids
publishing non-approved content.

**Alternatives considered**:

- Add a separate Admin moderation status field: rejected because it would
  duplicate the existing Photo lifecycle.
- Emit Socket.IO directly from the Admin route: rejected because it bypasses
  the existing transactional outbox.

### D5. Coordinate accepted Report resolution in the existing request session

**Decision**: Accept maps to `reviewed` plus `resolved_at`; dismiss maps to
`dismissed` plus `resolved_at` without changing the Photo. For an accepted
Report whose Photo is not deleted, the Feature 010 service stages the Report
update and confirmed AuditLog row in the same request-scoped `AsyncSession`,
then calls the existing `photo_service.delete_photo()` with that exact
session and Admin principal as its final database-mutating operation. Its
existing `db.commit()` flushes and commits the Report, AuditLog, Photo
soft-delete, and Feature 008 outbox rows together. Do not commit the Report or
AuditLog first, open a nested `db.begin()`, or perform later database writes
after the call.

If `delete_photo()` raises before commit, the error must propagate so
`get_db()` rolls the request session back. If its commit raises a
`SQLAlchemyError`, the existing service explicitly rolls back that same
session. If the Photo is already soft-deleted, the existing service returns
without another takedown; the normal successful `get_db()` completion commits
the staged Report and AuditLog changes. The accepted path must not stage
unrelated writes in the request session. The Report service must not load a
stale Photo into the identity map before the existing deletion service obtains
its row lock and reads the Photo.

**Rationale**: The repository supplies a single request-scoped session to the
route, `get_db()` provides commit/rollback handling, and `delete_photo()`
already mutates Photo and outbox state through its supplied session. Explicit
same-session ordering places all accepted-path writes in one database
transaction; the request dependency's later normal-completion commit has no
additional state from this operation. This is a narrow orchestration
constraint, not an assumption that a nested transaction or an arbitrary call
to the service is atomic.

**Alternatives considered**:

| Strategy | Transaction and rollback | Feature 008 behavior/change | Duplication, outbox, and compatibility |
|---|---|---|---|
| A. Set `Photo.deleted_at` in Feature 010 and reuse only existing outbox producers | Could place Report, Photo, AuditLog, and outbox rows in one caller-managed transaction; rollback could cover them. | It could avoid Feature 008 edits only by bypassing that service; a non-duplicating lower-level mutation helper would require a protected Feature 008 change. | Bypassing the service duplicates its lock, Event/actor checks, idempotency, cleanup-state, and notification decisions. Outbox helpers are reusable, but this option is rejected. |
| B. Feature 010 same-session orchestration; invoke the existing deletion service last | Selected. One database transaction commits all staged Report/AuditLog changes together with Photo/outbox changes. Pre-commit errors propagate to request rollback; commit errors trigger the existing rollback. | No Feature 008 source, contract, test, or public-route change. Existing endpoint behavior remains intact. | No deletion logic is copied. Existing outbox rows are committed with Photo state and are visible to the dispatcher only after commit. Existing callers continue using the same function and signature. |
| C. Separate commits/sessions, savepoint around the existing service, or asynchronous compensation | Cannot guarantee one atomic Report/Photo/AuditLog database transaction; an earlier commit cannot be rolled back if the later action fails. A savepoint is not sufficient when the existing service commits the session. | Would either change Feature 008 commit behavior or leave its behavior untouched but split the Feature 010 operation. | A saga/compensation or new persistence mechanism has no repository precedent and introduces extra failure states/infrastructure. A two-commit workaround is rejected. |

**Validation gate**: Feature 010 must add tests proving the exact session
ordering, atomic success, rollback on failures before and during commit,
already-deleted Photo handling, duplicate/concurrent Reports, and that cleanup
and visibility work is enqueued once and only dispatched after commit. This
design is supported by the inspected source but has not yet been implemented
or integration-tested. If those tests show that the same-session commit
boundary cannot be relied on in the actual route, stop and request the minimum
Feature 008 scope exception to expose a transaction-aware deletion primitive;
do not ship a split transaction.

### D6. Derive dashboard values from current rows

**Decision**: Use set-based SQL counts and paginated Event/Report queries.
Interpret totals as non-soft-deleted Host/Photo records, active non-deleted
Events for the Live Events monitor, and persisted `pending` Report statuses
for pending Reports.

**Rationale**: These selectors follow existing soft-delete visibility and
state fields. Empty tables produce true zero/empty results; database failures
remain errors. No performance threshold or extra dashboard metric is added.

### D7. Record confirmed audit data only

**Decision**: Create AuditLog rows within each state-change transaction using
existing actor/action/target/details/IP/time fields. Do not add an audit
reader or claim immutable history.

**Rationale**: PA2 and FR-015 require persistent audit records; current model
supports their fields. The Feature 010 Open Decision explicitly leaves
immutability and Admin-facing history retrieval unresolved.

### D8. Follow existing API and migration conventions

**Decision**: Add the router under `/api/v1`, use typed schemas and the shared
response envelope, paginate with the established Events convention, and put
the session-revision migration after configured revision `004`.

**Rationale**: This reuses actual application conventions and avoids changing
historical migrations or the unconfigured legacy migration directory.

## Unresolved design boundaries

1. **Audit history governance**: Whether AuditLog records must be immutable
   and whether an Admin-facing history API is required remains open in
   `spec.md`. The plan includes neither feature.
2. **Report/photo transaction validation**: The same-session orchestration in
   D5 is the selected design and does not require changing Feature 008. It
   remains an implementation test gate, not a permission to split commits. If
   the required Feature 010 transaction tests fail, stop and seek approval for
   the smallest Feature 008 extraction needed.
3. **Report intake**: The current backend has no report creation route/service.
   The Feature 010 spec does not expand report intake, so this plan only
   processes existing Report rows.
