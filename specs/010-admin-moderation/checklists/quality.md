# Quality Checklist: Admin & Moderation

**Purpose**: Reviewer-owned assessment of the clarity, completeness, consistency, and testability of Feature 010 requirements and design.
**Created**: 2026-12-08
**Feature**: [spec.md](../spec.md)

**Review Ownership**: This checklist belongs to the reviewer. Mark an item `[x]` only when the reviewer determines the requirements-quality criterion is satisfied.
**Marker Semantics**: `[x]` means the requirement or design criterion has been reviewed and is satisfactory. It does not mean implementation work is complete.

## Requirement Completeness

### Admin authorization and account governance

- [ ] CHK001 Are Admin identity, active-account state, non-deletion, and current persisted role defined as separate authorization conditions? [Completeness, Clarity, Spec §FR-001–002, US1/AC1]
- [ ] CHK002 Do the requirements cover every administrative capability and explicitly deny Guest and Host access without disclosing protected records? [Coverage, Spec §FR-002, US1/AC2, US4/AC3]
- [ ] CHK003 Are missing, invalid, expired, inactive, and soft-deleted account credentials each assigned an unambiguous denial outcome? [Completeness, Clarity, Spec §US1/AC3, Edge Cases]
- [ ] CHK004 Is it explicit that a stale or caller-supplied role claim, target ID, or request field cannot grant Admin privileges? [Security, Clarity, Spec §FR-002, US1/AC4]
- [ ] CHK005 Does the plan identify one consistent `require_admin` authorization boundary for all proposed Admin routes, rather than relying on per-route omissions or client-side guards? [Consistency, Plan §Authentication and Admin authorization, Research §D1]
- [ ] CHK006 Are Host listing fields, supported search and status filters, pagination, and exclusion of authentication secrets specified sufficiently for an API consumer? [Completeness, Clarity, Spec §FR-003, US2/AC1–2, API Contract §Host account administration]
- [ ] CHK007 Are suspension and reactivation requirements explicit about eligible Host targets, required suspension reason, `is_active`, self-suspension, and repeated actions? [Completeness, Clarity, Spec §FR-004–006, US2/AC3–6]
- [ ] CHK008 Is permanent invalidation of pre-suspension access and refresh credentials after reactivation stated independently from the account's active state? [Clarity, Measurability, Spec §FR-004–005, US2/AC3–4]
- [ ] CHK009 Does the proposed `session_revision` migration define the default/backfill for existing accounts, compatibility of pre-feature tokens, revision changes, migration ordering, and reversibility without implying a new account-deletion rule? [Completeness, Dependency, Plan §Host account administration, Data Model §Migration]
- [ ] CHK010 Is it clear that suspension does not alter Event or Photo records, ownership relationships, or Guest access already permitted by Event rules? [Consistency, Spec §FR-004, US2/AC3, Scope & Compatibility Boundaries]

### Photo moderation and reports

- [ ] CHK011 Are the supported Photo states (`pending`, `approved`, `rejected`, `hidden`) and the distinct soft-deletion state consistent across the spec, data model, and existing Photo constraint? [Consistency, Spec §FR-009–012, Data Model §Photo, Research]
- [ ] CHK012 Are all permitted Photo state/action pairs and the saved prior state for hide/restore explicitly defined, including explicit approval from `hidden`? [Completeness, Clarity, Spec §FR-009, US3/AC2–5, Data Model §Photo]
- [ ] CHK013 Is the prohibition on direct `rejected` → `pending` or `approved` reconsideration unambiguous and consistent with the separate hidden-photo path? [Consistency, Spec §FR-010, US3/AC6–7]
- [ ] CHK014 Are Admin-only mutation rights distinguished from the owning Host's read access to non-deleted statuses and Guest/Live Wall access to approved, non-deleted photos? [Security, Consistency, Spec §FR-011, Feature 008 boundary]
- [ ] CHK015 Do requirements cover repeated and concurrent moderation actions, soft-deleted Photos, and the expected no-change or conflict result without duplicate audit or notification effects? [Edge Case, Recovery, Spec §Edge Cases, Plan §Photo moderation and visibility]
- [ ] CHK016 Is the effect of each moderation outcome on Feature 009 individual-download and ZIP eligibility clear, including the boundary that already-transferred bytes cannot be recalled? [Consistency, Dependency, Spec §US3/AC4–5, Scope & Compatibility Boundaries, Plan §Photo moderation and visibility]
- [ ] CHK017 Are Report's existing `pending`, `reviewed`, and `dismissed` values and `resolved_at` semantics used consistently, without introducing an unapproved `resolved` state? [Consistency, Clarity, Spec §FR-013, Data Model §Report]
- [ ] CHK018 Are accepted, dismissed, and already-deleted-Photo Report outcomes defined separately, including whether the Photo changes and what deleted-Photo data is withheld? [Completeness, Clarity, Spec §FR-013, US3/AC9–11]
- [ ] CHK019 Are repeated Report resolution, duplicate reports, and multiple pending Reports for one Photo covered with clear terminal-state and duplicate-takedown outcomes? [Coverage, Edge Case, Spec §Edge Cases, Data Model §Report]
- [ ] CHK020 Are the Admin overview measures, their eligible-record definitions, and the Live Events and Report queue data needs specific enough to prevent conflicting interpretations? [Clarity, Measurability, Spec §FR-014, US4/AC1–2, API Contract §Dashboard]

## Requirement Clarity

### API and data contract

- [ ] CHK021 Are proposed routes, methods, request fields, response schemas, and authorization requirements traceable between the spec, API contract, models, and plan? [Traceability, Consistency, Spec §FR-016, API Contract]
- [ ] CHK022 Are pagination defaults, bounds, ordering, filters, and response metadata defined consistently for each proposed list endpoint? [Clarity, Completeness, API Contract §Pagination convention]
- [ ] CHK023 Are validation failures, denied access, unavailable targets, invalid transitions, database failures, and sanitized response behavior sufficiently distinguished for API consumers? [Completeness, Clarity, Spec §FR-016, API Contract §Authentication and authorization]
- [ ] CHK024 Are constraints on returned account, Photo, and Report fields explicit enough to exclude credentials, provider identifiers, and deleted-Photo metadata or media URLs? [Privacy, Completeness, Spec §FR-003, FR-008, FR-013, Data Model §API projections]
- [ ] CHK025 Does the plan distinguish proposed Admin endpoints from existing User, Photo, Event, and Asset APIs so it does not duplicate or silently change an established contract? [Consistency, Scope, Plan §API and Response Design, Feature 008 boundary]

### Audit and unresolved policy

- [ ] CHK026 Are the confirmed AuditLog fields, actor, action, target, timestamp, optional IP, relevant decision details, and exclusion of secrets clear enough to review? [Completeness, Clarity, Spec §FR-015, Data Model §AuditLog]
- [ ] CHK027 Is audit creation tied to committed state changes, with a clear expectation for audit-write failure and rollback, without overstating guarantees not established by the spec? [Consistency, Recovery, Spec §FR-015, Plan §AuditLog]
- [ ] CHK028 Are audit-history immutability and an Admin-facing audit-history API explicitly kept as unresolved decisions rather than treated as approved requirements? [Ambiguity, Scope, Spec §Open Decisions, Plan §Release Dependencies and Open Decisions]

## Requirement Consistency and Dependencies

### Cross-feature boundaries and transaction integrity

- [ ] CHK029 Do Feature 010 visibility and notification requirements preserve Feature 008's approved-only Guest/Live Wall view, Host visibility, Admin-only moderation, and transactional outbox behavior? [Consistency, Dependency, Spec §FR-011–012, Feature 008 contracts]
- [ ] CHK030 Do Feature 010 requirements preserve Feature 009's approved/non-deleted eligibility for both individual downloads and ZIP entries after every relevant moderation or takedown outcome? [Consistency, Dependency, Spec §FR-017, Feature 009 §FR-003, FR-005]
- [ ] CHK031 Is it clear that existing Guest and Host APIs do not grant moderation privileges or bypass Admin authorization, without changing their Feature 008/009 contracts? [Security, Scope, Spec §FR-002, FR-017]
- [ ] CHK032 Does the design treat accepted Report resolution, Photo takedown, cleanup/visibility outbox work, and confirmed AuditLog writes as one atomic operation where required? [Consistency, Transaction integrity, Spec §FR-013, Plan §Report review and resolution]
- [ ] CHK033 Since Feature 008 `delete_photo()` commits internally, does the plan explicitly leave an approved transaction-aware reuse strategy as a blocker rather than implying it is already solved? [Blocker, Dependency, Plan §Summary, Research §D5]
- [ ] CHK034 Does the design prohibit both duplicate Photo-deletion logic and an unsafe two-commit workaround while preserving the existing Feature 008 deletion behavior? [Consistency, Risk, Plan §Report review and resolution, Data Model §Transaction boundaries]
- [ ] CHK035 Are current model/status reuse and the single proposed `session_revision` schema change distinguished from unsupported new fields, duplicate statuses, or speculative migrations? [Scope, Consistency, Data Model §Existing entities, Data Model §Migration]
- [ ] CHK036 Are Frontend work, Feature 008/009 implementation changes, report intake expansion, and unrelated account deletion excluded consistently across spec and plan? [Scope, Consistency, Spec §Scope & Compatibility Boundaries, Plan §Structure Decision]

## Scenario Coverage and Acceptance Criteria Quality

- [ ] CHK037 Are primary, denial, invalid-transition, already-deleted, duplicate, concurrent, and rollback scenarios paired with observable expected outcomes rather than vague “works as expected” language? [Coverage, Measurability, Spec §User Stories, Edge Cases]
- [ ] CHK038 Can the stated authorization and account-lifecycle outcomes be objectively assessed for every Admin endpoint, including stale-role credentials and token reuse after reactivation? [Measurability, Traceability, Spec §SC-001–002, Plan §Testing Strategy]
- [ ] CHK039 Does the validation plan distinguish ordinary SQLite evidence from PostgreSQL row-lock/concurrency evidence, and identify rollback scenarios for Report, Photo, AuditLog, and outbox consistency? [Testability, Dependency, Plan §Testing Strategy, Quickstart]
- [ ] CHK040 Are regression expectations and evidence scoped to Feature 008 visibility/outbox behavior and Feature 009 download eligibility, without making Frontend or unrelated-member changes acceptance conditions? [Testability, Scope, Spec §FR-017, Plan §Testing Strategy]

## Notes

- All items are intentionally unchecked. This checklist evaluates the quality of requirements and design documentation; it does not assert that planned work has been implemented or verified.
- **Known planning blocker**: Report/Photo atomicity is not solved. The existing Feature 008 deletion service commits internally; accepted-report atomicity requires an approved transaction-aware reuse strategy before implementation.
- **Open AuditLog decisions**: Immutability and Admin-facing audit-history retrieval remain unresolved in the Feature 010 spec and are not approved requirements.
- Distinguish confirmed requirements in `spec.md`, existing capabilities evidenced by repository code, proposed decisions in `plan.md`, unresolved business policies, and technical blockers. A proposal in the plan is not proof of implementation.
- `/speckit-implement` must not change reviewer-owned checkbox markers.
