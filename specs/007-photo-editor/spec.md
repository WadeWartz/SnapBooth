# Feature Specification: Photo Editor and Final Photo Persistence

**Feature Branch**: `007-photo-editor`
**Created**: 2026-11-30
**Status**: Ready for Implementation
**Functional Group**: 6 - Photo Editor

## User Scenarios & Testing

### User Story 1 - Capture a Layout Composition (Priority: P1)
As an event guest, I want to capture the number of pictures required by my selected layout and preview them together so that I can retake the session or edit the final composition.

**Independent Test**: Select single, 2x2, or four-photo strip, capture the required shots, and verify the editor receives one composed image.

**Acceptance Scenarios**:
1. **Given** a single layout, **When** a guest completes a countdown, **Then** one image enters the editor.
2. **Given** a four-photo layout, **When** a guest captures four images, **Then** all four are composed in the selected arrangement.
3. **Given** an incomplete multi-shot session, **When** the guest retakes, **Then** all temporary captures are discarded and the camera flow restarts.

### User Story 2 - Edit the Photo (Priority: P1)
As an event guest, I want to preview the composed image and apply simple visual treatments before saving so that I can personalize the final output.

**Independent Test**: Apply each editor preset, verify the preview updates, and verify the saved image is the edited canvas export.

**Acceptance Scenarios**:
1. **Given** a composed image, **When** the guest selects original, warm, or monochrome, **Then** the editor preview reflects that selection.
2. **Given** a selected frame, **When** the output is composed, **Then** the frame is rendered over the layout in the exported image.
3. **Given** an edited preview, **When** the guest downloads it, **Then** the browser downloads the composed image.

### User Story 3 - Persist the Final Photo (Priority: P1)
As an event guest, I want the exported image stored in cloud storage and its metadata saved to PostgreSQL so that it remains in the event album after the session ends.

**Independent Test**: Submit a valid edited image with event code, layout, and editor metadata; verify a Cloudinary upload is requested and the resulting URLs and metadata are persisted in the `photos` row.

**Acceptance Scenarios**:
1. **Given** a valid edited JPEG data URL, **When** the guest saves, **Then** the backend uploads image bytes to Cloudinary and stores Cloudinary URLs and metadata in PostgreSQL.
2. **Given** malformed, unsupported, or oversized image input, **When** the guest saves, **Then** the API rejects it and creates no photo row.
3. **Given** Cloudinary is not configured or its upload fails, **When** the guest saves, **Then** the API returns an explicit failure and does not report success.
4. **Given** a valid event code, **When** the guest saves, **Then** the photo belongs to that event and is available in its album.

## Edge Cases
- Invalid base64 and non-image bytes are rejected.
- Image payloads over the documented limit are rejected before cloud upload.
- Missing Cloudinary configuration returns a service-unavailable error; placeholder URLs are not accepted as successful uploads.
- A missing event code/ID must not silently select an unrelated event.
- Cloud upload errors are surfaced and do not create a database record.

## Functional Requirements
- **FR-001**: The frontend MUST support capture count based on the selected layout.
- **FR-002**: The frontend MUST compose images into the selected layout and overlay the chosen frame.
- **FR-003**: The editor MUST provide original, warm, and monochrome preview/export treatments.
- **FR-004**: The editor MUST allow users to retake the capture session or download the final composition.
- **FR-005**: `POST /api/v1/photos` MUST accept an edited image data URL and validate its encoding, media type, decoded image content, and size.
- **FR-006**: The backend MUST upload final image bytes to Cloudinary and store only cloud URLs and photo metadata in PostgreSQL.
- **FR-007**: Photo persistence MUST use the requested valid event identifier; it MUST NOT fall back to another event.
- **FR-008**: The database record MUST store layout and editor/frame metadata in existing photo columns.
- **FR-009**: Cloudinary configuration/upload failures MUST return an explicit API error and MUST NOT create a success response.

## Key Entities
- **Edited Photo**: Final image URL, thumbnail URL, event, uploader, selected layout, editor metadata, and creation time.
- **Editor Metadata**: Filter preset and optional frame asset ID associated with a photo.

## Success Criteria
- **SC-001**: The selected layout produces the expected number and arrangement of captures.
- **SC-002**: Each editor preset is represented in the final canvas export.
- **SC-003**: A successful save records remote Cloudinary URLs in PostgreSQL and can be retrieved through the event album API.
- **SC-004**: Invalid payloads and cloud-storage failures create no photo records.

## Assumptions
- Existing Cloudinary credentials are configured in the backend environment for real uploads.
- The existing `photos.canvas_metadata` JSONB column is used for filter/frame metadata.
- A browser canvas export is submitted as a JPEG data URL.
