# Feature Specification: Photobooth Session & Event Management (SB-63)

**Feature Branch**: `[004-session-event-management]`

**Created**: 2026-11-11

**Status**: Draft

**Input**: User description: "[SB-63] Backend Photobooth Session & Event Management. Requirements: 1. Host Event CRUD & Configuration: Authenticated Hosts can create, view, list (with pagination & status filter), and update photobooth event sessions with title, description, countdown_sec (3, 5, or 10 seconds), allowed_layouts (subset of 1x4, 2x2, polaroid, single), moderation mode (is_moderated), and optional start_time / end_time schedule. 2. Dynamic Event Code & Cloud QR Generation: Upon event creation, automatically generate a unique 8-character alphanumeric uppercase event_code and generate a static QR code image in memory (encoding the guest join URL) uploaded directly to Cloudinary (Zero Local File Storage Policy), storing qr_code_url in PostgreSQL. Allow Host to regenerate QR code if needed. 3. Event Lifecycle Control: Hosts can transition event status across 'draft', 'active', 'locked', and 'archived', and soft-delete events (setting deleted_at). Only the owning Host or an Admin can manage or modify an event. 4. Guest Event Lookup & Session Onboarding: Public/Guest lookup endpoint by event_code (or QR scan) returning public event configuration (title, description, status, countdown_sec, allowed_layouts, is_moderated) when the event is 'active'. When a guest joins an active event via event_code, create/persist a GuestSession record (with display_name, optional device_fingerprint, token_hash, joined_at, last_active_at) and issue a scoped Guest JWT token. Reject guest joins when event is in 'draft', 'locked', 'archived', soft-deleted, or outside active schedule."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host Event Creation & Automatic QR Code Provisioning (Priority: P1)

Event organizers (Hosts) need to create and configure photobooth event sessions—specifying the event title, description, capture countdown duration, allowed strip layouts, photo moderation preference, and optional start/end schedule—while automatically receiving a unique 8-character event code and a cloud-hosted QR code image so they can immediately invite guests.

**Why this priority**: Creating a configured event with a shareable join code and QR image is the foundational entry point for every photobooth session in SnapBooth; without it, neither Hosts nor Guests can conduct an event.

**Independent Test**: Can be fully tested by signing in as a Host, submitting a new event configuration, and verifying that the created event returns a unique 8-character uppercase alphanumeric code, a valid cloud-hosted QR image URL, and accurate photobooth studio settings.

**Acceptance Scenarios**:

1. **Given** an authenticated Host providing a valid event title and optional studio preferences (countdown timer of 3, 5, or 10 seconds, allowed layouts from `1x4`, `2x2`, `polaroid`, `single`, moderation flag, and optional start/end timestamps), **When** they create a new event, **Then** the system initializes the event in `draft` status (unless specified otherwise), generates a unique 8-character uppercase alphanumeric `event_code`, generates and uploads a QR code image to cloud media storage without writing to local disk, and returns the complete event details including `qr_code_url`.
2. **Given** an authenticated Host creating an event without specifying optional studio settings, **When** the request is submitted, **Then** the system applies standard defaults (`status = draft`, `countdown_sec = 5`, `allowed_layouts = ["1x4", "2x2"]`, `is_moderated = false`).
3. **Given** an authenticated Host submitting an invalid configuration (e.g., an unsupported countdown value like `7`, an empty layout list, an unrecognized layout type, or an `end_time` earlier than `start_time`), **When** the request is submitted, **Then** the system rejects the request with a clear validation error message.
4. **Given** an unauthenticated visitor or a Guest user, **When** they attempt to create an event, **Then** the system denies access with an authorization error.

---

### User Story 2 - Host Event Dashboard Listing, Configuration Updates & QR Regeneration (Priority: P1)

Hosts need to view a paginated, filterable list of their own events, inspect full details of a specific event, update its configuration as event plans evolve, and regenerate the event's QR code image if the join link format or cloud asset needs refreshing.

**Why this priority**: Organizers frequently manage multiple events over time and need to adjust countdowns, layouts, moderation rules, or schedules before and during an event.

**Independent Test**: Can be tested independently by creating multiple events under two different Host accounts, listing events with pagination and status filters to verify owner isolation, updating an event's studio settings, and triggering QR code regeneration.

**Acceptance Scenarios**:

1. **Given** an authenticated Host with multiple events across different statuses, **When** they request their event list with pagination and an optional status filter, **Then** the system returns only the non-deleted events owned by that Host matching the filter, ordered by creation date descending, along with total count metadata.
2. **Given** an authenticated Admin requesting an event details view or managing an event, **When** they access any Host's event, **Then** access is granted in accordance with administrative oversight permissions.
3. **Given** an authenticated Host who owns an event, **When** they update mutable event attributes (`title`, `description`, `countdown_sec`, `allowed_layouts`, `is_moderated`, `start_time`, `end_time`), **Then** the system persists the changes and returns the updated event record.
4. **Given** an authenticated Host attempting to view, update, or regenerate the QR code for an event owned by a different Host, **When** the request is submitted, **Then** the system denies access with a forbidden error.
5. **Given** an authenticated Host who owns an event, **When** they request QR code regeneration for that event, **Then** the system generates a fresh QR code image in memory for the event's join link, uploads it to cloud media storage, updates `qr_code_url`, and returns the updated event record.

---

### User Story 3 - Event Lifecycle State Management & Soft Deletion (Priority: P2)

Hosts need full control over their event's operational lifecycle—transitioning an event from `draft` to `active` when the party begins, `locked` when photo capture ends while keeping the gallery viewable, `archived` for long-term storage, or removing unwanted events via soft deletion.

**Why this priority**: Lifecycle control prevents guests from uploading photos before an event starts or after it concludes, while soft deletion protects against accidental permanent data loss.

**Independent Test**: Can be tested by transitioning an existing event through `draft` → `active` → `locked` → `archived`, verifying state updates at each step, and soft-deleting an event to confirm it no longer appears in standard listings or public lookups.

**Acceptance Scenarios**:

1. **Given** an authenticated Host who owns an event in `draft` status, **When** they transition the event status to `active`, **Then** the event becomes open for guest lookup and onboarding.
2. **Given** an authenticated Host with an `active` event, **When** they transition the status to `locked` or `archived`, **Then** the event immediately stops accepting new guest sessions while preserving existing event data and photo records.
3. **Given** an authenticated Host with a `locked` event, **When** they reopen the event by transitioning status back to `active`, **Then** guests can once again join the session.
4. **Given** an authenticated Host who owns an event (or an Admin), **When** they delete the event, **Then** the system records a soft-delete timestamp (`deleted_at`) so the event is excluded from active queries and guest access without destroying historical database integrity.

---

### User Story 4 - Frictionless Guest Event Lookup & Session Onboarding (Priority: P1)

Event attendees (Guests) scanning an event QR code or entering an 8-character event code need to preview the event's public details and immediately join the session—with an optional display name or an automatically assigned nickname—receiving a persistent guest session record and a scoped session credential for that event.

**Why this priority**: Frictionless guest onboarding in under 5 seconds without account registration is a core product goal of SnapBooth.

**Independent Test**: Can be tested by looking up an `active` event using its 8-character `event_code` (case-insensitively), joining the event with or without a display name, and verifying that a `GuestSession` record is persisted in the database and a valid event-scoped Guest session credential is returned alongside the event's studio settings.

**Acceptance Scenarios**:

1. **Given** an event in `active` status within its scheduled time window, **When** a visitor looks up the event by its `event_code`, **Then** the system returns the public event summary (`id`, `title`, `description`, `event_code`, `status`, `countdown_sec`, `allowed_layouts`, `is_moderated`, `start_time`, `end_time`) without requiring authentication.
2. **Given** an `active` event within its scheduled time window, **When** a guest submits a join request with the `event_code`, an optional `display_name`, and an optional `device_fingerprint`, **Then** the system creates a `GuestSession` record in the database (storing the hashed session credential and timestamps) and returns the signed Guest session credential, guest profile details, and event studio configuration.
3. **Given** a guest joining an `active` event without providing a `display_name`, **When** the join request is processed, **Then** the system assigns a default or randomized friendly guest display name and completes session creation.
4. **Given** an event that is in `draft`, `locked`, or `archived` status, has been soft-deleted, or is currently outside its configured `start_time` / `end_time` window, **When** a guest attempts to join via `event_code`, **Then** the system rejects the join attempt with a clear, user-friendly status error explaining that the event is not currently accepting participants.

---

### Edge Cases

- **Event Code Case-Insensitivity & Whitespace**: Guests typing an `event_code` manually on mobile keyboards may enter lowercase letters or leading/trailing spaces (e.g., ` ab12cd34 `). The system MUST normalize incoming event codes to trimmed uppercase strings before lookup.
- **Event Code Collision Resolution**: When generating a random 8-character alphanumeric `event_code`, if a collision occurs with an existing event in the database, the system MUST automatically retry generation with a bounded retry loop until a unique code is confirmed.
- **Schedule Window Enforcement (`start_time` / `end_time`)**: If an event has `start_time` set in the future or `end_time` set in the past (relative to current UTC time), guest join requests MUST be rejected even if the status field is set to `active`, and `end_time` MUST always be validated to be strictly greater than `start_time` when both are provided.
- **Zero Local File Storage Compliance on QR Generation**: QR code generation MUST occur strictly in server memory buffers and stream directly to cloud media storage. If cloud upload fails during event creation, the transaction MUST roll back cleanly without leaving partial database records or local temporary files.
- **Soft-Deleted Event Isolation**: Soft-deleted events (`deleted_at IS NOT NULL`) MUST return `404 Not Found` for Host detail/update/status endpoints and Guest lookup/join endpoints, and MUST be excluded from Host event listings.
- **Archived Event Terminal State**: Once an event is transitioned to `archived`, configuration edits and reopening to `active` SHOULD be restricted unless explicitly unlocked by an Administrator, preserving post-event archive integrity.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow authenticated Hosts (and Admins) to create a photobooth event with `title` (required, 1–150 characters), optional `description`, `countdown_sec` (restricted to `3`, `5`, or `10`, defaulting to `5`), `allowed_layouts` (non-empty list restricted to valid values `1x4`, `2x2`, `polaroid`, `single`, defaulting to `["1x4", "2x2"]`), `is_moderated` (boolean, defaulting to `false`), and optional `start_time` and `end_time` timestamps.
- **FR-002**: System MUST validate that whenever both `start_time` and `end_time` are provided on event creation or update, `end_time` is strictly later than `start_time`.
- **FR-003**: Upon event creation, System MUST automatically generate a unique 8-character uppercase alphanumeric `event_code` (excluding visually ambiguous characters where practical or retrying on uniqueness collision).
- **FR-004**: Upon event creation (and upon explicit Host request to regenerate QR), System MUST render a static QR code image in memory encoding the guest join URL for the `event_code`, upload the image directly to Cloudinary without touching local disk, and persist the returned secure URL in `qr_code_url`.
- **FR-005**: System MUST allow authenticated Hosts to list their own non-deleted events with pagination (`page`, `size` / `skip`, `limit`) and optional filtering by `status` (`draft`, `active`, `locked`, `archived`).
- **FR-006**: System MUST allow authenticated Hosts to retrieve full details of a specific non-deleted event they own, and allow Admins to retrieve details of any non-deleted event.
- **FR-007**: System MUST allow the owning Host (or an Admin) to update mutable event configuration fields (`title`, `description`, `countdown_sec`, `allowed_layouts`, `is_moderated`, `start_time`, `end_time`) and reject unauthorized modification attempts from non-owning Hosts with a `403 Forbidden` error.
- **FR-008**: System MUST allow the owning Host (or an Admin) to transition an event's lifecycle `status` across valid states (`draft`, `active`, `locked`, `archived`) via a dedicated status control operation or update workflow.
- **FR-009**: System MUST allow the owning Host (or an Admin) to soft-delete an event by setting its `deleted_at` timestamp to the current UTC time, immediately hiding the event from standard listings and guest access.
- **FR-010**: System MUST provide a public lookup capability by `event_code` (normalized to trimmed uppercase) that returns non-sensitive event configuration (`id`, `title`, `description`, `event_code`, `status`, `countdown_sec`, `allowed_layouts`, `is_moderated`, `start_time`, `end_time`) for non-deleted events.
- **FR-011**: System MUST provide a frictionless guest join operation by `event_code` that verifies the target event exists, is not soft-deleted, has `status == 'active'`, and is within its scheduled `start_time` and `end_time` bounds (if configured).
- **FR-012**: When a guest joins an eligible active event via `event_code`, System MUST persist a `GuestSession` record linked to `event_id` with the guest's `display_name` (or an auto-generated fallback if omitted), optional `device_fingerprint`, a cryptographic `token_hash` of their issued session token, `joined_at`, and `last_active_at` timestamps.
- **FR-013**: When a guest joins an eligible active event, System MUST issue a signed Guest session credential scoped to that `event_id` and `guest_session.id`, returning both the credential and the active event's photobooth configuration in a single response.
- **FR-014**: System MUST reject guest join attempts for events in `draft`, `locked`, or `archived` status, soft-deleted events, or events outside their scheduled start/end time window with descriptive error codes (`404 Not Found` for nonexistent/deleted codes, `403 Forbidden` or `400 Bad Request` for inactive/locked/expired events).
- **FR-015**: All REST API responses MUST conform to the project's standardized envelope format (`{"success": bool, "data": ..., "message": str}`).

### Key Entities

- **Event**: Represents a Host-managed photobooth session. Key attributes: `id` (UUID), `host_id` (UUID referencing owning User), `title` (string, max 150 chars), `description` (optional text), `event_code` (unique 8-char uppercase alphanumeric string), `qr_code_url` (Cloudinary HTTPS URL), `status` (`draft`, `active`, `locked`, `archived`), `is_moderated` (boolean), `countdown_sec` (`3`, `5`, or `10`), `allowed_layouts` (JSON list of layout identifiers), `start_time` (optional UTC timestamp), `end_time` (optional UTC timestamp), `created_at`, `updated_at`, `deleted_at` (nullable UTC timestamp for soft deletion).
- **GuestSession**: Represents an attendee's persisted participation session within a specific `Event`. Key attributes: `id` (UUID), `event_id` (UUID referencing target Event), `display_name` (string, max 60 chars), `device_fingerprint` (optional string), `token_hash` (unique SHA-256 hash of the issued guest JWT), `joined_at` (UTC timestamp), `last_active_at` (UTC timestamp).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Authenticated Hosts can create a new photobooth event—including automatic unique `event_code` generation and cloud QR image upload—in under 3 seconds under normal network conditions.
- **SC-002**: Guests with a valid `event_code` can look up an active event and complete session onboarding (receiving a persisted session and scoped token) in under 1 second, keeping total QR-scan-to-camera onboarding well within the 5-second project target.
- **SC-003**: 100% of generated event QR codes are stored exclusively on cloud media storage (Cloudinary) with zero temporary or permanent image files written to the local server filesystem.
- **SC-004**: 100% of cross-host unauthorized modification attempts (Host A attempting to edit, change status, or delete Host B's event) are blocked with a `403 Forbidden` response.
- **SC-005**: 100% of guest join attempts targeting `draft`, `locked`, `archived`, soft-deleted, or out-of-schedule events are rejected before any `GuestSession` record or Guest token is issued.

## Assumptions

- **Existing Database Schema**: The PostgreSQL `events` and `guest_sessions` tables and SQLAlchemy ORM models (`Event` and `GuestSession`) created in `001-setup-database` already match the required columns and constraints, so no destructive schema migrations are needed unless auxiliary indexes or defaults are refined.
- **QR Code Target URL Format**: The QR code image encodes a configurable frontend guest join URL pattern (e.g., `{FRONTEND_URL}/join/{event_code}`, defaulting to `http://localhost:5173/join/{event_code}` in local development via environment settings).
- **Lifecycle State Transitions**: Hosts can freely transition non-archived events between `draft`, `active`, and `locked`, and transition any state to `archived`. Transitioning out of `archived` is restricted to Administrators (or blocked for standard Hosts) to protect finalized event archives.
- **Guest Session Re-entry / Fingerprint Handling**: Each guest join request creates or refreshes a `GuestSession` record and issues a fresh signed Guest JWT (valid for 24 hours, matching `002-account-auth-rbac` conventions) with its SHA-256 `token_hash` stored in `guest_sessions.token_hash`.
