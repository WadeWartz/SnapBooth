# Implementation Plan: Photobooth Session & Event Management (SB-63)

**Branch**: `feature/SB-63-be-session-event-management` | **Date**: 2026-11-11 | **Spec**: [spec.md](file:///c:/Users/phtun/SnapBooth/specs/004-session-event-management/spec.md)

**Input**: Feature specification from `specs/004-session-event-management/spec.md`

## Summary

Implement the backend Photobooth Session & Event Management module (`SB-63`) for SnapBooth. This feature enables authenticated Event Hosts (and Admins) to create, list, inspect, update, transition lifecycle states (`draft`, `active`, `locked`, `archived`), regenerate QR codes, and soft-delete photobooth event sessions. Upon creation, the backend generates a collision-safe 8-character uppercase alphanumeric `event_code`, renders a static QR code PNG in memory (`qrcode[pil]` + `io.BytesIO`), uploads it directly to Cloudinary in strict compliance with the Zero Local File Storage Policy, and persists the resulting `qr_code_url` in PostgreSQL. Additionally, it provides public event lookup and frictionless Guest session onboarding by `event_code`, validating event status and schedule windows (`start_time` / `end_time`), persisting `GuestSession` records with SHA-256 token hashes, and issuing scoped Guest JWTs.

## Technical Context

**Language/Version**: Python 3.10+  
**Primary Dependencies**: `fastapi`, `uvicorn[standard]`, `sqlalchemy[asyncio]>=2.0`, `asyncpg`, `pydantic>=2.0`, `pydantic-settings`, `cloudinary`, `qrcode[pil]`, `Pillow`, `python-jose[cryptography]`  
**Storage**: PostgreSQL 16+ (`events` and `guest_sessions` tables via `asyncpg`); in-memory SQLite (`aiosqlite`) with SQLite `JSONB` compiler adapter for fast, isolated `pytest` runs; Cloudinary for QR code image hosting  
**Testing**: `pytest`, `pytest-asyncio`, `httpx` (`AsyncClient` with `ASGITransport`)  
**Target Platform**: ASGI Web Server (Linux / Windows local development, Render cloud deployment)  
**Project Type**: Backend REST API Service (`src/backend/`)  
**Performance Goals**: Event creation (with cloud QR upload) $< 3\text{ s}$; public event lookup and Guest join onboarding $< 200\text{ ms}$ (well within the $< 5\text{ s}$ scan-to-camera project target)  
**Constraints**: Zero Local File Storage Policy (QR codes rendered strictly in `io.BytesIO` RAM buffers and uploaded to Cloudinary); 100% asynchronous route and database execution (`async def` / `await`); uniform API response envelope `{"success": bool, "data": ..., "message": str}`  
**Scale/Scope**: Supports multi-event management per Host and $\ge 50$ concurrent active Guest sessions per event

## Constitution Check

*GATE: Passed prior to Phase 0 research and re-verified after Phase 1 design.*

| Constitution Principle / Standard | Status | Verification in Design |
| :--- | :---: | :--- |
| **1.1 Security & Secrets Governance** (`pydantic-settings`, no hardcoded secrets) | ✅ PASS | `FRONTEND_URL` and Cloudinary credentials loaded via `app/core/config.py` (`pydantic-settings`). |
| **1.2 Zero Local File Storage Policy** (Cloudinary URLs only, no disk writes) | ✅ PASS | QR code PNGs are rendered into `io.BytesIO` in RAM and uploaded via `cloudinary_service.upload_asset_image()`. |
| **1.3 Frictionless Guest Experience** (Instant join via QR or short code) | ✅ PASS | `GET /api/v1/events/code/{event_code}` and `POST /api/v1/events/code/{event_code}/join` onboard guests in one step without account registration. |
| **2.2 Backend Stack Compliance** (FastAPI, SQLAlchemy Async, `qrcode[pil]`, `Pillow`, Cloudinary) | ✅ PASS | Uses mandated packages from Constitution Section 2.2. |
| **3. Directory Structure** (`src/backend/app/{api,core,db,models,schemas,services}`) | ✅ PASS | Adds `app/schemas/event.py`, `app/services/event_service.py`, and `app/api/v1/events.py` cleanly within the established layout. |
| **4.1 Async Execution & Type Strictness** (`async def`, Pydantic schemas everywhere) | ✅ PASS | All endpoints, DB queries, and QR generation/upload helpers use `async def` / `asyncio.to_thread` and strict Pydantic v2 schemas. |
| **4.1.5 Uniform API Response Format** (`{"success": true, "data": {}, "message": "..."}`) | ✅ PASS | All endpoints return `ApiResponse[T]` via `success_response()`. |

## Project Structure

### Documentation (this feature)

```text
specs/004-session-event-management/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/
│   └── event-api.md     # Phase 1 REST API endpoint contracts
├── checklists/
│   └── requirements.md  # Spec quality validation checklist
└── tasks.md             # Phase 2 output (/speckit-tasks command)
```

### Source Code (repository root)

```text
src/backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── router.py                  # Register events.router under /api/v1/events
│   │       └── events.py                  # NEW: Host Event CRUD, Lifecycle, QR Regen, Public Lookup & Guest Join
│   ├── core/
│   │   └── config.py                      # Add FRONTEND_URL setting for QR code join links
│   ├── models/
│   │   ├── base.py                        # Add SQLite JSONB compiler compatibility for tests
│   │   ├── event.py                       # Existing Event ORM model
│   │   └── guest_session.py               # Existing GuestSession ORM model
│   ├── schemas/
│   │   ├── __init__.py                    # Export event schemas
│   │   └── event.py                       # NEW: EventCreateRequest, EventUpdateRequest, EventStatusUpdateRequest, EventRead, EventListResponse, EventPublicRead, GuestJoinRequest, GuestJoinResponse
│   └── services/
│       ├── auth_service.py                # Align _find_event_for_guest with active/schedule validation
│       ├── cloudinary_service.py          # Existing async Cloudinary upload helper
│       └── event_service.py               # NEW: Event CRUD, 8-char code generator, in-memory QR generator + Cloudinary upload, lifecycle transitions, guest join persistence
├── tests/
│   ├── contract/
│   │   └── test_event_contracts.py        # NEW: Envelope & schema validation tests for /api/v1/events
│   └── integration/
│       ├── test_event_crud.py             # NEW: US1 & US2 Host Event creation, QR upload, listing, updating, ownership guards
│       ├── test_event_lifecycle.py        # NEW: US3 Status transitions (draft/active/locked/archived) & soft deletion
│       └── test_guest_join.py             # NEW: US4 Public lookup, GuestSession creation, schedule & status enforcement
└── requirements.txt                       # Ensure qrcode[pil] is declared alongside Pillow
```

**Structure Decision**: Extends the existing `src/backend/app/` modular architecture established in `001-setup-database` and `002-account-auth-rbac`, reusing `Event` and `GuestSession` ORM models, `require_host` RBAC dependencies, and `cloudinary_service.py`.

## Complexity Tracking

No constitution violations exist. All design decisions strictly adhere to `.specify/memory/constitution.md`.
