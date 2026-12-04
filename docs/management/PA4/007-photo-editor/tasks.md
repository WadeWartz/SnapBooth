---
description: "Task list for Functional Group 6: Photo Editor"
---

# Tasks: Photo Editor and Final Photo Persistence

**Input**: `spec.md`, `plan.md`

## Phase 1: Cloud Photo Persistence
- [X] T001 Validate image data URLs, MIME types, decoded image content, and size.
- [X] T002 Upload final image bytes to configured Cloudinary storage.
- [X] T003 Persist remote URLs, layout, and canvas metadata against the requested event.
- [X] T004 Reject missing event targets and cloud-storage failures without creating photo rows.
- [X] T005 Add generated API test cases for success, invalid image, missing event, and upload failure.

## Phase 2: Capture and Editor UI
- [X] T006 Capture the selected layout's required number of shots and support full-session retake.
- [X] T007 Compose single, 2x2, four-photo strip, and polaroid layouts.
- [X] T008 Apply the optional selected frame and original/warm/monochrome editor presets.
- [X] T009 Add final-image download and save to the event album.
- [X] T010 Verify layout/frame/filter metadata handoff to the photo API.

## Phase 3: Verification
- [X] T011 Run targeted backend tests and frontend production build.
- [X] T012 Document Cloudinary configuration and feature endpoints.
- [ ] T013 Record narrated demo, upload to YouTube as Unlisted/Public, and add the URL to the PA4 submission.
