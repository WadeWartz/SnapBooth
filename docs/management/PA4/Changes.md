# Changes Log — PA4-2026 Submission

**CS300 / CSC13002 — Introduction to Software Engineering**\
**Project Assignment 4 (PA4-2026)**\
**Team:** Group 03\
**Project:** SnapBooth

---

## 1. Overview

This document lists all revisions, refinements, and corrections made in the **PA4-2026** submission compared to the **PA3-2026** baseline, organized into separate sections for each revised document/artifact.

---

## 2. Revisions to Section A — Use-Case Model & Use-Case Specifications

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** Phạm Lâm Quyền, Phan Ngọc Duy | **Edited by:** Phạm Nguyễn Thanh Tùng

| Item / Use Case Affected | PA3-2026 Version (Previous) | PA4-2026 Version (Revised) | Rationale & Improvement |
|---|---|---|---|
| **Use-Case Summary Matrix** | Listed all 12 Use Cases (`UC01`–`UC12`) without distinguishing current implementation status vs. upcoming sprints. | Added an explicit **Implementation Status (PA4)** column tagging `Implemented (SB-62/63/64, PA3)`, `Implemented (PA4 Features 5 & 6)`, and `Scheduled Sprint 5`. | Ensures complete traceability between the Use-Case Model, Vision Document, and actual source code. |
| **`UC01` — Guest Join & Onboarding** | Described generic join flow without concrete route or JWT scope details. | Aligned with `/join`, `/e/:code`, and `POST /api/v1/events/join` issuing a `24h` Guest JWT bound to `guest_id` and `event_id`. | Matches implemented `SB-63` backend and React Router v7 routes. |
| **`UC02` — Camera Studio, Capture & Retake** | Countdown listed only `3s`/`5s`, capped retakes at `3`, and postconditions stated photos were stored only on the client (`State / IndexedDB`). | Resolved PA3 TA spec-to-code mismatch: aligned countdown options (`3s / 5s / 10s`), instant retake behavior, camera-permission-denied UI alert (`E1`), and dual persistence via `POST /api/v1/photos/upload` and `POST /api/v1/photos` + `GET /api/v1/photos/event/{event_id_or_code}`. | Directly resolves PA3 TA feedback (*"chưa nhất quán spec với cài đặt ở UC02"*) against `specs/005-camera-capture/spec.md`, `CameraCapture.tsx`, and `photos.py`. |
| **`UC03` — Photo Strip Editor** | Combined layout selection, frame overlay, and canvas editing into a single generic specification without API details. | Split into two clear stages matching PA4 Functional Groups: **Stage 1: Layout & Frame Selection (Feature 5)** via `GET /api/v1/layouts` and `GET /api/v1/frames`, and **Stage 2: Fabric.js Canvas Photo Editor (Feature 6)** with `20`-sticker cap, `Vintage \| B&W \| Warm \| Pastel` filters, CORS-safe export, and persistence via `POST /api/v1/photos/upload` / `POST /api/v1/photos`. | Provides exact Spec-Kit-aligned requirements, business rules (`BR-03.1`–`BR-03.4`), and exception flows (`E1`–`E3`) matching the merged Feature 5 & 6 code. |
| **`UC05` — Host Authentication & Account** | Covered basic email/password login and registration. | Added Google OAuth 2.0 (`POST /api/v1/auth/google`), token refresh/logout, and `session_revision`-based immediate token revocation. | Aligns `UC05` with implemented `SB-62` security architecture (`auth.py`, `security.py`). |
| **`UC06` — Event Management Dashboard** | Described QR generation and event states at a high level. | Clarified in-memory QR PNG streaming (`io.BytesIO` via `qrcode` + `Pillow`) and `Active \| Locked \| Archived` + `deleted_at IS NULL` enforcement. | Matches `event_service.py` and the Zero Local Disk Storage policy. |
| **`UC08`–`UC10`, `UC12` — Alt Flows & UI Error States** | Missing several alternative flow branches and error/alternative UI state definitions. | Added `UC08` (Alt 2b report cancel, Alt 4b Guest ZIP block, Exc 4b partial fetch, Empty Album UI state), `UC09` (Alt 1a manual tab switch, Alt 2b prompt guard, AI fallback UI banner), `UC10` (Alt 1a `is_moderated = False` bypass, Alt 5b restore hidden photo, WS reconnect UI), and `UC12` (Alt 2a Host filter/search, Alt 7b deleted-photo report, `403`/self-suspend UI). | Directly addresses PA3 TA feedback (*"alt flow chưa chặt ở UC08–10/12, prototype lỗi/alt chỉ có ở vài UC"*). |
| **`UC11` — Asset & Sticker Library** | Focused primarily on sticker uploads. | Explicitly covered `PNG/JPG/WEBP` (`<= 5 MB`) validation, PostgreSQL `JSONB` GIN-indexed tags, Cloudinary offloading, and frame asset serving for Feature 5. | Connects `SB-64` backend (`assets.py`) directly to PA4 Feature 5 & Feature 6. |

---

## 3. Revisions to Architecture Documentation (Sections C & D Alignment)

**Performed by:** Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Nguyễn Thanh Tùng

| Item Affected | Initial Sprint 4 Draft | Final PA4-2026 Version | Rationale & Improvement |
|---|---|---|---|
| **C4 Level 2 Container Diagram (Section C)** | Included unimplemented Sprint 5 containers (`Socket.IO Server`, `Groq AI API`, `ZIP Streaming`, `Moderation Router`). | Removed unimplemented Sprint 5 runtime containers/flows; aligned strictly with actual containers (`Web App SPA`, `FastAPI Server`, `PostgreSQL 16`, `Cloudinary`, `Google OAuth 2.0`). | Complies with PA4 grading rule requiring 100% consistency between architecture diagrams and actual source code. |
| **Deployment Diagram (Section D)** | Included `Venue Projector / Live Wall (WSS)` and `Groq Cloud LPU` nodes. | Updated deployment nodes and protocol summary (`HTTPS :443`, `TCP :5432`) to reflect actual local Docker (`snapbooth_postgres`) and cloud target (`Vercel`, `Render`, `Neon/Supabase`, `Cloudinary`, `Google OAuth 2.0`). | Ensures Deployment Diagram accurately maps Section C containers to active infrastructure. |
