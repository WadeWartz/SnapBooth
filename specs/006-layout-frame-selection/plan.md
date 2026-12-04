# Implementation Plan: Layout & Frame Selection

**Branch**: `006-layout-frame-selection` | **Date**: 2026-11-30 | **Spec**: [spec.md](./spec.md)

## Summary
Expose active frame assets and supported layout metadata through the existing FastAPI API. Add a guest-facing studio picker that hands layout and frame selections to the camera/editor. Reuse the `assets` and `photos` tables; do not add redundant storage.

## Technical Context
- **Language/Version**: Python 3.10+ and TypeScript 5.8
- **Primary Dependencies**: FastAPI, SQLAlchemy 2 async, Pydantic v2, React 19, Axios
- **Storage**: PostgreSQL `assets` and existing `photos.canvas_metadata`
- **Testing**: pytest/httpx with SQLite test database; TypeScript production build
- **Target Platform**: Browser frontend and FastAPI service
- **Project Type**: Full-stack web application
- **Constraints**: Public guest flow, no unmanaged server-local file storage, existing response envelope
- **Scale/Scope**: Four layout definitions and active frame catalogue

## Constitution Check
- Existing async SQLAlchemy and uniform API response conventions are retained.
- No new table is required because frames already use `assets`.
- Frame errors are surfaced to the guest; no fake or silent fallback assets.

## Architecture
`GET /api/v1/frames` queries active frame assets; `/api/frames` is an unversioned compatibility alias. `GET /api/v1/layouts` returns code-defined layout geometry and `/api/layouts` is an alias. The React picker uses these endpoints, then passes the selected frame and layout to the camera/editor.

## Project Structure
```text
src/backend/app/api/v1/layouts.py
src/backend/tests/test_layouts_photos.py
src/frontend/src/features/studio/api.ts
src/frontend/src/features/studio/LayoutFramePicker.tsx
src/frontend/src/features/camera/CameraCapture.tsx
src/frontend/src/features/events/EventPage.tsx
```

## Complexity Tracking
No constitution violations or additional persistence structures are introduced.
