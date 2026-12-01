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
| **Use-Case Summary Matrix** | Listed all 12 Use Cases (`UC01`–`UC12`) without distinguishing current implementation status vs. upcoming sprints. | Added an explicit **Implementation Status (PA4)** column tagging `Implemented (SB-62/63/64, PA3)`, `PA4 Target (Features 5 & 6)`, and `Scheduled Sprint 5`. | Ensures complete traceability between the Use-Case Model, Vision Document, and actual source code. |
| **`UC01` — Guest Join & Onboarding** | Described generic join flow without concrete route or JWT scope details. | Aligned with `/join`, `/e/:code`, and `POST /api/v1/events/join` issuing a `24h` Guest JWT bound to `guest_id` and `event_id`. | Matches implemented `SB-63` backend and React Router v7 routes. |
| **`UC02` — Camera Studio, Capture & Retake** | Postconditions stated raw photos were only stored temporarily on the client (`State / IndexedDB`). | Updated postconditions and exception flows (`E4`, `E5`) to match `POST /api/v1/photos/upload` (`JPEG/PNG/WEBP`, `<= 5 MB`, `1x4 \| 2x2 \| polaroid \| single`, Cloudinary + PostgreSQL persistence). | Reflects actual PA3 camera upload implementation in `src/backend/app/api/v1/photos.py`. |
| **`UC03` — Photo Strip Editor** | Combined layout selection, frame overlay, and canvas editing into a single generic specification without API details. | Split into two clear stages matching PA4 Functional Groups: **Stage 1: Layout & Frame Selection (Feature 5)** via `GET /api/v1/assets` and **Stage 2: Fabric.js Canvas Photo Editor (Feature 6)** with `20`-sticker cap, `Vintage \| B&W \| Warm \| Pastel` filters, CORS-safe export, and `POST /api/v1/photos/upload`. | Provides exact Spec-Kit-ready requirements, business rules (`BR-03.1`–`BR-03.4`), and exception flows (`E1`–`E3`) for PA4 implementation. |
| **`UC05` — Host Authentication & Account** | Covered basic email/password login and registration. | Added Google OAuth 2.0 (`POST /api/v1/auth/google`), token refresh/logout, and `session_revision`-based immediate token revocation. | Aligns `UC05` with implemented `SB-62` security architecture (`auth.py`, `security.py`). |
| **`UC06` — Event Management Dashboard** | Described QR generation and event states at a high level. | Clarified in-memory QR PNG streaming (`io.BytesIO` via `qrcode` + `Pillow`) and `Active \| Locked \| Archived` + `deleted_at IS NULL` enforcement. | Matches `event_service.py` and the Zero Local Disk Storage policy. |
| **`UC11` — Asset & Sticker Library** | Focused primarily on sticker uploads. | Explicitly covered `PNG/JPG/WEBP` (`<= 5 MB`) validation, PostgreSQL `JSONB` GIN-indexed tags, Cloudinary offloading, and frame asset serving for Feature 5. | Connects `SB-64` backend (`assets.py`) directly to PA4 Feature 5 & Feature 6. |

---

## 3. Revisions to Architecture Documentation (Sections C & D Alignment)

**Performed by:** Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Nguyễn Thanh Tùng

| Item Affected | Initial Sprint 4 Draft | Final PA4-2026 Version | Rationale & Improvement |
|---|---|---|---|
| **C4 Level 2 Container Diagram (Section C)** | Included unimplemented Sprint 5 containers (`Socket.IO Server`, `Groq AI API`, `ZIP Streaming`, `Moderation Router`). | Removed unimplemented Sprint 5 runtime containers/flows; aligned strictly with actual containers (`Web App SPA`, `FastAPI Server`, `PostgreSQL 16`, `Cloudinary`, `Google OAuth 2.0`). | Complies with PA4 grading rule requiring 100% consistency between architecture diagrams and actual source code. |
| **Deployment Diagram (Section D)** | Included `Venue Projector / Live Wall (WSS)` and `Groq Cloud LPU` nodes. | Updated deployment nodes and protocol summary (`HTTPS :443`, `TCP :5432`) to reflect actual local Docker (`snapbooth_postgres`) and cloud target (`Vercel`, `Render`, `Neon/Supabase`, `Cloudinary`, `Google OAuth 2.0`). | Ensures Deployment Diagram accurately maps Section C containers to active infrastructure. |
