# Phase 1 API Contracts: Photobooth Session & Event Management (SB-63)

**Base Path**: `/api/v1/events`  
**Content-Type**: `application/json`  
**Standard Response Envelope** (Constitution Section 4.1 Rule 5):
```json
{
  "success": true,
  "data": {},
  "message": "Operation completed successfully"
}
```
**Standard Error Envelope**:
```json
{
  "success": false,
  "data": null,
  "message": "Human-readable error description"
}
```

---

## 1. Host & Admin Event Management Endpoints

### 1.1 Create Photobooth Event
- **Endpoint**: `POST /api/v1/events`
- **Access**: Authenticated `Host` or `Admin` (`Depends(require_host)`)
- **Request Body**:
  ```json
  {
    "title": "Đám Cưới Duy & Trang",
    "description": "Chụp ảnh kỷ niệm ngày vui cùng tụi mình nhé!",
    "status": "draft",
    "is_moderated": true,
    "countdown_sec": 5,
    "allowed_layouts": ["1x4", "2x2", "polaroid"],
    "start_time": "2026-11-15T10:00:00Z",
    "end_time": "2026-11-15T22:00:00Z"
  }
  ```
- **Success Response (`201 Created`)**:
  ```json
  {
    "success": true,
    "data": {
      "id": "e4a1c9b2-7d3f-4a1e-9b2c-8f6e5d4c3b2a",
      "host_id": "b3d7a8e0-1111-2222-3333-444455556666",
      "title": "Đám Cưới Duy & Trang",
      "description": "Chụp ảnh kỷ niệm ngày vui cùng tụi mình nhé!",
      "event_code": "K9M4P7X2",
      "qr_code_url": "https://res.cloudinary.com/snapbooth/image/upload/v1731320000/snapbooth/qrcodes/qr_K9M4P7X2.png",
      "status": "draft",
      "is_moderated": true,
      "countdown_sec": 5,
      "allowed_layouts": ["1x4", "2x2", "polaroid"],
      "start_time": "2026-11-15T10:00:00Z",
      "end_time": "2026-11-15T22:00:00Z",
      "created_at": "2026-11-11T12:00:00Z",
      "updated_at": "2026-11-11T12:00:00Z"
    },
    "message": "Event created successfully"
  }
  ```
- **Error Responses**:
  - `401 Unauthorized`: Missing or invalid access token.
  - `403 Forbidden`: Guest token used to call Host endpoint.
  - `422 Unprocessable Entity`: Invalid `countdown_sec` (not in `3, 5, 10`), empty/invalid `allowed_layouts`, or `end_time <= start_time`.

---

### 1.2 List Host Events (Paginated & Filterable)
- **Endpoint**: `GET /api/v1/events`
- **Access**: Authenticated `Host` or `Admin` (`Depends(require_host)`)
- **Query Parameters**:
  - `page` (optional, int, default `1`, `ge=1`)
  - `size` (optional, int, default `10`, `ge=1`, `le=100`)
  - `status` (optional, `draft | active | locked | archived`)
- **Behavior**:
  - For `host` role: returns non-deleted events where `event.host_id == current_user.id`.
  - For `admin` role: returns all non-deleted events (or filtered by optional `host_id` query param if provided).
  - Ordered by `created_at DESC`.
- **Success Response (`200 OK`)**:
  ```json
  {
    "success": true,
    "data": {
      "items": [
        {
          "id": "e4a1c9b2-7d3f-4a1e-9b2c-8f6e5d4c3b2a",
          "host_id": "b3d7a8e0-1111-2222-3333-444455556666",
          "title": "Đám Cưới Duy & Trang",
          "description": "Chụp ảnh kỷ niệm ngày vui cùng tụi mình nhé!",
          "event_code": "K9M4P7X2",
          "qr_code_url": "https://res.cloudinary.com/snapbooth/image/upload/v1731320000/snapbooth/qrcodes/qr_K9M4P7X2.png",
          "status": "active",
          "is_moderated": true,
          "countdown_sec": 5,
          "allowed_layouts": ["1x4", "2x2", "polaroid"],
          "start_time": "2026-11-15T10:00:00Z",
          "end_time": "2026-11-15T22:00:00Z",
          "created_at": "2026-11-11T12:00:00Z",
          "updated_at": "2026-11-11T12:05:00Z"
        }
      ],
      "total": 1,
      "page": 1,
      "size": 10
    },
    "message": "Events retrieved successfully"
  }
  ```

---

### 1.3 Get Event Details by ID
- **Endpoint**: `GET /api/v1/events/{event_id}`
- **Access**: Authenticated owning `Host` or `Admin` (`Depends(require_host)`)
- **Responses**:
  - `200 OK`: Returns full `EventRead` object.
  - `403 Forbidden`: Authenticated Host is not the owner of the event.
  - `404 Not Found`: Event does not exist or has been soft-deleted.

---

### 1.4 Update Event Configuration
- **Endpoint**: `PATCH /api/v1/events/{event_id}` (also supports `PUT /api/v1/events/{event_id}`)
- **Access**: Authenticated owning `Host` or `Admin` (`Depends(require_host)`)
- **Request Body** (all fields optional):
  ```json
  {
    "title": "Đám Cưới Duy & Trang (Official)",
    "countdown_sec": 3,
    "allowed_layouts": ["1x4", "2x2"],
    "is_moderated": false,
    "start_time": "2026-11-15T09:00:00Z",
    "end_time": "2026-11-15T23:00:00Z"
  }
  ```
- **Responses**:
  - `200 OK`: Returns updated `EventRead`.
  - `400 Bad Request`: Attempting to modify an `archived` event as a non-admin Host, or resulting `end_time <= start_time`.
  - `403 Forbidden`: Non-owner Host.
  - `404 Not Found`: Event not found or soft-deleted.

---

### 1.5 Transition Event Lifecycle Status
- **Endpoint**: `PATCH /api/v1/events/{event_id}/status`
- **Access**: Authenticated owning `Host` or `Admin` (`Depends(require_host)`)
- **Request Body**:
  ```json
  {
    "status": "active"
  }
  ```
- **Responses**:
  - `200 OK`: Returns updated `EventRead` with new `status`.
  - `400 Bad Request`: Standard Host attempting to transition an `archived` event back to `active`/`draft`/`locked`.
  - `403 Forbidden`: Non-owner Host.
  - `404 Not Found`: Event not found or soft-deleted.

---

### 1.6 Regenerate Event QR Code
- **Endpoint**: `POST /api/v1/events/{event_id}/qr`
- **Access**: Authenticated owning `Host` or `Admin` (`Depends(require_host)`)
- **Behavior**: Generates a fresh QR code PNG in memory for `{FRONTEND_URL}/join/{event_code}`, uploads it to Cloudinary (`snapbooth/qrcodes/qr_{event_code}`), updates `event.qr_code_url`, and returns the updated `EventRead`.
- **Responses**:
  - `200 OK`: Returns updated `EventRead` with refreshed `qr_code_url`.
  - `403 Forbidden`: Non-owner Host.
  - `404 Not Found`: Event not found or soft-deleted.

---

### 1.7 Soft-Delete Event
- **Endpoint**: `DELETE /api/v1/events/{event_id}`
- **Access**: Authenticated owning `Host` or `Admin` (`Depends(require_host)`)
- **Behavior**: Sets `event.deleted_at = datetime.now(timezone.utc)` and `event.status = "archived"`.
- **Responses**:
  - `200 OK`: Returns confirmation message `{"id": "...", "deleted": true}`.
  - `403 Forbidden`: Non-owner Host.
  - `404 Not Found`: Event not found or already soft-deleted.

---

## 2. Public / Guest Event Lookup & Session Onboarding Endpoints

### 2.1 Public Lookup Event by Code
- **Endpoint**: `GET /api/v1/events/code/{event_code}`
- **Access**: Public (no authentication required)
- **Behavior**: Normalizes `event_code` (`event_code.strip().upper()`), looks up non-deleted event, and returns public studio configuration (`EventPublicRead`) including `is_accepting_guests` computed from `status == 'active'` and current UTC time within `[start_time, end_time]`.
- **Success Response (`200 OK`)**:
  ```json
  {
    "success": true,
    "data": {
      "id": "e4a1c9b2-7d3f-4a1e-9b2c-8f6e5d4c3b2a",
      "title": "Đám Cưới Duy & Trang",
      "description": "Chụp ảnh kỷ niệm ngày vui cùng tụi mình nhé!",
      "event_code": "K9M4P7X2",
      "status": "active",
      "is_moderated": true,
      "countdown_sec": 5,
      "allowed_layouts": ["1x4", "2x2", "polaroid"],
      "start_time": "2026-11-15T10:00:00Z",
      "end_time": "2026-11-15T22:00:00Z",
      "is_accepting_guests": true
    },
    "message": "Event retrieved successfully"
  }
  ```
- **Error Responses**:
  - `404 Not Found`: No non-deleted event matches `event_code`.

---

### 2.2 Guest Join Event Session by Code
- **Endpoint**: `POST /api/v1/events/code/{event_code}/join`
- **Access**: Public (no authentication required)
- **Request Body**:
  ```json
  {
    "display_name": "Minh Hoàng",
    "device_fingerprint": "fp_ios_safari_98a7b6"
  }
  ```
- **Behavior**:
  1. Normalizes `event_code` (`strip().upper()`) and loads non-deleted `Event`. If missing $\rightarrow$ `404 Not Found`.
  2. Verifies `event.status == "active"` and current UTC timestamp is within `[start_time, end_time]` (if configured). If not $\rightarrow$ `403 Forbidden` with descriptive message (e.g., `"Event is not currently active"` or `"Event is outside its scheduled time window"`).
  3. Determines `nickname` (`display_name.strip()` if provided and non-empty, otherwise generates creative fallback e.g. `HappySnapper_412`).
  4. Generates `guest_session_id = uuid.uuid4()`, signs a Guest JWT (`sub=str(guest_session_id)`, `role="guest"`, `type="guest"`, `event_id=str(event.id)`, `nickname=nickname`), hashes the token with SHA-256 (`token_hash`), and inserts a `GuestSession` row in PostgreSQL.
  5. Returns the Guest JWT, `session_id`, `guest` principal claims, and `event` public studio configuration.
- **Success Response (`201 Created`)**:
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "bearer",
      "expires_in": 86400,
      "session_id": "9f8e7d6c-5b4a-3f2e-1d0c-9b8a7f6e5d4c",
      "guest": {
        "guest_id": "9f8e7d6c-5b4a-3f2e-1d0c-9b8a7f6e5d4c",
        "event_id": "e4a1c9b2-7d3f-4a1e-9b2c-8f6e5d4c3b2a",
        "nickname": "Minh Hoàng",
        "role": "guest"
      },
      "event": {
        "id": "e4a1c9b2-7d3f-4a1e-9b2c-8f6e5d4c3b2a",
        "title": "Đám Cưới Duy & Trang",
        "description": "Chụp ảnh kỷ niệm ngày vui cùng tụi mình nhé!",
        "event_code": "K9M4P7X2",
        "status": "active",
        "is_moderated": true,
        "countdown_sec": 5,
        "allowed_layouts": ["1x4", "2x2", "polaroid"],
        "start_time": "2026-11-15T10:00:00Z",
        "end_time": "2026-11-15T22:00:00Z",
        "is_accepting_guests": true
      }
    },
    "message": "Guest session created successfully"
  }
  ```
- **Error Responses**:
  - `403 Forbidden`: Event is in `draft`, `locked`, or `archived` status, or current time is before `start_time` / after `end_time`.
  - `404 Not Found`: Event code does not exist or event was soft-deleted.
