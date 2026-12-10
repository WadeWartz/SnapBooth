# Feature Specification: Sharing & Bulk ZIP Download

**Feature Branch**: `[009-sharing-bulk-download]`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Create a new Feature 009 for individual approved Event Album photo downloads by same-Event Guests and owning Hosts, plus full album ZIP downloads by owning Hosts. Keep UC04 personal photo export separate."

## Clarifications

### Session 2026-12-08

- Q: For individual downloads of photos already in an Event album, who should the Backend authorize under Feature 009, separate from a Guest downloading their own edited photo under UC04? → A: A same-Event Guest and the owning Host may download one approved photo from the Event Album; only the owning Host may download the full ZIP. UC04 Guest personal export remains a separate flow.
- Q: Which photos should the owning Host's Feature 009 ZIP archive contain: only approved photos, or every non-deleted photo visible in the Host album? → A: Include only approved, non-deleted photos in the ZIP archive; pending, rejected, hidden, and soft-deleted photos remain excluded even though the Host can review non-deleted moderation statuses in the Feature 008 album.
- Q: Should Feature 009 downloads preserve each saved final photo at its stored pixel dimensions and image format, or standardize all layouts to 1200x3600 pixels at 300 DPI? → A: Preserve each stored final image's format and pixel dimensions without resizing or re-encoding. Apply the 1200x3600-pixel, 300-DPI target only where that is already the layout's defined stored output.
- Q: How should the Backend represent successful file downloads while keeping failures in the project's standard sanitized error format? → A: Return the file directly on success with file-identifying response metadata; use the standard sanitized error format when a download cannot start.
- Q: For archives with more than 500 approved photos, should the download start automatically when preparation finishes, or should the Host start it after seeing that it is ready? → A: Show progress and automatically start the download when preparation is complete, matching PA3 UC08 Alt 4a.
- Q: For archives with more than 500 approved photos, what progress measure should the Host see while the archive is being prepared? → A: Show queued, preparing, and ready states and the count of eligible photos processed out of the total; do not provide an ETA.
- Q: If a large album download is interrupted, how long should the Host be able to resume that same download? → A: Resume only while the original transient archive operation remains available; after its cleanup, the Host must start a new request.
- Q: Once a large archive is ready, how long should it remain available for the Host to download? → A: The archive is available only during the current transient operation and is released after completion, failure, or abandonment; a later attempt starts a new request.
- Q: Since the project documents do not establish numeric completion-time, concurrency, or memory targets for large album downloads, how should Feature 009 handle those boundaries? → A: Keep documented business behavior and the >500-photo threshold in the specification; `/speckit-plan` must establish and justify measurable performance and resource boundaries for the intended hosting environment and define how they will be validated before implementation.
- Q: For archives exceeding 500 photos, what does automatically starting the download mean when a browser requires a client request to begin file transfer? → A: The Backend starts ZIP generation automatically and exposes the archive when ready; the Host client automatically requests the file route. Feature 009 remains Backend-only and does not implement the client trigger.
- Q: After the Backend accepts an archive operation with HTTP 202, how should the Host learn that generation later failed? → A: Initial validation or admission failures before acceptance use the standard sanitized error response. After acceptance, the status route returns HTTP 200 with a failed state and sanitized failure code and message while the transient operation record remains available; requesting its file returns a sanitized HTTP 409, and an expired or unavailable operation returns a non-disclosing HTTP 404. Failure details must not expose provider or server information.
- Q: For large archives, should `processed_photos` count completed source retrieval attempts or only photos successfully included in the ZIP? → A: Count each completed retrieval attempt, including skipped sources, against the approved, non-deleted `total_photos`; increment `skipped_photos` for omitted sources. If some sources are included, the operation becomes ready and partial; if none can be included, it becomes failed.
- Q: Must the Host be able to observe each queued, preparing, ready, and failed state transition, or is it enough for status requests to query only the current state? → A: The Host must be able to observe each applicable state transition while the transient operation remains available; the planning phase will choose how to deliver or retain those transitions.
- Q: Is the exact intended deployment configuration for Feature 009 available to establish numeric resource limits? → A: No; the configuration is unknown. Do not invent limits. Define benchmark methodology and capacity gates during planning, then determine and approve numeric limits by benchmarking the confirmed deployment before production release. Include 500- and 501-photo albums, larger aggregate source sizes, concurrent operations, and impact on normal Event service.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Download an Individual Event Photo (Priority: P1)

As a Guest with access to an Event album or the Host who owns that Event, I want to download one approved photo from the album so that I can keep that photo outside the album.

**Why this priority**: Individual Event Album downloads let authorized viewers keep a selected approved photo, while Guest personal-photo export remains a separate UC04 flow.

**Independent Test**: Authenticate as a same-Event Guest and as the owning Host in separate runs, request an approved photo, and verify each receives that photo's stored original.

**Acceptance Scenarios**:

1. **Given** an authenticated Guest with a valid credential scoped to an eligible Event, or the Host who owns that Event, and an approved, non-deleted photo belonging to it, **When** they request that photo's download, **Then** the Backend returns that photo as a downloadable file without substituting another photo or reducing the stored image quality.
2. **Given** a Guest whose credential is scoped to a different Event, a Host who does not own the Event, or an unauthenticated caller, **When** they request a photo download, **Then** access is denied and no photo content or media location is disclosed.
3. **Given** a photo that does not belong to the requested Event, is unknown, or has been soft-deleted, **When** an authorized user requests its download, **Then** no photo content is returned and the response does not disclose protected photo data.
4. **Given** a Guest exporting their own newly edited photostrip before or separately from Event Album access, **When** they use the personal export flow, **Then** that flow remains governed by UC04 and is not treated as an Event Album download in Feature 009.

---

### User Story 2 - Download an Event Album (Priority: P1)

As an authorized Host, I want to download the approved photos in an Event album together as one archive so that I can keep the Event's available album without downloading each photo separately.

**Why this priority**: A single archive provides an efficient way for an Event owner to retrieve a collection of photos.

**Independent Test**: Create an Event with approved, pending, rejected, hidden, and soft-deleted photos; authenticate as its Host; download the archive; and verify that it contains each eligible photo for that Event once and excludes ineligible or cross-Event photos.

**Acceptance Scenarios**:

1. **Given** an authenticated Host who owns a non-deleted Event with approved, non-deleted photos, **When** the Host requests the album download, **Then** the Backend returns one downloadable archive containing each eligible photo from that Event once.
2. **Given** photos in pending, rejected, hidden, or soft-deleted states, **When** the Host requests the archive, **Then** those photos are excluded from the archive, consistent with PA3 UC08 BR-08.1.
3. **Given** a Host who does not own the Event, **When** they request its archive, **Then** access is denied and no photo content or media locations are disclosed.
4. **Given** a Guest or unauthenticated caller, **When** they request an album archive, **Then** the Backend denies the request.
5. **Given** an Event with no eligible photos, **When** its Host requests the archive, **Then** the Backend returns a clear empty-album outcome rather than a misleading successful archive.

---

### User Story 3 - Complete or Recover a Large Album Download (Priority: P2)

As a Host downloading a large Event album, I want clear progress and recovery behavior so that I can complete the download without disrupting normal Event service.

**Why this priority**: Large archives involve more media and longer transfers, so Hosts need an understandable outcome when preparation or transfer takes longer or an individual source photo is unavailable.

**Independent Test**: Exercise an album above the existing 500-approved-photo threshold, interrupt a transfer, and simulate an unavailable source image; verify progress/recovery behavior and that successful archive entries remain Event-scoped.

**Acceptance Scenarios**:

1. **Given** an Event with more than 500 approved photos, **When** its Host requests an archive, **Then** the Backend starts generation automatically, the Host can observe the queued, preparing, and ready transitions and completed retrieval attempts out of the approved, non-deleted total without an ETA, and the Host client automatically requests the file when the archive is ready.
2. **Given** one or more eligible source photos cannot be retrieved while an archive is prepared, **When** the retrieval attempts complete, **Then** each attempt, including skipped sources, counts as processed and each omitted source increments the skipped count; if other eligible photos are included, the archive is ready and reported as partial, and if none can be included the operation is failed.
3. **Given** a network interruption during an archive transfer while its transient archive operation remains available, **When** the Host resumes the download, **Then** the system supports continuing the transfer without requiring the Host to restart the entire operation; after cleanup, the Host must start a new request.
4. **Given** a download finishes, fails, or is abandoned, **When** that transient operation ends, **Then** the archive is no longer available, its resources are released, and no persistent archive copy is retained by the application.
5. **Given** an archive operation was accepted but generation later fails, **When** its Host reads the status or requests its file, **Then** the Host can observe the failed state and sanitized failure code and message, the file request returns a sanitized error, and an expired or unavailable operation returns a non-disclosing not-found response.

## Scope & Compatibility Boundaries

- Feature 009 specifies Backend behavior for same-Event Guest and owning-Host individual photo downloads and owning-Host album archive downloads. It does not implement frontend screens or change frontend source code.
- A same-Event Guest may download one approved photo from the Event Album, and the owning Host may do the same; only the owning Host may download the full album archive. A Guest's personal export under UC04 is separate.
- The Backend download contract must be consumable by the existing Host client and deliver a file, not merely metadata or a link that bypasses Event authorization. Exact routes and transport mechanics are for planning.
- Guest access to album reads remains governed by Feature 008. This feature adds an individual-photo download for approved album photos without changing album-read permissions.
- Event creation, photo upload/persistence, album browsing, moderation decisions, and public share-link creation are outside this feature.
- Explicit Host cancellation of an archive operation is out of scope; no cancellation endpoint is required. Existing transient cleanup still applies when an operation completes, fails, is abandoned or expires, or the application shuts down.

### Edge Cases

- Missing, invalid, or expired credentials must not return media; a Guest credential must be scoped to the requested Event.
- A Host's valid credentials do not authorize downloads from an Event owned by another Host.
- A Guest's valid credential for one Event does not authorize an individual photo download from another Event.
- A photo identifier from another Event, a soft-deleted photo, or a photo under an unknown or soft-deleted Event must not return media.
- An Event with no approved, non-deleted photos has no archive content; the Host receives a clear empty-album outcome.
- An individual source photo may be unavailable even when its metadata exists. The archive follows the existing documented partial-download behavior: skip the unavailable item, include remaining available items, and inform the Host.
- A failed download must not return a response that appears to be a complete successful file.
- If initial validation or admission fails before an archive operation is accepted, the Backend returns the standard sanitized error response. If generation fails after acceptance, the Host can read a sanitized failed state while the transient operation record remains available; the failed operation's file route returns a sanitized conflict, and an expired or unavailable operation returns a non-disclosing not-found response.
- Large or interrupted downloads must not leave persistent archive copies or consume resources indefinitely.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Backend MUST authorize an individual-photo download for either a valid Guest credential scoped to the photo's Event or the Host who owns that Event. The Backend MUST require the owning Host for an album-archive download.
- **FR-002**: The Backend MUST verify Event ownership for Host downloads and same-Event credential scope for Guest individual-photo downloads; it MUST reject cross-Event and non-owner requests.
- **FR-003**: The Backend MUST verify that an individually requested photo belongs to the authorized Event and is approved and not soft-deleted before returning its content. Guest access MUST also follow Feature 008's eligible Event-read states and soft-deletion rules.
- **FR-004**: A successful individual-photo download MUST return the requested stored original as a downloadable file and MUST NOT silently substitute a different image or reduce its stored image quality.
- **FR-005**: An album archive MUST contain each approved, non-deleted photo belonging to the authorized Event once, and MUST exclude photos from other Events and photos that are pending, rejected, hidden, or soft-deleted.
- **FR-006**: The Backend MUST return an album archive directly as downloadable file content and identify it as an archive to the client. A successful response MUST NOT return only JSON metadata or a public media URL.
- **FR-007**: Successful downloads MUST return the file directly with its correct media type and attachment filename. Failures during initial validation or admission MUST return the project's standard sanitized error format. If archive generation fails after the operation is accepted, its status MUST report a failed state with a sanitized failure code and message while the transient operation record remains available; requesting that operation's file MUST return a sanitized `409 Conflict`. An expired or unavailable operation MUST return a non-disclosing `404 Not Found`. No error response may include provider details, server paths, credentials, or unauthorized media locations.
- **FR-008**: If the Event has no eligible photos, the Backend MUST report a clear empty-album outcome and MUST NOT report that a usable archive was successfully delivered.
- **FR-009**: If one or more eligible source photos cannot be retrieved during archive preparation, the Backend MUST omit unavailable entries, increment `skipped_photos` for each omitted source, include the remaining retrievable eligible photos, and inform the Host that the archive is partial. Each completed source retrieval attempt, including a skipped attempt, MUST increment `processed_photos`; `total_photos` remains the approved, non-deleted photo count captured for the operation. If no eligible content can be included after retrieval attempts, the operation MUST fail rather than return a success-shaped unusable archive; an album with no eligible photos before generation follows the clear empty-album outcome in FR-008. A generation failure after operation acceptance MUST be exposed through the sanitized failed-operation status defined in FR-007.
- **FR-010**: For archives exceeding 500 eligible photos, the Backend MUST start archive generation automatically after accepting the Host's request and the Host MUST be able to observe each applicable queued, preparing, ready, and failed state transition while the transient operation remains available. The operation MUST expose the count of completed source retrieval attempts out of the approved, non-deleted total; skipped attempts count as processed and MUST increment `skipped_photos`. The Backend MUST NOT provide an ETA. When the Backend reports the archive ready, the Host client MUST automatically request the file route to trigger the browser download. Feature 009 specifies Backend behavior and does not implement frontend code.
- **FR-011**: The Backend MUST support resuming an interrupted archive download only while its original transient archive operation remains available. After that operation is cleaned up, the Host MUST start a new request.
- **FR-012**: The Backend MUST make a generated archive available only during its current transient operation. After completion, failure, or abandonment, the archive MUST no longer be available, its transient resources MUST be released, and no persistent archive copy MUST be retained.
- **FR-013**: Successful file delivery MUST preserve each stored final image's format, pixel dimensions, and image content without resizing or re-encoding. The 1200x3600-pixel, 300-DPI target applies only where that is already the layout's defined stored output; downloads MUST NOT force that target onto other layouts.
- **FR-014**: Download authorization and file delivery MUST remain compatible with existing Host authentication, Event ownership, and Guest Event-scoped credentials. This feature MUST NOT change Feature 008 album-read permissions or introduce public share links.

### Key Entities

- **Event**: Existing Host-owned event whose non-deleted state and ownership determine whether a download is authorized.
- **Photo**: Existing event-associated image and moderation record. Its Event association, approval state, deletion state, stored media, and print-ready quality determine whether it is eligible for download.
- **Download Operation**: A transient request by an authorized same-Event Guest or owning Host to retrieve one eligible Photo, or by the owning Host to retrieve an archive of eligible photos for one Event; it is not a new persistent business record unless a later planning decision establishes a required audit record.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of unauthenticated, invalid-credential, cross-Event Guest, non-owner Host, and Guest bulk-archive requests are denied without returning photo content or unauthorized media locations.
- **SC-002**: 100% of successful individual downloads return only the requested approved, non-deleted photo belonging to the Guest's Event or the owning Host's Event.
- **SC-003**: 100% of complete archives contain each eligible approved, non-deleted photo from the requested Event exactly once and contain zero photos from another Event or any excluded moderation/deletion state.
- **SC-004**: For an archive with more than 500 eligible photos, 100% of requests allow the Host to observe each applicable queued, preparing, ready, and failed state transition while the operation remains available, and expose completed-retrieval-attempt/total photo counts without an ETA; skipped attempts count as processed and increment the skipped count. Generation starts automatically after the request is accepted, the Host client automatically requests the file when ready, and interrupted transfers can be resumed without restarting from the beginning while the original transient archive operation remains available.
- **SC-005**: 100% of simulated source-photo retrieval failures are disclosed as partial or failed outcomes; no incomplete archive is represented as complete. A post-acceptance generation failure is reported through a sanitized failed operation status, its file route returns a sanitized conflict, and an expired or unavailable operation returns a non-disclosing not-found response.
- **SC-006**: 100% of completed, failed, or abandoned download operations make the archive unavailable, release transient resources, and leave no persistent archive copy.
- **SC-007**: 100% of downloaded individual photos and archive entries retain the stored final image's format, pixel dimensions, and image content; no layout is resized or re-encoded to satisfy a different layout's output target.
- **SC-008**: 100% of successful downloads deliver file content with a correct media type and attachment filename, while failures before delivery use the standard sanitized error format.

## Assumptions

- Existing Feature 002 authentication supplies a verifiable Host identity, and Feature 004 supplies Event ownership and soft-deletion state.
- Feature 008 supplies Event-scoped photo records and moderation/deletion state. The owning Host can read all non-deleted moderation statuses, but the clarified Feature 009 ZIP rule limits archive contents to approved, non-deleted photos.
- For individual Event Album downloads, a same-Event Guest and the owning Host are authorized; a full album archive is restricted to the owning Host. Guest personal-photo export is a separate UC04 flow.
- Source media remains managed by the existing photo-storage workflow; this feature defines download outcomes and authorization, not the media retrieval mechanism.
- Existing project documentation sets the large-album threshold at more than 500 approved photos and a 1200x3600-pixel, 300-DPI target where that is already the layout's defined stored output.

## Open Decisions

- **Large-download capacity gate**: The exact intended hosting configuration and numeric completion-time, concurrency, memory, and resource boundaries are not available. Do not invent values. Before implementation, `/speckit-plan` must define benchmark methodology, measurements, and the capacity gate. Determine and approve deployment-specific numeric limits through benchmarks before production release, covering 500 and 501 approved photos, larger aggregate source sizes, concurrent operations, and impact on normal Event service. Preserve the documented more-than-500-photo progress behavior and the business expectation that large downloads do not disrupt normal Event service.
