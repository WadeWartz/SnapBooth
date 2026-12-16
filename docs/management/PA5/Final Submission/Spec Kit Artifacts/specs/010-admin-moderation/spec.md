# Feature Specification: Admin & Moderation

**Feature Branch**: `[010-admin-moderation]`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Create the Backend specification for Feature 010 – Admin & Moderation, covering Admin authorization, Host account governance, photo moderation, and the data capabilities required by the Admin dashboard."

## Feature Overview

Feature 010 defines Backend capabilities for platform administrators to govern
Host accounts, review and moderate Event photos, act on reported content, and
retrieve the information needed by the Admin dashboard. It reuses the existing
account, Event, Photo, Report, and AuditLog concepts. It does not define an
administrative frontend or change Feature 008's album and notification rules.

## Clarifications

### Session 2026-12-08

- Q: Should Feature 010 allow Admins to delete Host accounts, or limit account governance to suspension and reactivation? → A: Host suspension/reactivation only; Feature 010 adds no account-deletion operation.
- Q: What should suspending a Host do to that Host’s active Events and previously issued login tokens? → A: Block Host authentication and protected access, permanently revoke pre-suspension tokens, and leave Event status and existing photos unchanged so Guests retain the access already allowed by Event rules.
- Q: What should happen when a hidden photo is restored: who may restore it, and which status should it return to? → A: Only an Admin may restore; normal restore returns the saved prior status, and an Admin may explicitly approve a hidden photo.
- Q: May an Admin reconsider a rejected photo later, and if so, what status should it move to before a new decision? → A: No direct transition from `rejected`; retain the existing status rules, including the separately approved hidden-photo path.
- Q: How should resolving an Admin report update both the Report and its linked Photo? → A: An accepted report triggers the established photo takedown and sets the Report to `reviewed` with `resolved_at`; an invalid report is `dismissed` with `resolved_at`; a report for an already-deleted photo can be marked `reviewed` without another takedown.

## Confirmed Project Rules

- An Admin is an authenticated, active platform account with the `admin` role.
  Admin accounts are provisioned through trusted administration or seeding, not
  public Host registration.
- Host suspension is a reversible account lock: the Host is made inactive,
  authentication and protected requests are denied, and reactivation restores
  the account.
- The project defines soft deletion for persistent Users. Physical deletion is
  not an assumed account-administration behavior.
- Photos may have `pending`, `approved`, `rejected`, or reversible `hidden`
  moderation states. Feature 008 reserves moderation decisions to Admins.
- Guests and the Live Wall see only approved, non-deleted photos. The owning
  Host can view every non-deleted status. Hiding a photo does not soft-delete
  it; restoring a hidden photo returns it to its prior moderation state.
- Administrative actions require role-based authorization. Existing project
  requirements call for persistent audit records of governance actions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Access Protected Admin Capabilities (Priority: P1)

As a platform Admin, I need to use governance capabilities reserved for Admins
so that Host accounts, Events, and community content are protected from
unauthorized changes.

**Why this priority**: Every account or moderation action depends on reliable
Admin authorization; a role-check failure could expose platform-wide controls.

**Independent Test**: Call each administrative capability using an active
Admin, a Host, a Guest, an unauthenticated caller, and an inactive or
soft-deleted account; verify only the active Admin is authorized.

**Acceptance Scenarios**:

1. **Given** a valid credential for an active account whose current role is
   `admin`, **When** the account requests an administrative operation, **Then**
   the operation is authorized subject to its target-state rules.
2. **Given** a Host or Guest credential, **When** the caller requests any
   administrative operation, **Then** the Backend denies access and returns no
   protected account, report, or photo data.
3. **Given** a missing, invalid, expired, inactive, or soft-deleted account
   credential, **When** the caller requests an administrative operation,
   **Then** the Backend denies access using the existing authentication error
   behavior.
4. **Given** a credential whose role claim does not match the account's
   current persisted role, **When** it is used for an Admin operation,
   **Then** the Backend authorizes using the current account role and does not
   grant Admin privileges based on caller-supplied role data.
5. **Given** a denied administrative request, **When** the Backend returns an
   error, **Then** the response uses the project's standard error behavior and
   does not expose credentials, private media locations, database details, or
   server paths.

---

### User Story 2 - Govern Host Account Access (Priority: P1)

As a platform Admin, I need to find Host accounts and suspend or reactivate
them when required so that abusive or compromised accounts can be managed
without exposing account controls to Hosts or Guests.

**Why this priority**: Account suspension and restoration are the confirmed
account-governance actions in the existing Admin use case.

**Independent Test**: As an Admin, search and filter Host accounts, suspend a
Host, verify that existing authentication paths deny that account, then
reactivate it and verify access can be regained through authentication.

**Acceptance Scenarios**:

1. **Given** an authorized Admin, **When** they list Host accounts, **Then**
   the Backend returns paginated Host records with the supported management
   information: name, email, join date, Event count, and account status.
2. **Given** an authorized Admin, **When** they filter accounts by All,
   Active, or Banned, or search by name or email, **Then** the results include
   only matching Host accounts and do not expose password hashes, tokens, or
   other authentication secrets.
3. **Given** an authorized Admin and an eligible Host account, **When** the
   Admin suspends the account with the required suspension reason, **Then**
   subsequent login, token refresh, and protected requests for that Host are
   denied and previously issued credentials remain invalid after reactivation.
   The suspension does not change the Host's Event statuses or Photo records;
   Guests retain access permitted by those Event states.
4. **Given** an authorized Admin and a suspended Host account, **When** the
   Admin reactivates it, **Then** the account becomes active and the Host must
   authenticate again before accessing protected capabilities.
5. **Given** an Admin attempting to suspend their own account, **When** the
   action is submitted, **Then** the Backend rejects it and leaves the account
   unchanged.
6. **Given** a missing, soft-deleted, already unavailable, or non-Host target,
   **When** the Admin attempts a lifecycle action, **Then** the Backend does
   not disclose protected account details or apply an unintended change.
7. **Given** a committed suspension or reactivation, **When** the action
   completes, **Then** an audit record identifies the acting Admin, action,
   target, and time, and includes the supplied reason without authentication
   secrets.

---

### User Story 3 - Review and Moderate Event Photos (Priority: P1)

As a platform Admin, I need to review pending and reported Event photos and
make authorized moderation decisions so that violating content is removed
from Guest-visible galleries while Event and moderation history remain
consistent.

**Why this priority**: Moderation protects Guests and Hosts across all Events
and is explicitly assigned to Feature 010 by Feature 008.

**Independent Test**: Create photos in each supported moderation state across
multiple Events, review them as an Admin, perform valid moderation actions,
and verify Event-scoped Host, Guest, and Live Wall visibility after each
committed change.

**Acceptance Scenarios**:

1. **Given** an authorized Admin, **When** they review the pending moderation
   queue, **Then** the Backend returns pending, non-deleted photos with enough
   Event and photo information to make a moderation decision.
2. **Given** a pending photo, **When** the Admin approves or rejects it,
   **Then** the photo receives the selected status and the change is recorded
   for that photo's Event.
3. **Given** a non-deleted photo that must be hidden, **When** the Admin hides
   it, **Then** it becomes hidden while retaining the prior moderation state
   for restoration; it is no longer available to Guests or the Live Wall but
   remains visible to the owning Host.
4. **Given** a hidden photo, **When** an authorized Admin restores it, **Then**
   the photo returns to its recorded prior status; if that status is approved,
   it becomes eligible for the Feature 008 approved-photo update behavior.
5. **Given** a hidden photo, **When** an authorized Admin explicitly approves
   it instead of restoring its prior status, **Then** it becomes approved and
   eligible for Guest visibility, the Live Wall update, and Feature 009
   downloads.
6. **Given** an invalid or unsupported status transition, **When** an Admin
   requests it, **Then** the Backend rejects the transition and leaves the
   photo and its visibility unchanged.
7. **Given** a rejected photo, **When** an Admin requests a direct transition
   to `pending` or `approved`, **Then** the Backend rejects it without changing
   status or visibility.
8. **Given** a Host, Guest, or unauthenticated caller, **When** they attempt a
   moderation action, **Then** the Backend denies the request without changing
   photo status or revealing protected moderation data.
9. **Given** an authorized Admin who accepts a report about a violating
   photo, **When** the report is resolved, **Then** the photo is removed from
   application-visible galleries using Feature 008's explicit photo-deletion
   behavior, the Report is set to `reviewed` with `resolved_at`, and remote
   media cleanup is surfaced for completion or reconciliation.
10. **Given** a report whose photo has already been deleted, **When** the Admin
   resolves it as an accepted report, **Then** the Report is set to `reviewed`
   with `resolved_at` without repeating the takedown, disclosing deleted-photo
   metadata, or failing solely because the photo is unavailable.
11. **Given** an invalid report, **When** an authorized Admin dismisses it,
   **Then** the Report is set to `dismissed` with `resolved_at` and the linked
   Photo is not changed.
12. **Given** a committed moderation decision or takedown, **When** the action
   completes, **Then** an audit record identifies the acting Admin, action,
   target, and time without storing credentials or unnecessary media content.

---

### User Story 4 - Retrieve Admin Dashboard Information (Priority: P2)

As a platform Admin, I need Backend data for platform account, Event, photo,
report, and operational overview areas so that an administrative dashboard can
present current governance information without adding privileged access to
Host or Guest APIs.

**Why this priority**: The overview helps Admins find account and content
issues, while the underlying protected management and moderation operations
remain the P1 capabilities.

**Independent Test**: Seed known Host, Event, Photo, and Report records, request
the overview as an Admin, and verify counts and monitor entries match the
eligible records; verify other roles cannot retrieve the same data.

**Acceptance Scenarios**:

1. **Given** an authorized Admin, **When** they request the administrative
   overview, **Then** the Backend provides the documented summary measures:
   total Hosts, live Events, total photos, and pending reports.
2. **Given** an authorized Admin, **When** they request the Live Events
   monitor or reported-content queue, **Then** the Backend returns only the
   information needed to identify and review those records.
3. **Given** a Host, Guest, or unauthenticated caller, **When** they request
   Admin overview data, **Then** the Backend denies access and reveals no
   platform-wide aggregates or cross-Event records.
4. **Given** empty or unavailable source data, **When** the Admin requests
   dashboard information, **Then** the Backend returns a clear empty or
   sanitized service-error outcome rather than fabricated counts.

## Scope & Compatibility Boundaries

- Feature 010 specifies Backend authorization, account-governance, photo
  moderation, report-handling, audit, and dashboard data behavior only. It
  does not implement Admin screens, frontend routes, or client-side role
  guards.
- Feature 002 remains the source of Admin identity and authentication. Feature
  010 uses the current authenticated account role and does not permit public
  registration or self-service promotion to Admin.
- Feature 008 remains the source of Event album visibility, photo retention,
  explicit photo deletion, and approved-photo notification behavior. Feature
  010 owns moderation decisions but does not change those gallery rules.
- Feature 009 remains unchanged. Its downloads continue to use the current
  approved and non-deleted photo eligibility rules.
- Admin oversight is intentionally platform-wide for the account and
  moderation workflows defined here. Host and Guest access remains Event- or
  account-scoped and must not inherit Admin privileges.
- Suspending a Host changes account access only. It does not change owned Event
  status or existing photo records; Guest access continues according to the
  existing Event and album rules. Tokens issued before suspension remain
  revoked after reactivation.
- Reuse existing Users, Events, Photos, Reports, and AuditLogs. This
  specification does not assume a new entity, migration, dependency, or
  frontend implementation.

### Edge Cases

- An inactive or soft-deleted Admin account is not authorized even if it
  presents a credential that was valid before the account state changed.
- A Host or Guest cannot gain Admin access by changing request data, a target
  identifier, or an untrusted role claim.
- An Admin cannot suspend their own account; attempts to change an account
  outside the supported Host-management scope are rejected.
- Repeating a suspension, reactivation, moderation, or report action must not
  create a misleading success result or duplicate audit records for a change
  that did not occur.
- A concurrent moderation change must not silently overwrite a newer photo
  status; invalid transitions leave the current state intact.
- A pending, rejected, hidden, or deleted photo is not shown to Guests or the
  Live Wall. An owning Host may view non-deleted moderation states.
- Suspending a Host does not change Event status or photo records; Guests
  retain access permitted by the Event's existing lifecycle state. Tokens
  issued before suspension remain unusable after reactivation.
- Only an Admin may restore a hidden photo. Normal restoration returns it to
  its recorded prior status; an Admin must explicitly approve it to change it
  to `approved`.
- An Admin cannot directly move a rejected photo to `pending` or `approved`;
  unsupported transitions leave its status and visibility unchanged.
- A deleted photo's report can still be resolved without disclosing the
  deleted photo's metadata or media location.
- Account suspension and account deletion are distinct: suspension is
  reversible and does not delete the account or its Events. Feature 010 does
  not provide an account-deletion operation.
- Administrative errors must not expose password hashes, credentials,
  private media locations, database details, or server internals.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An Admin MUST be an authenticated, active, non-soft-deleted
  persistent account whose current role is `admin`. Admin accounts MUST be
  provisioned through trusted administration or seeding, not public Host
  registration.
- **FR-002**: Every administrative operation MUST verify the caller's current
  Admin authorization. Missing or invalid credentials MUST be rejected;
  authenticated Hosts and Guests MUST receive an authorization denial. A
  caller-supplied role or target identifier MUST NOT grant privileges.
- **FR-003**: The Backend MUST provide Admin-only paginated Host account
  listing with search by name or email and status filtering for All, Active,
  and Banned accounts. Results MUST include the supported management fields:
  name, email, join date, Event count, and account status, and MUST exclude
  authentication secrets.
- **FR-004**: An authorized Admin MUST be able to suspend an eligible Host
  account with a recorded suspension reason. Suspension MUST immediately
  prevent login, token refresh, and protected requests, and MUST invalidate
  previously issued credentials so they remain unusable after reactivation.
  Suspension MUST NOT change the Host's Event statuses or existing Photo
  records; Guests retain access permitted by the existing Event and album
  rules.
- **FR-005**: An authorized Admin MUST be able to reactivate an eligible
  suspended Host account. Reactivation MUST restore account eligibility but
  MUST NOT reactivate credentials invalidated by the suspension.
- **FR-006**: An Admin MUST NOT be able to suspend their own account. The
  Backend MUST reject actions against unknown, soft-deleted, or unsupported
  target accounts without applying a partial change or disclosing protected
  account data.
- **FR-007**: Feature 010 MUST limit Host account lifecycle actions to
  suspension and reactivation. It MUST NOT expose an Admin account-deletion
  operation or physically delete a User, Event, Photo, Report, or related
  history.
- **FR-008**: An authorized Admin MUST be able to review non-deleted pending
  photos and the photo and Event information necessary to make a moderation
  decision. Admin review and moderation access MUST be isolated from Host and
  Guest APIs.
- **FR-009**: An authorized Admin MUST be able to approve or reject a pending
  photo and hide an eligible non-deleted photo. Hiding MUST preserve its prior
  moderation state so that only an authorized Admin can restore that state.
  Normal restoration MUST return the saved prior status; an Admin MAY
  explicitly approve a hidden photo instead.
- **FR-010**: The Backend MUST reject unsupported moderation transitions
  without changing photo state or visibility. Only Admins may change or restore
  moderation states. A rejected photo MUST NOT be moved directly to `pending`
  or `approved`; the existing hidden-photo restoration and explicit approval
  rules remain as defined in FR-009.
- **FR-011**: A committed moderation decision MUST preserve Feature 008
  visibility: Guests and the Live Wall receive only approved, non-deleted
  photos, while the owning Host can view every non-deleted moderation status.
  An approval MUST use Feature 008's approved-photo notification behavior;
  rejection or hiding MUST NOT be published as an approved-photo update.
- **FR-012**: An Admin takedown MUST use Feature 008's explicit photo-deletion
  behavior: remove the photo from application-visible galleries, preserve the
  established deletion record, and surface remote-media cleanup for completion
  or reconciliation.
- **FR-013**: The Backend MUST provide Admin-only access to existing reported
  content, supporting review, dismissal, and takedown. Resolving an accepted
  report MUST use Feature 008's explicit photo-deletion behavior and set the
  Report to `reviewed` with `resolved_at`; dismissing an invalid report MUST
  set it to `dismissed` with `resolved_at` without changing the Photo. A report
  for an already-deleted photo MUST be resolvable as `reviewed` without
  repeating the takedown or disclosing deleted-photo information. These
  outcomes MUST use the existing Report status values.
- **FR-014**: The Backend MUST provide the Admin overview data specified by
  the project: total Hosts, live Events, total photos, pending reports, and a
  Live Events monitor. Counts and entries MUST be derived from current
  records; the Backend MUST NOT return fabricated success-shaped data when a
  source is unavailable.
- **FR-015**: Every committed administrative state change MUST create a
  persistent audit record identifying the acting Admin, action, target, and
  time, with the client's IP address recorded when available. Suspension
  reasons and other decision details MUST be recorded where provided; audit
  records MUST NOT contain passwords, tokens, or unnecessary media content.
- **FR-016**: Successful administrative JSON responses MUST follow the
  project's standard response envelope. Failures MUST use sanitized errors
  and MUST NOT expose credentials, private media locations, database details,
  or server paths.
- **FR-017**: Feature 010 MUST remain Backend-only. It MUST NOT change
  Feature 008 or Feature 009 business rules, implement Frontend behavior, or
  make Guest or Host APIs a substitute for Admin-only operations.

### Key Entities

- **User Account**: A persistent Host or Admin identity with a role, active
  state, creation time, and soft-deletion state. Suspension and deletion are
  distinct lifecycle concepts.
- **Photo**: An Event-associated submission with a moderation state, a
  restorable prior state when hidden, and a deletion state distinct from
  moderation.
- **Report**: A report associated with a photo, containing a reporter name,
  reason, status, creation time, and resolution time.
- **Audit Log**: A persistent record of an administrative action, its actor,
  target, action time, available client IP, and relevant decision details.
- **Event**: The existing Host-owned context used to isolate photos, reports,
  dashboard records, and approved-photo visibility.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of tested unauthenticated, invalid, Guest, Host, inactive,
  and soft-deleted account attempts to access Admin operations are denied
  without disclosing protected records.
- **SC-002**: 100% of suspended Host accounts are denied login, token refresh,
  and protected requests immediately; after reactivation, credentials issued
  before suspension remain unusable.
- **SC-003**: 100% of committed moderation changes produce the specified
  Guest, Host, and Live Wall visibility, with no pending, rejected, hidden, or
  deleted photo exposed as approved content.
- **SC-004**: 100% of rejected moderation transitions leave the photo status
  and visibility unchanged.
- **SC-005**: Every committed administrative state change has an audit
  record containing the acting Admin, action, target, and time; client IP is
  recorded whenever available.
- **SC-006**: 100% of Admin overview counts and monitor entries in validation
  tests match the corresponding current, eligible records, and non-Admin
  callers cannot retrieve them.
- **SC-007**: Account suspension, account removal, and photo takedown do not
  result in unauthorized physical deletion of User, Event, or Photo history.

## Assumptions

- Feature 002 remains the source of account authentication, current Admin
  identity, and role-based authorization. The current persisted role and
  account state are authoritative.
- Feature 001 establishes soft-delete semantics for Users. Feature 010 does
  not expose account deletion; suspension uses the separately defined
  active/inactive lifecycle.
- Feature 008's approved-only Guest and Live Wall visibility, Host visibility
  of non-deleted statuses, reversible hidden state, and Admin-only moderation
  remain authoritative.
- The existing Report and AuditLog records are the source of report and
  administrative history data. Report creation/intake is not expanded by this
  specification.
- The documented Admin overview consists of total Hosts, live Events, total
  photos, pending reports, a Live Events monitor, and reported-content review.
  No unsupported performance target or additional metric is assumed.
- Admin oversight spans Events for the administrative capabilities defined
  here; this does not change Host ownership rules or Guest Event isolation.

## Open Decisions

The five-question clarification limit was reached. The following audit-policy
details remain unspecified by the existing project requirements and need
resolution before planning treats them as implementation obligations:

1. **Audit history governance**: Existing requirements and the AuditLog model
   identify the actor, action, target, time, available client IP, and decision
   details, but do not establish whether audit records must be immutable or
   which Admin-facing API, if any, may retrieve audit history.

## Dependencies

- **Feature 001 - Database Foundation**: User soft deletion and existing
  governance records.
- **Feature 002 - Account Authentication & RBAC**: Admin identity,
  authentication, active-account checks, and role authorization.
- **Feature 004 - Session & Event Management**: Host-owned Event context and
  platform Event records.
- **Feature 008 - Event Album & Gallery**: Photo moderation states, Guest and
  Host visibility, explicit photo deletion, and approved-photo update behavior.
- **Feature 009 - Sharing & Bulk ZIP Download**: Existing approved-photo
  eligibility remains unchanged.
