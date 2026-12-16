# Feature Specification: 3.4 Camera Capture & Photo Persistence

**Feature Branch**: `feature/camera-capture`  
**Created**: 2026-11-18  
**Status**: Ready for Implementation  
**Functional Group**: 3.4 Camera Capture (and 5.4 in PA2 Vision Document)

---

## 1. Executive Summary

This specification governs the full-stack implementation of **Functional Group 3.4 (Camera Capture)** for the SnapBooth platform. It enables event attendees (Guests) to access an authentic in-browser digital photobooth experience: streaming live video through their device camera, toggling mirror reflection, triggering a timed countdown (3s/5s/10s), capturing high-resolution photo frames via HTML5 Canvas, previewing/retaking shots, and persisting composite photo captures directly into the event's PostgreSQL database via a secure FastAPI REST endpoint.

---

## 2. User Scenarios & Acceptance Criteria *(mandatory)*

### User Story 1 - Live Camera Stream & Mirror Preview (Priority: P1)
As an event guest, I want to view a real-time live camera feed with an optional mirror mode toggle directly on my browser, so that I can frame myself and my friends before taking photos without installing any native mobile applications.

- **Given** a guest navigating to the event page `/e/:code` with a chosen nickname,
- **When** they click "Bắt đầu chụp" (Start Camera),
- **Then** the browser requests camera permissions via `navigator.mediaDevices.getUserMedia({ video: true })` and renders a live, smooth video stream with mirror mode enabled by default.
- **When** they toggle the "Lật gương" (Mirror) button,
- **Then** the video display inverts horizontally in real-time.

---

### User Story 2 - Timed Countdown & Frame Capture (Priority: P1)
As an event guest, I want to select a countdown timer (3s, 5s, 10s) and see an animated countdown on top of the live camera view, so that everyone has time to pose before the photo is captured.

- **Given** an active camera stream,
- **When** the guest selects a countdown duration (e.g. 3s) and clicks the "Chụp ảnh" (Snap) button,
- **Then** the system initiates a synchronized visual countdown (3... 2... 1...) and disables controls during the countdown.
- **When** the countdown reaches zero,
- **Then** the video frame is instantly captured onto an HTML5 Canvas, accompanied by a visual flash animation, and presented in a preview review view.

---

### User Story 3 - Shot Review, Retake & Database Persistence (Priority: P1)
As an event guest, I want to review the captured photo, have the option to discard and retake it if unsatisfied, or save it so that it is permanently persisted to the event's album in the database.

- **Given** a captured photo in the preview screen,
- **When** the guest clicks "Chụp lại" (Retake),
- **Then** the captured frame is discarded and the live camera stream resumes immediately.
- **When** the guest clicks "Lưu vào album" (Save to Album),
- **Then** the system sends the image data along with event ID and uploader nickname to `POST /api/v1/photos`, creates a persistent record in the PostgreSQL `photos` table, and displays the saved photo in the event album grid.

---

## 3. Edge Cases & Constraints

1. **Camera Permission Denied**: If the user denies browser camera access, the UI must display a clear, friendly error alert guiding them to enable camera permissions in browser settings.
2. **Missing Nickname**: Guests must provide a display name before opening camera capture; fallback to randomized guest nickname if left empty.
3. **Database Persistence Integrity**: Photo entries MUST reference a valid `event_id` in the `events` table (e.g., the default seeded event `DEMO2026`).
4. **Zero Local Disk Policy**: Image payloads are transferred and stored safely with standardized base64/data URLs or CDN URLs without writing temporary unmanaged files to server local disk.

---

## 4. Functional Requirements

- **FR-001**: System MUST provide a responsive in-browser camera preview utilizing standard WebRTC `navigator.mediaDevices.getUserMedia`.
- **FR-002**: System MUST support configurable countdown intervals (3 seconds, 5 seconds, 10 seconds).
- **FR-003**: System MUST provide an instant retake mechanism allowing users to retake unsatisfactory shots before saving.
- **FR-004**: System MUST expose a FastAPI endpoint `POST /api/v1/photos` accepting photo capture payloads and storing records in PostgreSQL.
- **FR-005**: System MUST expose a FastAPI endpoint `GET /api/v1/photos/event/{event_id}` returning all active photos for that event.
- **FR-006**: System MUST persist photo metadata (`id`, `event_id`, `uploader_name`, `image_url`, `thumbnail_url`, `layout_type`, `created_at`) into the `photos` table.
