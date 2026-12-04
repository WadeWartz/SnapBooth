# Feature Specification: Event Album & Gallery

**Feature Branch**: `008-event-album-gallery`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Backend support for event-scoped guest photo upload, host album viewing, and real-time gallery updates."

## Feature Overview

This feature accepts each Guest's completed photo, validates the submission against
the Guest's identity and Event state, stores the image in Cloudinary, and saves its
metadata for the correct Event and Guest. It lets the owning Host retrieve that
Event's visible album and lets authorized clients receive real-time updates for
approved photos without mixing data across Events.

Feature 007 owns photo composition and the shared photo-persistence pipeline.
Feature 008 defines the authorization and consistency requirements for that shared
pipeline, and owns Event-scoped album access and approved-photo updates. It MUST NOT
introduce a second photo-ingestion pipeline. The repository currently has two photo
submission routes with different contracts; planning treats them as adapters over
the Feature 007 shared pipeline while retaining the existing `/photos` request path.
Single-photo and ZIP downloads belong to Feature 009. Admin moderation decisions
belong to Feature 010. This feature does not add public sharing.

## Clarifications

### Session 2026-12-04

- Q: How should Feature 007 and Feature 008 divide responsibility to avoid duplicate photo upload and persistence flows? → A: Feature 007 owns final image creation and one shared persistence pipeline; Feature 008 specifies its authorization and consistency requirements and owns authorized album access and real-time updates, without adding another pipeline.
- Q: Which visibility and moderation policy applies to pending, approved, rejected, and hidden photos? → A: Guests and the Live Wall see approved photos only; the owning Host can view all non-deleted statuses; only Admins in Feature 010 can change moderation status; hidden is a separate reversible status, not soft deletion.
- Q: How long are Event photos retained, and what happens when an Event or photo is deleted? → A: Photos are retained after Event end or archive; the owning Host or an Admin may explicitly delete a photo; soft-deleting an Event only hides it and its photos; explicit photo deletion removes its metadata and remote image, with retry and reconciliation if remote deletion fails.
- Q: Which Event photos may a Guest view, and may an unauthenticated person access the album? → A: A Guest with a valid credential scoped to the Event may view all approved, non-deleted photos for that Event; Guests from other Events and unauthenticated people are denied.
- Q: What happens when the same Guest submits identical photo content to the same Event with a different idempotency key? → A: It is deduplicated to one photo record; a different key does not create a second record for identical content.
- Q: What should the API return when the same Guest/Event image content already exists under a different idempotency key? → A: Return the existing photo result as a successful response without creating another record.
- Q: May a Guest continue to read an Event album after the Event is no longer active? → A: A Guest with a valid credential scoped to the Event may read its approved album while the Event is active, locked, or archived regardless of schedule; draft and soft-deleted Events are denied. Upload and real-time subscription rules remain unchanged.
- Q: What happens if a Guest submits identical content after its existing photo was explicitly deleted? → A: The deleted photo remains the deduplication match; do not upload another copy, and return a non-disclosing gone/not-found response without deleted photo metadata or URLs.
- Q: What should happen to already-connected Live Wall clients if an Event is soft-deleted? → A: Immediately notify connected clients, clear the displayed album, and close the Event subscription.
- Q: What may an upload response reveal for a photo that is not approved? → A: Return a safe receipt such as photo ID and status, but no image or thumbnail URL until approval.
- Q: Does content deduplication include historical Feature 007 photo rows? → A: No. Deduplication applies to uploads accepted after Feature 008 is deployed; historical rows are not backfilled.

## Actors & Stakeholders

- **Guest**: Submits a completed photo and views approved photos under a temporary
  identity scoped to one Event.
- **Host**: Views all non-deleted photo statuses in an Event the Host owns and
  monitors approved-photo updates.
- **Event client**: A Host or same-Event Guest authorized to subscribe to that Event's
  real-time updates.
- **Event organizer**: Needs accurate, timely album content isolated from other Events.
- **Platform operator**: Needs media and database consistency and actionable failures.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Submit a Completed Event Photo (Priority: P1)

As a Guest, I want to submit my completed photo to the active Event I joined so that
it is retained in that Event's album without requiring a registered account.

**Why this priority**: Without a valid, durable, correctly attributed submission,
there is no Event album content to view or share.

**Independent Test**: Join an active Event as a Guest, submit a supported image with
valid credentials, and verify one photo record is associated with that Event and
Guest and the returned image URLs point to remote media.

**Acceptance Scenarios**:

1. **Given** a valid Guest session scoped to an active, scheduled Event, **When** the
   Guest submits a JPEG, PNG, or WebP image no larger than 5 MB, **Then** the system
   validates the actual image, stores it remotely, persists its metadata against the
   same Event and Guest, and returns a success response only after persistence.
2. **Given** a moderated Event, **When** a valid photo is accepted, **Then** its
   moderation status is `pending`, it is not shown to Event Guests as an approved
   gallery photo, and the upload response contains no image or thumbnail URL.
3. **Given** an Event with moderation disabled, **When** a valid photo is accepted,
   **Then** its status is `approved` and it is eligible for the visible album and
   approved-photo real-time notification.
4. **Given** an unsupported, corrupt, empty, or oversized image, **When** a Guest
   submits it, **Then** the system rejects it, creates no photo record, and returns
   a clear error.
5. **Given** an upload request whose response was lost after the photo was committed,
   **When** the Guest retries with the same idempotency key and payload, **Then** the
   system returns the original photo result and does not create another photo.
6. **Given** the same Guest submits identical image content to the same Event again
   with a different idempotency key, **When** the submission is processed, **Then**
   the system retains at most one photo record for that content.

---

### User Story 2 - View an Event's Album (Priority: P1)

As a Host, I want to view all non-deleted photos and their moderation statuses for an
Event I own so that I can review its album without seeing another Host's Event.

**Why this priority**: The album is the primary way an organizer accesses the photos
collected during an Event.

**Independent Test**: Create two Events owned by different Hosts, add approved,
pending, rejected, hidden, and soft-deleted photos, and verify that each Host can view
all non-deleted statuses only for the Event they own. Verify that a same-Event Guest
can view all approved, non-deleted photos but no other Event's photos.

**Acceptance Scenarios**:

1. **Given** an authenticated Host who owns a non-deleted Event, **When** the Host
   requests its album, **Then** the system returns all non-deleted photos for that
   Event, including `pending`, `approved`, `rejected`, and `hidden` statuses, in
   reverse chronological order with deterministic tie-breaking and pagination metadata.
2. **Given** an Event that is locked or archived but not deleted, **When** its owning
   Host requests the album, **Then** all existing non-deleted photo statuses remain
   viewable.
3. **Given** a Host who does not own the requested Event, **When** that Host requests
   its album, **Then** access is denied and no photo metadata or URLs are disclosed.
4. **Given** an unknown or soft-deleted Event, **When** a Host requests its album,
   **Then** the system returns a not-found response and no photos.
5. **Given** a Guest with a valid session scoped to the requested Event, **When** the
   Guest requests its album, **Then** the system returns all approved, non-deleted
   photos for that Event and no photos from another Event.
6. **Given** an unauthenticated caller or a Guest session scoped to another Event,
   **When** the caller requests the album, **Then** access is denied without disclosing
   photo metadata or URLs.
7. **Given** a Guest with a valid session scoped to an active, locked, or archived
   Event, including one outside its schedule, **When** the Guest requests its album,
   **Then** approved, non-deleted photos remain viewable; a draft or soft-deleted
   Event returns no photos.
8. **Given** an owning Host or Admin explicitly deletes a photo, **When** the delete
   operation is processed, **Then** its metadata is soft-deleted and its remote image
   is removed; a remote deletion failure is surfaced for retry and reconciliation.
9. **Given** an Event ends, is archived, or is soft-deleted, **When** its photo
   retention is evaluated, **Then** end/archive do not remove photos and soft deletion
   hides the Event and photos without purging their metadata or remote images.

---

### User Story 3 - Receive Event-Scoped Gallery Updates (Priority: P2)

As an authorized client monitoring an Event, I want timely notifications when a new
photo becomes approved so that the gallery can update without a manual refresh.

**Why this priority**: Real-time updates make the album useful during a live Event,
while approval-based visibility prevents pending content from reaching the Guest
gallery.

**Independent Test**: Subscribe authorized clients to two separate Events, submit
photos to each Event, and verify that only clients authorized for the matching Event
receive an approved-photo notification after the photo is persisted.

**Acceptance Scenarios**:

1. **Given** a Host who owns an active Event or a Guest session scoped to that Event,
   **When** the client subscribes to the Event, **Then** it receives only notifications
   for that Event.
2. **Given** a newly persisted approved photo, **When** the submission completes,
   **Then** authorized subscribers to the same Event receive a notification containing
   the photo identifier and safe display metadata, not image bytes.
3. **Given** a photo with `pending`, `rejected`, or `hidden` status, **When** its
   submission or moderation state is processed, **Then** it is not broadcast as an
   approved photo to Guest gallery subscribers or the Live Wall.
4. **Given** a missing, invalid, wrong-Event, or unauthorized subscription credential,
   **When** a client attempts to join an Event's update channel, **Then** the
   subscription is rejected and no Event data is sent.
5. **Given** a persisted `pending` photo that Feature 010 changes to `approved`,
   **When** that status change is committed, **Then** the same Event's authorized
   subscribers receive one approved-photo notification.
6. **Given** an authorized client disconnects from an Event, **When** it reconnects,
   **Then** it resynchronizes the authorized approved-photo list and deduplicates
   photos by identifier.
7. **Given** an Admin changes a photo to `hidden`, **When** the change is committed,
   **Then** the owning Host can still view it, but Guest galleries and the Live Wall
   exclude it; when an Admin restores it to `approved`, it becomes eligible for one
   approved-photo notification.
8. **Given** a Live Wall is connected when its Event is soft-deleted, **When** the
   deletion is committed, **Then** connected clients are notified, clear displayed
   photos, and close the Event subscription.

### Edge Cases

- A missing, invalid, expired, or wrong-Event Guest token is rejected before upload;
  a caller-supplied Guest or Event identifier cannot override the verified token.
- Upload is rejected if the Event is not active, is soft-deleted, or is outside its
  configured schedule. Locked and archived Events remain readable by their owning
  Host but accept no new Guest uploads.
- A declared image MIME type that does not match the file content is rejected.
- Cloudinary unavailable or rejecting the upload results in an explicit service error
  and no photo row.
- If remote upload succeeds but database persistence fails, the transaction is
  rolled back, success is not reported, and cleanup of the uploaded object is
  attempted. A failed cleanup is surfaced for operational reconciliation.
- Retrying a transiently failed submission with the same idempotency key and payload
  returns the existing result if already committed. Reusing the key with a different
  payload is rejected as a conflict.
- If identical content matches a soft-deleted photo, the system does not create a
  replacement; it returns a non-disclosing gone/not-found response.
- Concurrent, distinct Guest submissions to one Event each produce one independent
  photo record; their ordering remains deterministic when creation timestamps tie.
- A closed Event is rechecked before a photo is committed; a submission that is no
  longer eligible is not persisted or broadcast.
- Album pagination over an empty Event returns an empty page and valid pagination
  metadata rather than an error.
- A deleted, pending, rejected, or hidden photo is never returned in a Guest-visible
  album or emitted as an approved-photo update for Guests. An owning Host may view
  `pending`, `rejected`, and `hidden` photos unless they are soft-deleted.
- `hidden` is a reversible moderation status distinct from soft deletion. Only an
  Admin may change moderation status; Feature 008 reads and filters the resulting
  status but does not make moderation decisions.
- Event end and archive do not automatically delete photos. Soft-deleting an Event
  hides its photos but retains their metadata and remote images. Explicit photo
  deletion by the owning Host or an Admin soft-deletes its metadata and removes its
  remote image; failed remote deletion is surfaced for retry and reconciliation.
- A Guest whose valid credential is scoped to an Event can view all approved,
  non-deleted photos for that Event. Unauthenticated callers and Guests scoped to
  another Event cannot view the album.
- If an Event client disconnects, it reconnects and resynchronizes the authorized
  approved-photo list through the album read flow, deduplicating by photo identifier.
  Server-side notification delivery failures are retried from durable pending work.
- Identical submitted image content from the same Guest session for the same Event
  creates at most one photo record, even when the requests use different idempotency
  keys. A content-based duplicate returns the existing photo result as a successful
  response.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept a Guest's completed image in JPEG, PNG, or WebP
  format, with a maximum file size of 5 MB, and MUST validate both declared media type
  and actual image content.
- **FR-002**: System MUST require a valid Guest session and derive the Guest identity
  and Event association from that session; request fields MUST NOT allow a Guest to
  submit to another Event or impersonate another Guest.
- **FR-003**: System MUST permit a Guest photo submission only when the associated
  Event exists, is not soft-deleted, is `active`, and is within its configured start
  and end schedule.
- **FR-004**: System MUST upload valid image content to Cloudinary and MUST NOT write
  uploaded image bytes to server local storage or store image binaries in PostgreSQL.
- **FR-005**: System MUST persist the photo's identifier, Event identifier, Guest
  session identifier, display name, Cloudinary public identifier and secure URL,
  thumbnail URL, layout metadata, moderation status, and creation time.
- **FR-006**: System MUST set a new photo to `pending` when Event moderation is enabled
  and to `approved` when Event moderation is disabled.
- **FR-021**: For a photo whose status is not `approved`, upload and duplicate
  responses MUST return only a safe receipt without image or thumbnail URLs. A
  Guest may receive the media URLs only after the photo is approved.
- **FR-007**: System MUST report success only after both remote media storage and
  metadata persistence succeed. Cloudinary failure MUST create no photo row. A
  persistence failure after upload MUST roll back the database work and trigger an
  attempt to remove the unreferenced remote object.
- **FR-008**: System MUST support idempotent retries: the same Guest session,
  idempotency key, and payload MUST resolve to one photo result; a key reused with a
  different payload MUST be rejected as a conflict.
- **FR-009**: System MUST let an authenticated Host retrieve a paginated album only
  for an Event that Host owns. The Host album MUST include all non-deleted photos,
  including `pending`, `approved`, `rejected`, and `hidden` statuses, and MUST be
  ordered newest first with deterministic tie-breaking.
- **FR-010**: System MUST allow the owning Host to view the existing album of a
  locked or archived, non-deleted Event; an unknown, deleted, or non-owned Event MUST
  not disclose its photos.
- **FR-011**: System MUST authorize real-time Event subscriptions: a Host must own the
  Event, and a Guest must have a valid session scoped to the same Event.
- **FR-012**: System MUST publish an approved-photo notification to authorized
  subscribers only after a photo is committed as `approved`, either on initial
  persistence or after Feature 010 approves it. The notification MUST be scoped to
  one Event and MUST NOT contain image bytes or expose `pending`, `rejected`, `hidden`,
  or soft-deleted photos to Guest gallery subscribers or the Live Wall.
- **FR-013**: System MUST return explicit, sanitized errors for invalid images,
  unauthorized or cross-Event access, missing Events, closed Events, unavailable
  Cloudinary service, and persistence or retry conflicts.
- **FR-014**: Successful API responses MUST follow the project's standard response
  envelope; error responses MUST use the project's standard sanitized error format.
- **FR-015**: System MUST allow a Guest with a valid session scoped to an Event to
  retrieve all `approved`, non-deleted photos for that Event while its status is
  `active`, `locked`, or `archived`, regardless of schedule, and MUST deny access if
  the Event is `draft` or soft-deleted. Unauthenticated or cross-Event requests MUST
  be denied without disclosing photo metadata or URLs.
- **FR-016**: System MUST persist at most one photo record when identical submitted
  image content is sent by the same Guest session to the same Event, including when
  different idempotency keys are used, and MUST return the existing photo result as
  a successful response for a content-based duplicate unless that existing photo is
  soft-deleted, in which case it MUST NOT create a replacement and MUST return a
  non-disclosing gone/not-found response.
- **FR-017**: System MUST retain photos after Event end or archive. Soft-deleting an
  Event MUST hide its photos without deleting their metadata or remote images, notify
  connected Event clients to clear the displayed album, and close the Event
  subscription.
- **FR-018**: System MUST allow only the owning Host or an Admin to explicitly delete
  a photo. Deletion MUST soft-delete the photo metadata and remove its remote image;
  a failed remote deletion MUST be surfaced for retry and reconciliation.
- **FR-019**: System MUST represent `hidden` as a reversible moderation status
  distinct from soft deletion. Only Admins in Feature 010 may change moderation
  statuses; the owning Host may view all non-deleted statuses, while Guests and the
  Live Wall may view only `approved` photos.
- **FR-020**: System MUST use one shared photo-ingestion and persistence pipeline
  with Feature 007 and MUST NOT introduce a second pipeline.

### Business Rules

- **BR-001**: A Guest session is valid only for the Event encoded in its credential;
  all photo, album update, and subscription access is Event-scoped.
- **BR-002**: Only `approved` and non-deleted photos appear in the Guest-visible
  gallery and approved-photo notifications. The owning Host may view every
  non-deleted moderation status.
- **BR-003**: Moderation decisions, including approve, reject, hide, and restore,
  belong to Admins in Feature 010. This feature records and filters moderation status
  but does not change it.
- **BR-004**: Event ownership is determined by the authenticated Host account, not by
  an Event identifier supplied by the client.
- **BR-005**: Editing and composition remain in Feature 007, downloading remains in
  Feature 009, and administrative account management and moderation decisions remain
  in Feature 010. Feature 007 owns the single shared photo-persistence pipeline;
  Feature 008 owns its access-control requirements and the Event album/read and
  approved-photo update behavior.
- **BR-006**: `hidden` is a reversible moderation status and is not equivalent to
  soft deletion. Hidden photos are unavailable to Guests and the Live Wall but remain
  visible to the owning Host unless soft-deleted.
- **BR-007**: Event end, archive, and soft deletion do not automatically purge photo
  metadata or remote images. Photo deletion requires an explicit request by the
  owning Host or an Admin and applies to both metadata and remote media.

### Key Entities *(include if feature involves data)*

- **Photo**: A completed Guest image associated with exactly one Event and one Guest
  session; records its remote media identifiers and URLs, display metadata,
  moderation status (`pending`, `approved`, `rejected`, or reversible `hidden`),
  creation time, and a soft-deletion state distinct from moderation status.
- **Event**: The existing Event whose lifecycle and schedule determine whether new
  Guest submissions are accepted; it also scopes album access and live updates.
- **Guest Session**: The existing temporary Guest identity scoped to an Event and
  used to authorize uploads and subscriptions.
- **Submission Idempotency Key**: A client-generated identifier for one logical
  upload, scoped to the Guest session and bound to the submitted payload so safe
  retries do not create duplicate photos.
- **Event Photo Notification**: A metadata-only notification for an approved photo,
  scoped to its Event and emitted after durable persistence.

## Non-Functional Requirements

- **NFR-001 - Data isolation**: No upload, album result, or real-time notification may
  expose data from an Event other than the one authorized by the request or session.
- **NFR-002 - Reliability**: For a committed photo, its database metadata MUST refer
  to the corresponding remote image. Failed upload or persistence MUST NOT produce a
  success-shaped response.
- **NFR-003 - Concurrent use**: The system MUST preserve one-record-per-logical-upload
  behavior while handling at least 50 distinct concurrent Guest submissions across
  Events.
- **NFR-004 - Gallery responsiveness**: For an Event with at least 10,000 photos,
  95% of first-page album requests MUST return within 1 second under the agreed
  baseline deployment and test network.
- **NFR-005 - Live update latency**: 95% of approved-photo notifications MUST reach
  authorized, connected clients within 2 seconds after durable persistence under the
  same baseline test conditions.
- **NFR-006 - Privacy and storage**: Image data MUST remain in Cloudinary; database
  records and notifications contain metadata and remote URLs only. No local image
  files or database image blobs are permitted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of tested cross-Event upload, album, and subscription attempts are
  rejected without disclosing photo metadata or URLs.
- **SC-002**: Every successful upload creates exactly one corresponding photo record
  and remote image reference; every upload failure creates no visible photo record.
- **SC-003**: Repeating a committed upload with the same idempotency key returns the
  original photo result and creates zero additional photo records.
- **SC-004**: At least 95% of authorized first-page album requests for an Event with
  10,000 photos complete in under 1 second under the defined baseline test.
- **SC-005**: At least 95% of connected authorized clients receive an approved-photo
  update within 2 seconds after persistence, with zero updates delivered to clients
  subscribed only to another Event.
- **SC-006**: No pending, rejected, or deleted photo appears in the Guest-visible
  album or approved-photo notification stream; hidden photos are also excluded.
- **SC-007**: 100% of authorized Guest album requests return all and only the
  approved, non-deleted photos for the Guest's Event; unauthenticated and cross-Event
  requests disclose no photo metadata or URLs.
- **SC-008**: Repeated submissions of identical image content by the same Guest
  session to the same Event create at most one photo record, even when idempotency
  keys differ.

## Assumptions

- The existing authentication and Event-management features provide valid Guest
  sessions, Host identity, Event ownership, Event lifecycle, and schedule checks.
- Feature 007 supplies the completed image and its layout/editor metadata; server-side
  image validation and Event authorization remain requirements of the shared
  persistence flow. Feature 008 does not add another ingestion pipeline.
- The established upload limit for this feature is 5 MB and the accepted formats are
  JPEG, PNG, and WebP, consistent with the PA4 upload flow and the multipart photo
  upload route. The separate JSON data-URL path's 15 MiB payload limit is not adopted
  for this feature.
- Event moderation enabled means the initial state is `pending`; disabled means
  immediate `approved`. Only Admins in Feature 010 change moderation status. Guests
  and the Live Wall see only approved, non-deleted photos; the owning Host can view
  every non-deleted status.
- A Guest with a valid credential scoped to an Event may view all approved,
  non-deleted photos while the Event is active, locked, or archived, regardless of
  schedule; draft, public, and cross-Event album access is denied.
  Hosts may view all non-deleted photo statuses for their own non-deleted Events,
  including locked and archived Events.
- A transient client retry reuses the same idempotency key and exact payload.
  Background retry scheduling and retry-count policy are outside this specification.
- Identical submitted image content from the same Guest session to the same Event is
  deduplicated across idempotency keys, and the existing photo result is returned as
  success. If the matching photo is soft-deleted, resubmission is blocked without
  returning its metadata or URLs. Equality is byte-for-byte; visually equivalent
  encodings with different bytes are separate submissions. This guarantee applies
  to uploads accepted after Feature 008 is deployed; historical rows are not
  backfilled.
- Photos are retained after Event end or archive. Event soft deletion hides the
  associated photos without purging their metadata or remote images. Explicit photo
  deletion by the owning Host or an Admin removes both, with retry/reconciliation if
  remote deletion fails.
- The project documentation describes client auto-reconnect, authorized REST
  resynchronization, and photo-ID deduplication after Socket.IO disconnection; PA4
  confirms Socket.IO is not yet implemented. Server-side notification failures are
  retried from durable pending work.
- The current backend exposes two photo submission routes with different contracts.
  Planning retains the Feature 007 `POST /photos` request path and makes both route
  adapters use one validated persistence flow; Guest authorization applies to both.
- A Guest may continue reading approved photos after an Event becomes locked,
  archived, or out of schedule while the same-Event credential remains valid. Draft
  and soft-deleted Events deny album access. Upload and real-time subscription rules
  remain unchanged.

### Dependencies

- **Feature 001 - Database foundation**: `photos`, `events`, and `guest_sessions`
  entities and their existing identifiers/relationships.
- **Feature 002 - Authentication & RBAC**: Guest-scoped session identity and
  authenticated Host identity.
- **Feature 004 - Session & Event Management**: Event ownership, active/locked/
  archived state, soft deletion, and schedule rules.
- **Feature 007 - Photo Editor**: Provides the completed image and its layout/editor
  metadata and owns the shared photo-persistence pipeline. Feature 008 adds
  authorization, Event-scoped album visibility, and approved-photo update
  requirements without adding a second pipeline. Select or consolidate the existing
  photo submission routes during planning; Feature 007 is not modified.
- **Feature 009 - Sharing & Download**: Depends on persisted photo metadata and
  authorized Event album data from this feature.
- **Feature 010 - Admin & Moderation**: Depends on photo moderation status and photo
  metadata from this feature; it owns moderation decisions, while this feature owns
  the approved-photo notification when an approval is committed.
- **Project constraints**: Cloudinary is the remote image store, PostgreSQL is the
  metadata system of record, and Socket.IO is the project's real-time event channel.
