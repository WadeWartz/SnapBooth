# Implementation Plan: Photo Editor and Final Photo Persistence

**Branch**: `007-photo-editor` | **Date**: 2026-11-30 | **Spec**: [spec.md](./spec.md)

## Summary
Extend the camera flow to capture multiple shots for selected layouts, compose them with an optional frame, and provide simple filter presets, retake, and download actions. Change photo persistence from storing inline browser data URLs to validated Cloudinary uploads with PostgreSQL metadata.

## Technical Context
- **Language/Version**: Python 3.10+ and TypeScript 5.8
- **Primary Dependencies**: FastAPI, SQLAlchemy 2 async, Pydantic v2, Cloudinary SDK, Pillow, React 19
- **Storage**: Cloudinary for image bytes; PostgreSQL `photos` records
- **Testing**: pytest/httpx with mocked Cloudinary, SQLite test database; TypeScript production build
- **Target Platform**: Browser frontend and FastAPI service
- **Project Type**: Full-stack web application
- **Constraints**: No unmanaged local files, reject malformed/oversized payloads, require configured remote storage
- **Scale/Scope**: Existing camera capture and event album, with canvas composition/editor

## Constitution Check
- Async service calls and existing response envelope remain in use.
- Reuse existing `photos` persistence model and `canvas_metadata`; no migration is needed.
- Cloudinary absence/failure is reported explicitly; no placeholder URL fallback for final photos.

## Architecture
The browser captures one or four shots, renders the selected layout and optional frame into a canvas, applies one of three editor presets, and submits a JPEG data URL. FastAPI validates and decodes the image in memory, uploads bytes to Cloudinary, then flushes a `Photo` row containing Cloudinary URLs, layout, and editor metadata. Event lookup is explicit and there is no unrelated-event fallback.

## Project Structure
```text
src/backend/app/services/cloudinary_service.py
src/backend/app/services/photo_service.py
src/backend/app/schemas/photo.py
src/backend/tests/test_layouts_photos.py
src/frontend/src/features/camera/CameraCapture.tsx
src/frontend/src/features/camera/photoComposition.ts
src/frontend/src/features/camera/api.ts
```

## Complexity Tracking
No new tables or packages are required. Pillow and Cloudinary are already declared dependencies.
