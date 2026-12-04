# Feature Specification: Layout & Frame Selection

**Feature Branch**: `006-layout-frame-selection`
**Created**: 2026-11-30
**Status**: Ready for Implementation
**Functional Group**: 5 - Layout & Frame Selection

## User Scenarios & Testing

### User Story 1 - Choose a Photo Layout (Priority: P1)
As an event guest, I want to choose a single photo, a 2x2 grid, or a four-photo strip before taking pictures so that the final composition matches the occasion.

**Independent Test**: Open the event studio, select each layout, and verify its name and required number of captures are shown before starting the camera.

**Acceptance Scenarios**:
1. **Given** an event page, **When** a guest opens the studio, **Then** the app loads supported layout metadata from the API.
2. **Given** a selected 2x2 grid or four-photo strip, **When** the selection is confirmed, **Then** the camera workflow requests four captures and retains the selected layout.
3. **Given** a selected single-photo layout, **When** the selection is confirmed, **Then** the camera workflow requests one capture.

### User Story 2 - Select a Themed Frame (Priority: P1)
As an event guest, I want to select an available wedding, birthday, Tet, or other themed frame so that my final photo has a personal decoration.

**Independent Test**: Seed active frame assets, load the selector, and verify that the frame name, preview URL, theme, and selected frame ID are available to the editor.

**Acceptance Scenarios**:
1. **Given** active frame assets in PostgreSQL, **When** the guest opens frame selection, **Then** only active assets of type `frame` are returned with original and preview URLs.
2. **Given** a selected frame, **When** the guest continues into capture, **Then** the selected frame is composited over the final layout.
3. **Given** no active frames, **When** the selector loads, **Then** the guest can continue without a frame.

### User Story 3 - Hand Off a Studio Selection (Priority: P1)
As an event guest, I want layout and frame choices to follow me into the editor so that the output I save matches my selection.

**Independent Test**: Select a layout and frame, complete the capture/editor workflow, and verify the saved photo records the layout and frame metadata.

**Acceptance Scenarios**:
1. **Given** selected layout and frame, **When** the photo is composed, **Then** the editor displays the composed result and selected layout.
2. **Given** a completed photo, **When** the guest saves it, **Then** the layout and frame identifiers are present in persisted photo metadata.

## Edge Cases
- Inactive or non-frame assets must not be offered.
- An asset with no preview URL uses its original image URL for the selector.
- API failure is shown to the guest; it must not silently substitute fake frame data.
- A frame image that cannot load is reported and does not create a success-shaped save.

## Functional Requirements
- **FR-001**: System MUST expose `GET /api/v1/frames` and the compatibility route `GET /api/frames`, querying active `Asset` rows of type `frame`.
- **FR-002**: Frame responses MUST include asset ID, name, file URL, preview URL, and theme tags.
- **FR-003**: System MUST expose layout metadata through `GET /api/v1/layouts` and `GET /api/layouts`.
- **FR-004**: Supported layouts MUST include `single`, `2x2`, `1x4`, and `polaroid`, with a display name, capture count, and output dimensions.
- **FR-005**: The frontend MUST allow a guest to choose a layout and optional frame before opening the camera.
- **FR-006**: The chosen layout and frame MUST be handed into the camera/editor workflow and saved as photo metadata.
- **FR-007**: Frame selection MUST remain optional when no frame assets are available.

## Key Entities
- **Frame Asset**: Active `Asset` of type `frame`, with stable ID, display name, Cloudinary URL, preview URL, and theme tags.
- **Layout Definition**: A supported composition identifier and its capture count/output geometry.
- **Studio Selection**: The chosen layout and optional frame asset ID for one photo session.

## Success Criteria
- **SC-001**: A guest can retrieve available layouts and frames from the API without authentication.
- **SC-002**: A guest can choose a supported layout and optional frame before capture.
- **SC-003**: Layout and frame selections are visible in the editor and are persisted with the saved photo.
- **SC-004**: Inactive/non-frame assets never appear in the frame picker.

## Assumptions
- PostgreSQL `assets` is the authoritative catalogue for frames; no new frame table is needed.
- Layout definitions are application metadata and do not require database rows.
- Existing Cloudinary URLs are publicly readable and can be loaded by the browser.
