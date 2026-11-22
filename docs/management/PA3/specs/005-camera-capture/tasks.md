---
description: "Task list for 3.4 Camera Capture & Photo Persistence"
---

# Tasks: 3.4 Camera Capture & Photo Persistence

**Feature Branch**: `feature/camera-capture`  
**Input**: Documents from `/specs/005-camera-capture/` (`spec.md`, `plan.md`, `data-model.md`, `contracts/photos-api.md`)  
**Prerequisites**: `001-setup-database` (Database connection and base schemas active)

---

## Format: `[ID] [P?] [Story] Description`
- **[P]**: Can run in parallel
- **[Story]**: Associated user story (`[US1]`, `[US2]`, `[US3]`)

---

## Phase 1: Backend Schemas & Database Persistence Setup

- [X] T001 [P] [US3] Create Pydantic validation schemas (`PhotoCreateRequest`, `PhotoRead`, `PhotoListResponse`) in `src/backend/app/schemas/photo.py`
- [X] T002 [US3] Verify ORM model for table `photos` in `src/backend/app/models/photo.py` and register export in `src/backend/app/models/__init__.py`
- [X] T002b [US3] Create dedicated database migration for photos table in `src/backend/migrations/versions/003_create_photos_table.py` (decoupling from initial baseline)
- [X] T003 [US3] Implement photo persistence service functions (`create_photo`, `get_photos_by_event`) in `src/backend/app/services/photo_service.py`

---

## Phase 2: Backend API Endpoints & Routing

- [X] T004 [US3] Implement photo router with `POST /api/v1/photos` and `GET /api/v1/photos/event/{event_id_or_code}` in `src/backend/app/api/v1/photos.py`
- [X] T005 [US3] Mount `photos.router` into unified `api_v1_router` in `src/backend/app/api/v1/router.py`

---

## Phase 3: Frontend Camera Component & WebRTC Integration

- [X] T006 [P] [US1] Create frontend API service module (`uploadPhoto`, `fetchEventPhotos`) in `src/frontend/src/features/camera/api.ts`
- [X] T007 [US1] Implement in-browser camera stream with mirror toggle using `navigator.mediaDevices.getUserMedia` in `src/frontend/src/features/camera/CameraCapture.tsx`
- [X] T008 [US2] Implement customizable countdown timer (3s/5s/10s), screen flash animation, and HTML5 Canvas frame snapshot in `src/frontend/src/features/camera/CameraCapture.tsx`
- [X] T009 [US3] Implement photo review screen with "Chụp lại" (Retake) and "Lưu vào album" (Save to Album) workflows
- [X] T010 [US3] Integrate `CameraCapture` component and real-time album photos into `src/frontend/src/features/events/EventPage.tsx`

---

## Phase 4: Full-Stack Verification & Demonstration Readiness

- [X] T011 Verify end-to-end capture flow: Web Camera -> Canvas Snapshot -> POST /api/v1/photos -> PostgreSQL `photos` table insertion
- [X] T012 Ensure database persistence verification query: `SELECT id, event_id, uploader_name, created_at FROM photos ORDER BY created_at DESC;`
