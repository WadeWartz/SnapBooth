# Technical Plan: 3.4 Camera Capture & Photo Persistence

**Feature**: `005-camera-capture`  
**Input**: `spec.md`, `data-model.md`, `contracts/photos-api.md`  
**Status**: Approved

---

## 1. Architecture & Data Flow

```mermaid
sequenceDiagram
    autonumber
    actor Guest as Event Guest
    participant UI as React Frontend (CameraCapture)
    participant API as FastAPI Backend (/api/v1/photos)
    participant DB as PostgreSQL (photos table)

    Guest->>UI: Input nickname & click "Bắt đầu chụp"
    UI->>UI: Request camera permission via navigator.mediaDevices.getUserMedia()
    UI->>Guest: Display live camera stream (with mirror toggle)
    Guest->>UI: Choose countdown (3s) & click "Chụp ảnh"
    UI->>UI: Animate countdown (3, 2, 1) & flash screen
    UI->>UI: Capture video frame to HTML5 Canvas
    UI->>Guest: Render preview screen with "Chụp lại" or "Lưu vào album"
    Guest->>UI: Click "Lưu vào album"
    UI->>API: POST /api/v1/photos { event_code, uploader_name, image_data }
    API->>DB: INSERT INTO photos (id, event_id, uploader_name, image_url, ...)
    DB-->>API: Row created successfully
    API-->>UI: 201 Created { success: true, data: PhotoRead }
    UI->>Guest: Display success toast & append photo to live Event Album
```

---

## 2. Technical Stack Breakdown

### Frontend:
- **WebRTC API**: `navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 1280 } } })`.
- **HTML5 Canvas**: Frame drawing via `canvas.getContext('2d').drawImage(videoElement, 0, 0, width, height)`.
- **State Management**: React state hooks (`stream`, `countdown`, `isCounting`, `capturedPhoto`, `mirrorMode`, `saving`).
- **Data URL Generation**: `canvas.toDataURL('image/jpeg', 0.85)`.

### Backend:
- **Framework**: FastAPI with async route handlers.
- **ORM / Persistence**: SQLAlchemy 2.0 with PostgreSQL `asyncpg` driver.
- **Envelope Standard**: Uniform `success_response(data=..., message=..., status_code=201)`.
- **Data Validation**: Pydantic v2 schemas (`PhotoCreateRequest`, `PhotoRead`).

---

## 3. Constitution & Rule Compliance

1. **Uniform API Response**: Standardized `{ success: true, data: ..., message: ... }` JSON envelope used across all endpoints.
2. **Async Operations**: Database writes and queries execute purely via `async def` and `await session.commit()`.
3. **Database Integrity**: Photos linked via foreign key to `events.id`, indexed on `(event_id, status, created_at)`.
4. **Clean Code**: Strict typing in TypeScript without `any`; Pydantic models for incoming and outgoing payloads.
