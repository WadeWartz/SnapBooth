# Quickstart & Validation Guide: Photobooth Session & Event Management (SB-63)

**Feature**: `004-session-event-management`  
**Date**: 2026-11-11  
**Contracts**: [event-api.md](file:///c:/Users/phtun/SnapBooth/specs/004-session-event-management/contracts/event-api.md)  
**Data Model**: [data-model.md](file:///c:/Users/phtun/SnapBooth/specs/004-session-event-management/data-model.md)

---

## 1. Prerequisites & Dependencies

Ensure you are working inside `src/backend/` with Python 3.10+ and all required packages installed (including `qrcode[pil]` and `Pillow` for in-memory QR generation):

```powershell
cd src/backend
pip install -r requirements.txt
```

Verify `.env` (or `.env.example`) includes:
- `DATABASE_URL` (PostgreSQL 16+ async connection string)
- `SECRET_KEY` (JWT signing secret)
- `FRONTEND_URL=http://localhost:5173` (used to construct QR code join URLs)
- `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`

---

## 2. Running Automated Tests

All unit, contract, and integration tests for `SB-63` run against an isolated in-memory async SQLite database with mocked Cloudinary upload calls (ensuring zero external network flakiness and zero local disk files):

```powershell
cd src/backend
pytest -v
```

To run only the `SB-63` Session & Event Management test suite:

```powershell
cd src/backend
pytest tests/contract/test_event_contracts.py tests/integration/test_event_crud.py tests/integration/test_event_lifecycle.py tests/integration/test_guest_join.py -v
```

---

## 3. End-to-End Validation Scenarios

### Scenario A: Host Creates Event & Receives Cloud QR Code (US1)
1. Authenticate as a Host via `POST /api/v1/auth/login` (or `POST /api/v1/auth/register`) to obtain a Bearer `access_token`.
2. Call `POST /api/v1/events` with `{ "title": "Graduation Party 2026", "countdown_sec": 5, "allowed_layouts": ["1x4", "2x2"], "is_moderated": true }`.
3. **Expected**: `201 Created` with an 8-character uppercase `event_code`, a Cloudinary `qr_code_url` (`https://res.cloudinary.com/...`), and `status: "draft"`.

### Scenario B: Host Lists, Updates & Transitions Event to Active (US2 & US3)
1. Call `GET /api/v1/events?page=1&size=10&status=draft` with the Host Bearer token.
2. **Expected**: Paginated response listing only the authenticated Host's non-deleted `draft` events.
3. Call `PATCH /api/v1/events/{event_id}` to update `countdown_sec` to `3` and `allowed_layouts` to `["1x4", "polaroid"]`.
4. Call `PATCH /api/v1/events/{event_id}/status` with `{ "status": "active" }`.
5. **Expected**: `200 OK` with `status: "active"`.

### Scenario C: Guest Looks Up & Joins Active Event by Code (US4)
1. Without any authentication header, call `GET /api/v1/events/code/{event_code}` (even in lowercase, e.g., `ab12cd34`).
2. **Expected**: `200 OK` returning `EventPublicRead` with `is_accepting_guests: true`.
3. Call `POST /api/v1/events/code/{event_code}/join` with `{ "display_name": "Thanh Tùng" }` (or `{}` to test fallback nickname generation).
4. **Expected**: `201 Created` returning a signed Guest JWT `access_token`, `session_id`, `guest` claims (`role: "guest"`, `event_id`), and `event` configuration. A corresponding `GuestSession` record is persisted in the database with its SHA-256 `token_hash`.

### Scenario D: Lifecycle Lock & Soft Delete Enforcement (US3 & Edge Cases)
1. Host locks the event via `PATCH /api/v1/events/{event_id}/status` with `{ "status": "locked" }`.
2. A new guest calls `POST /api/v1/events/code/{event_code}/join`.
3. **Expected**: `403 Forbidden` (event is locked and no longer accepting new guest sessions).
4. Host soft-deletes the event via `DELETE /api/v1/events/{event_id}`.
5. Subsequent calls to `GET /api/v1/events/{event_id}` or `GET /api/v1/events/code/{event_code}` return `404 Not Found`.
