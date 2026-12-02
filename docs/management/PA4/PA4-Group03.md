# PA4-2026 — SnapBooth

**CS300 / CSC13002 — Introduction to Software Engineering**\
**Project Assignment 4 (PA4-2026)**\
**Team:** Group 03\
**Project:** SnapBooth

---

## Contents

- [A - Revised Use-Case Specification - 2nd Submission](#a---revised-use-case-specification---2nd-submission)
  - [1. Revision Overview & Consistency Alignment](#1-revision-overview--consistency-alignment)
  - [2. Revised System-Wide Use-Case Summary Matrix](#2-revised-system-wide-use-case-summary-matrix)
  - [3. Revised Use-Case Specifications (Key PA4 Updates)](#3-revised-use-case-specifications-key-pa4-updates)
- [B - Software Architecture: System Context Diagram](#b---software-architecture-system-context-diagram)
- [C - Software Architecture: Container Diagram and Component Diagram](#c---software-architecture-container-diagram-and-component-diagram)
  - [1. C4 Model — Level 2: Container Diagram (Mermaid)](#1-c4-model--level-2-container-diagram-mermaid)
  - [2. Detailed Container & External System Specifications](#2-detailed-container--external-system-specifications)
  - [3. Inter-Container Communication Matrix](#3-inter-container-communication-matrix)
  - [4. Key End-to-End Inter-Container Runtime Flows](#4-key-end-to-end-inter-container-runtime-flows)
  - [5. C4 Model — Level 3: Component Diagrams (Frontend & Backend)](#5-c4-model--level-3-component-diagrams-frontend--backend)
- [D - Deployment Diagram](#d---deployment-diagram)
  - [1. Deployment Architecture Overview](#1-deployment-architecture-overview)
  - [2. Deployment Diagram (Mermaid)](#2-deployment-diagram-mermaid)
  - [3. Container-to-Infrastructure Mapping (Cloud Production vs. Local Dev)](#3-container-to-infrastructure-mapping-cloud-production-vs-local-dev)
  - [4. Infrastructure Node Specifications](#4-infrastructure-node-specifications)
  - [5. Network & Communication Protocols Summary (HTTPS, TCP)](#5-network--communication-protocols-summary-https-tcp)
- [E - Implement 2 Functional Groups using Spec Kit](#e---implement-2-functional-groups-using-spec-kit)
- [F - AI Usage Report and Weekly Report](#f---ai-usage-report-and-weekly-report)
- [Submission Verification & Git Commit Log](#submission-verification--git-commit-log)

---

## A - Revised Use-Case Specification - 2nd Submission

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** Phạm Lâm Quyền, Phan Ngọc Duy | **Edited by:** Phạm Nguyễn Thanh Tùng

> **Note:** All revisions compared to the PA3-2026 submission are tracked in a single [`Changes.md`](Changes.md) file as required.

### 1. Revision Overview & Consistency Alignment

Following the PA3-2026 TA feedback and internal consistency checks against the **Vision Document**, **Spec Kit specifications**, and the **actual implemented backend/frontend codebase**, the Use-Case Model and Use-Case Specifications (`UC01`–`UC12`) were revised to resolve every identified gap:

1. **Addressing PA3 TA Feedback:**
   - **Resolved `UC02` Spec-to-Code Drift:** Eliminated inconsistencies between `UC02`, `specs/005-camera-capture/spec.md`, and `CameraCapture.tsx` / `photos.py` (aligned countdown intervals `3s / 5s / 10s`, instant retake behavior, and backend persistence via both `POST /api/v1/photos` and `POST /api/v1/photos/upload`).
   - **Tightened Alternative Flows for `UC08`, `UC09`, `UC10`, and `UC12`:** Added missing branch conditions, step-level triggers, and recovery paths (e.g., `UC08` Guest vs. Host ZIP access & report cancellation, `UC09` manual tab switch & empty prompt guard, `UC10` `is_moderated = False` auto-approve bypass & restoring hidden photos, `UC12` Host search/filter & already-deleted photo reports).
   - **Standardized Error & Alternative UI States:** Documented explicit UI error/alternative states across `UC02`, `UC03`, `UC08`–`UC10`, and `UC12` (camera permission denied alert, empty album state, AI fallback banner, 20-sticker cap toast, and Admin self-suspension/`403` warning) rather than only happy-path mockups.
   - *(Note on PA3 Plan Feedback: Sprint 4–5 target dates, Jira task due dates, and full Build v0.4–v0.5 schedules are tracked in Sprint 4 Jira & Section F Weekly Report.)*
2. **System-Wide Use-Case Traceability & Delivery Status:** Explicitly mapped each Use Case (`UC01`–`UC12`) to its current implementation status (`Implemented`, `Scheduled Sprint 5`) and exact API/frontend routes.
3. **Alignment of `UC01`, `UC02`, `UC05`, `UC06`, and `UC11` with Implemented Endpoints:**
   - **`UC01` (Guest Join & Onboarding):** Aligned with `/join` and `/e/:code` frontend routes and `POST /api/v1/events/join` issuing a `24h` scoped Guest JWT bound to `guest_id` and `event_id`.
   - **`UC02` (Camera Studio, Capture & Retake):** Updated postconditions and upload flow to reflect actual `POST /api/v1/photos/upload` (multipart validation: `JPEG`/`PNG`/`WEBP`, `<= 5 MB`, `layout_type` in `{1x4, 2x2, polaroid, single}`), `POST /api/v1/photos`, and `GET /api/v1/photos/event/{event_id_or_code}` (event album retrieval) with Cloudinary + PostgreSQL persistence.
   - **`UC05` (Host Authentication & Account):** Added Google OAuth 2.0 ID token verification (`POST /api/v1/auth/google`), refresh/logout flows, and `session_revision`-based immediate token revocation.
   - **`UC06` (Event Management Dashboard):** Aligned QR generation with in-memory `io.BytesIO` PNG streaming (`qrcode` + `Pillow`) and `Active | Locked | Archived` lifecycle enforcement.
   - **`UC11` (Asset & Sticker Library):** Aligned with `SB-64` (`/api/v1/assets`) supporting `PNG`/`JPG`/`WEBP` (`<= 5 MB`), `JSONB` metadata tags with PostgreSQL GIN indexing, and frame retrieval for Feature 5 (`GET /api/v1/frames`).
4. **Refinement of `UC03` for PA4 (Features 5 & 6):** Decomposed `UC03` into two clear sub-stages matching the Sprint 4 implementation:
   - **Stage 1 — Layout & Frame Selection (Feature 5):** Querying supported layouts (`GET /api/v1/layouts`) and active frames (`GET /api/v1/frames`) from the `assets` table and selecting a layout (`1x4`, `2x2`, `polaroid`, `single`) with live frame overlay preview.
   - **Stage 2 — Canvas Photo Strip Editor (Feature 6):** Interactive Fabric.js (`6.9.1`) / HTML5 Canvas editing (sticker drag/rotate/scale up to 20 stickers, custom text captions, color filters `Vintage | B&W | Warm | Pastel`, CORS-safe export) and final persistence via `POST /api/v1/photos/upload` or `POST /api/v1/photos`.

### 2. Revised System-Wide Use-Case Summary Matrix

| Use Case ID | Use Case Name | Primary Actor(s) | Functional Domain | Implementation Status (PA4) |
|---|---|---|---|---|
| **UC01** | Guest Join & Onboarding | Guest | Photobooth Experience | Implemented (`SB-63`) |
| **UC02** | Camera Studio, Capture & Retake | Guest | Photobooth Experience | Implemented (`PA3`) |
| **UC03** | Layout, Frame Selection & Canvas Photo Strip Editor | Guest | Photobooth Experience | **Implemented (PA4 Features 5 & 6)** |
| **UC04** | Final Export & Sharing | Guest | Photobooth Experience | Partial (Local Download) / Sprint 5 (Share Link) |
| **UC05** | Host Authentication & Account | Host | Host & Event Management | Implemented (`SB-62`) |
| **UC06** | Event Management Dashboard | Host | Host & Event Management | Implemented (`SB-63`) |
| **UC07** | Live Photo Wall & Moderation Console | Host | Host & Event Management | Scheduled Sprint 5 |
| **UC08** | Event Album & Bulk ZIP Download | Guest, Host | Host & Event Management | Scheduled Sprint 5 |
| **UC09** | AI Concept Advisor Bar | Guest | AI, Moderation & Admin | Scheduled Sprint 5 |
| **UC10** | Host Real-Time Moderation & Venue Live Wall | Host | AI, Moderation & Admin | Scheduled Sprint 5 |
| **UC11** | Asset & Sticker Library | Host, Admin | AI, Moderation & Admin | Backend Implemented (`SB-64`) + Frames API (`PA4`) |
| **UC12** | System Admin Governance | Admin | AI, Moderation & Admin | Partial (`users.py` RBAC) / Full Console Sprint 5 |

### 3. Revised Use-Case Specifications (Key PA4 Updates)

#### 3.1. Revised `UC02`: Camera Studio, Capture & Retake (Spec-to-Code Alignment)
- **Preconditions:** Guest accesses `/e/:code` with a nickname (or holds a valid `24h` Guest JWT via `require_guest` for an `Active` event); browser runs in a secure context (`HTTPS` or `localhost`) with `navigator.mediaDevices.getUserMedia` permission.
- **Basic Flow Updates (Aligned with `specs/005-camera-capture/spec.md` & `CameraCapture.tsx`):**
  - **Countdown Options:** Supports **`3s`, `5s`, and `10s`** countdown timers (replaces the PA3 `3s/5s`-only draft), disabling capture controls while counting down and rendering a visual flash on capture.
  - **Mirror & Retake:** Mirror mode is enabled by default with a real-time toggle; Guests can immediately discard and retake unsatisfactory shots before saving.
- **Postconditions (Success):** Captured photo(s) are either passed to the Layout & Photo Editor (`UC03`) or persisted directly via `POST /api/v1/photos` or `POST /api/v1/photos/upload` (`image/jpeg`, `image/png`, `image/webp`, `<= 5 MB`, `layout_type` in `1x4 | 2x2 | polaroid | single`) to Cloudinary and the PostgreSQL `photos` table, immediately appearing in the live Event Album (`GET /api/v1/photos/event/{event_id_or_code}`).
- **Revised Exception & UI Error States:**
  - **E1 (UI Error State — Camera Permission Denied):** Displays an inline alert instructing the Guest to enable browser camera permissions instead of failing silently.
  - **E4 — Invalid File Type or Oversized Upload:** Backend rejects non-`JPEG/PNG/WEBP` MIME types (`400 Bad Request`) or files exceeding `5 MB` (`413 Payload Too Large`).
  - **E5 — Expired/Invalid Guest Session or Closed Event:** Backend rejects uploads if `GuestSession` is missing (`401 Unauthorized`) or the event is no longer `Active` (`403 Forbidden`).

#### 3.2. Revised `UC03`: Layout, Frame Selection & Canvas Photo Strip Editor (PA4 Features 5 & 6)
- **Use Case ID:** `UC03`
- **Primary Actor:** Event Attendee (`Guest`)
- **Secondary Actors:** Cloudinary Media CDN (`crossOrigin="anonymous"`), SnapBooth Backend API (`/api/v1/layouts`, `/api/v1/frames`, `/api/v1/assets`, `/api/v1/photos`)
- **Brief Description:** Allows a Guest to select a photostrip layout (`1x4`, `2x2`, `polaroid`, `single`) and themed frame overlay fetched from the system `assets` library (Feature 5), then customize the composite strip on an interactive Fabric.js HTML5 Canvas with stickers, text captions, and color filters before exporting and persisting the final image (Feature 6).
- **Preconditions:**
  1. Guest has a valid `GuestSession` JWT for an `Active` event (`UC01`).
  2. Raw photo(s) have been captured or uploaded in Camera Studio (`UC02`).
  3. Frame and sticker assets in Cloudinary serve CORS headers (`crossOrigin="anonymous"`) to prevent tainted canvas export errors.
- **Postconditions:**
  - **Success:** The composite `PNG`/`JPEG` photostrip is exported from the Canvas, persisted via `POST /api/v1/photos/upload` or `POST /api/v1/photos`, stored on Cloudinary, and recorded in PostgreSQL `photos` with `event_id`, `guest_session_id`, and `layout_type` (retrievable via `GET /api/v1/photos/event/{event_id_or_code}`).
  - **Failure:** If upload or asset loading fails, the user is notified while preserving their current Canvas state in browser memory for retry or local download.
- **Basic Flow:**

| Step | Actor (`Guest`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Guest proceeds from Camera Capture (`UC02`) to Layout & Frame Selection. | System fetches supported layouts (`GET /api/v1/layouts`) and active frames (`GET /api/v1/frames`) from Backend and renders layout options (`1x4`, `2x2`, `polaroid`, `single`). |
| 2 | Guest selects a layout and themed frame overlay. | System composites the captured shots into the chosen layout and previews the frame in real time. |
| 3 | Guest enters the Photo Editor (Fabric.js Canvas). | System initializes the interactive Canvas with the selected layout/frame and loads available stickers. |
| 4 | Guest adds stickers (drag/rotate/scale, max `20`), enters custom text captions, and optionally applies a color filter (`Vintage`, `B&W`, `Warm`, `Pastel`). | System updates Canvas layers in real time without lag and enforces the 20-sticker cap. |
| 5 | Guest clicks **"Save / Export Photo"**. | System rasterizes the Canvas into a CORS-safe `PNG`/`JPEG` file (`<= 5 MB`) and sends `multipart/form-data` to `POST /api/v1/photos/upload`. |
| 6 | Guest awaits confirmation. | Backend validates Guest JWT, event status, MIME type, and file size; uploads to Cloudinary; inserts the `Photo` row in PostgreSQL; and returns `201 Created` with the photo URL. |

- **Alternative Flows:**
  - **A1 — Local Download Without Cloud Save / Offline Retry:** Guest downloads the rendered Canvas strip directly to their device (`PNG`/`JPEG`) if network upload fails or before retrying `POST /api/v1/photos/upload`.
  - **A2 — Switch Frame or Layout Before Final Export:** Guest returns to the frame selector to swap the frame overlay while retaining captured photos.
- **Exception Flows:**
  - **E1 — Sticker Limit Reached:** When the guest attempts to add a 21st sticker, the system blocks insertion and displays a toast notification (*"Maximum 20 stickers per strip"*).
  - **E2 — CORS Tainted Canvas Error:** If an external asset lacks CORS headers, the system prevents crash and falls back to CORS-enabled CDN URLs.
  - **E3 — Upload Validation Failure (`400` / `413` / `401`):** Backend returns structured error JSON and the UI displays a clear retry prompt without clearing the Canvas.
- **Business Rules:**
  - **BR-03.1 — Supported Layouts:** Only `1x4`, `2x2`, `polaroid`, and `single` are accepted by both Frontend and `POST /api/v1/photos/upload`.
  - **BR-03.2 — Sticker Cap:** Maximum `20` stickers per canvas strip to guarantee smooth mobile rendering.
  - **BR-03.3 — Upload Constraints:** Exported image must be `image/jpeg`, `image/png`, or `image/webp` and `<= 5 MB`.
  - **BR-03.4 — Zero Local Disk Storage:** Backend never writes uploaded strips to local server disk; files stream directly to Cloudinary.

#### 3.3. Revised `UC05`, `UC06`, and `UC11` (Backend Contract Alignment)
- **`UC05` (Host Authentication & Account):** Added `POST /api/v1/auth/google` (Google OAuth 2.0 ID token login), `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, and `session_revision` validation across protected routes (`require_host`, `require_admin`).
- **`UC06` (Event Management Dashboard):** Clarified that event QR codes are generated dynamically in RAM (`io.BytesIO`) by `event_service.py` without filesystem writes, and event join validation enforces `Event.deleted_at IS NULL` and `Active` status.
- **`UC11` (Asset & Sticker Library):** Clarified that `assets.py` stores `JSONB` aesthetic tags indexed via PostgreSQL GIN index and validates uploaded assets (`PNG`, `JPG`, `WEBP`, `<= 5 MB`) before offloading to `cloudinary_service.py`, serving both stickers (Feature 6) and frames (Feature 5).

#### 3.4. Tightened Alternative Flows & Error/Alt UI States for `UC08`, `UC09`, `UC10`, and `UC12`
To address PA3 TA feedback regarding incomplete alternative flows and missing error/alternative UI states in `UC08`–`UC10` and `UC12`, the following flows and UI states are formally added:

- **`UC08` (Event Album & Bulk ZIP Download):**
  - **Alt 2b — Cancel Violation Report:** Inside the Report dialog (Alt 2a), if the user clicks *Cancel* or closes the modal, no report is persisted and the Lightbox remains open.
  - **Alt 4b — Guest Attempts Bulk ZIP Download (`BR-08.4` Enforcement):** Unauthenticated Guests do not see the *"Download Full Album (ZIP)"* button; if the endpoint is invoked without a valid Host JWT, Backend returns `403 Forbidden`.
  - **Exc 4b — Partial Image Fetch Failure During ZIP Streaming:** If a single Cloudinary asset returns `404`/timeout during `io.BytesIO` assembly, the server skips the missing file, logs a warning, and completes the `.zip` stream for all remaining valid photos while notifying the Host.
  - **UI Error/Alt States:** Empty Album state (*"No photos in this event yet"*, disabled ZIP button) and Report Submission Error toast.
- **`UC09` (AI Concept Advisor Bar):**
  - **Alt 1a — Switch Back to Manual Sticker Browsing:** At any time before or after submitting a prompt, the Guest can switch from *"AI Magic"* back to the standard categorized sticker drawer without losing canvas edits.
  - **Alt 2b — Empty or Short Prompt Guard:** If the Guest clicks *"Recommend for Me"* with an empty or `< 3`-character prompt, the client blocks the Groq API call and displays an inline validation hint (*"Please describe your event or select a quick chip"*).
  - **UI Error/Alt States:** AI Timeout Fallback Banner (*"AI assistant is busy. Showing our most popular stickers for you"*) and No-Match Default Party Tray state.
- **`UC10` (Host Real-Time Moderation & Venue Live Wall):**
  - **Alt 1a — Unmoderated Auto-Approve Mode (`is_moderated = False`):** When pre-moderation is disabled on the event, newly uploaded photos bypass the `Pending` queue with `status = 'approved'` and emit `new_photo_approved` immediately to the Live Wall.
  - **Alt 5b — Restore Previously Hidden Photo:** Inside the `Hidden` tab, the Host clicks *"Restore / Approve"* on a hidden photo; the system updates `status = 'approved'`, logs the reversal, and broadcasts `new_photo_approved` to restore it to the Live Wall.
  - **UI Error/Alt States:** WebSocket Disconnected / Reconnecting banner on the Live Wall and Empty `Pending` Queue state.
- **`UC12` (System Admin Governance):**
  - **Alt 2a — Filter & Search Hosts Before Action:** Admin filters the Host table by status (`All`, `Active`, `Banned`) or searches by name/email before opening the Suspend/Unban confirmation modal.
  - **Alt 7b — Report on Already-Deleted Photo:** If a reported photo was already removed by the Event Host (`is_deleted = True`) before Admin review, clicking *"Resolve / Dismiss"* marks the report `Resolved` without throwing a `404` error.
  - **UI Error/Alt States:** `403 Forbidden` Access Denied screen for non-admin users and Self-Suspension Warning modal (*"You cannot suspend your own administrator account"*).

---

## B - Software Architecture: System Context Diagram

**Performed by:** ... | **Reviewed by:** ... | **Edited by:** ...

---

## C - Software Architecture: Container Diagram and Component Diagram

**Performed by:** Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. C4 Model — Level 2: Container Diagram (Mermaid)

At **C4 Model – Level 2 (Container Diagram)**, the **SnapBooth** platform is decomposed into independently deployable and executable software units (**Containers**) inside the `SnapBooth System Boundary`, alongside its human **Actors** and integrated third-party **External Systems**. The architecture follows an **Asynchronous Client–Server** pattern while enforcing a **Zero Local Disk Storage** policy for uploaded media.

```mermaid
%%{init: {
  'theme': 'base',
  'flowchart': { 'nodeSpacing': 65, 'rankSpacing': 85, 'curve': 'basis' },
  'themeVariables': {
    'edgeLabelBackground': '#ffffff',
    'fontFamily': 'Segoe UI, Roboto, Arial, sans-serif',
    'fontSize': '13px'
  }
}}%%
flowchart TB
    classDef person fill:#08427B,stroke:#052E56,color:#ffffff,stroke-width:2px;
    classDef container fill:#1168BD,stroke:#0B4884,color:#ffffff,stroke-width:2px;
    classDef database fill:#1168BD,stroke:#0B4884,color:#ffffff,stroke-width:2px;
    classDef external fill:#6C757D,stroke:#495057,color:#ffffff,stroke-width:2px,stroke-dasharray: 5 3;

    %% ==================== 1. ACTORS (PERSONS) ====================
    guest(["👤 <b>Guest (Event Attendee)</b><br/>[Person]<br/>Joins event via QR/code, captures photos,<br/>selects layout/frame & edits strip"]):::person
    host(["👤 <b>Event Host</b><br/>[Person]<br/>Registers/logs in, creates events,<br/>generates QR codes & manages assets"]):::person
    admin(["👤 <b>System Admin</b><br/>[Person]<br/>Curates global sticker/frame assets<br/>& governs Host accounts"]):::person

    %% ==================== 2. SNAPBOOTH SYSTEM BOUNDARY ====================
    subgraph snapbooth["📸 SnapBooth Platform [System Boundary]"]
        direction TB

        web_app["💻 <b>Web App (SPA)</b><br/>[Container: React 19, TypeScript, Vite 6, Tailwind v4]<br/>UI for Landing, Auth, Event Dashboard, Guest Join,<br/>Camera Capture, Layout/Frame Selector & Photo Editor"]:::container

        api_server["⚙️ <b>FastAPI Server</b><br/>[Container: Python 3, FastAPI, Uvicorn ASGI, SQLAlchemy Async]<br/>REST API (/api/v1): Auth/RBAC, Users, Events & QR,<br/>Layouts/Frames, Assets & Photo Persistence"]:::container

        postgres_db[("🗄️ <b>PostgreSQL Database</b><br/>[ContainerDb: PostgreSQL 16 Alpine, Alembic]<br/>Stores Users, Events, Guest Sessions, Photos,<br/>Assets/JSONB Tags (GIN Index) & Audit Tables")]:::database
    end

    style snapbooth fill:#F8FAFC,stroke:#334155,stroke-width:2px,stroke-dasharray: 8 4,color:#0F172A

    %% ==================== 3. EXTERNAL SYSTEMS ====================
    cloud_storage["☁️ <b>Cloud Storage (Cloudinary)</b><br/>[External System: Managed Media Storage & CDN]<br/>Stores uploaded photostrips, frames & stickers<br/>and delivers media via global CDN"]:::external

    google_oauth["🔐 <b>Google OAuth 2.0</b><br/>[External System: Identity Provider]<br/>Verifies Google Sign-In ID tokens<br/>for Host authentication"]:::external

    %% ==================== 4. RELATIONSHIPS & PROTOCOLS ====================
    guest -->|"Joins event, captures & edits photos<br/>[HTTPS]"| web_app
    host -->|"Manages events & custom assets<br/>[HTTPS]"| web_app
    admin -->|"Governs users & global assets<br/>[HTTPS]"| web_app

    web_app -.->|"Fetches frames, stickers & photos directly<br/>[HTTPS / CDN]"| cloud_storage
    web_app -->|"Invokes REST API & uploads photos<br/>[HTTPS / REST, JSON, Multipart, JWT]"| api_server

    api_server -->|"Uploads & deletes media assets<br/>[HTTPS / Cloudinary REST API]"| cloud_storage
    api_server -->|"Verifies Google ID tokens<br/>[HTTPS / OAuth 2.0]"| google_oauth
    api_server -->|"Reads/writes relational data & queries GIN index<br/>[TCP / asyncpg :5432]"| postgres_db
```

### 2. Detailed Container & External System Specifications

#### 2.1. Web App (Single-Page Application)
- **Responsibility:**
  - Serves as the unified browser-based presentation container across attendee smartphones and Host/Admin workstations.
  - **Guest Experience (`UC01`–`UC03`):** Handles QR/code onboarding (`/join`, `/e/:code`), hardware camera capture via WebRTC (`MediaDevices.getUserMedia`), countdown shooting, layout & frame selection (Feature 5), client-side Canvas/Fabric.js photostrip editing (Feature 6), and photo upload/download.
  - **Host & Admin Workspace (`UC05`, `UC06`, `UC11`):** Delivers authentication flows (`/login`, `/register`, `/forgot-password`), the Event Management Dashboard (`/dashboard`), QR code generation, and custom frame/sticker asset management.
- **Technology / Framework:**
  - **Core UI & Bundler:** React 19 (`19.1.0`), TypeScript (`~5.8.3`), Vite 6 (`6.3.5`).
  - **Styling & UI Primitives:** Tailwind CSS v4 (`4.1.7`), `class-variance-authority`, `clsx`, `tailwind-merge`, `lucide-react`, `sonner`.
  - **Canvas & Photo Editing:** **Fabric.js** (`^6.9.1`), HTML5 Canvas API.
  - **Routing, State & Forms:** React Router v7 (`7.6.2`), Zustand v5 (`5.0.5`), React Hook Form + Zod, Axios (`1.8.4`).
- **Communication Protocols:**
  - **To FastAPI Server:** `HTTPS / REST` (`application/json` for business operations and `multipart/form-data` for uploading photos and custom assets), authenticated via `Authorization: Bearer <JWT>`.
  - **To Cloud Storage (Cloudinary):** Direct `HTTPS (GET)` CDN requests (`crossOrigin="anonymous"`) to load frames, stickers, and uploaded photostrips into the Canvas editor.

#### 2.2. FastAPI Server (REST API Backend)
- **Responsibility:**
  - Central stateless application container exposing `/api/v1` endpoints (`auth`, `users`, `events`, `layouts`, `assets`, `photos`, `health`), enforcing input validation, authentication, and RBAC (`guest`, `host`, `admin`).
  - **Authentication & RBAC (`auth`, `users`):** Manages registration, login, Google OAuth verification, password reset workflows, `bcrypt` password hashing, HS256 JWT issuance/verification, and instant token revocation via `session_revision`.
  - **Session & Event Lifecycle (`events`):** Manages Event CRUD, unique join codes, in-memory QR code PNG rendering (`qrcode` + `Pillow` + `io.BytesIO`), and `guest_sessions`.
  - **Layouts, Assets & Photo Pipeline (`layouts`, `assets`, `photos`):** Serves layout definitions (`GET /api/v1/layouts`) and active frames (`GET /api/v1/frames`), manages sticker/frame uploads and GIN-indexed tag queries (`assets.tags`), handles photo creation (`POST /api/v1/photos`), multipart upload validation (`POST /api/v1/photos/upload` — `JPEG`/`PNG`/`WEBP`, `<= 5 MB`, `1x4`/`2x2`/`polaroid`/`single`), event album retrieval (`GET /api/v1/photos/event/{event_id_or_code}`), Cloudinary storage offloading, and PostgreSQL metadata persistence.
- **Technology / Framework:**
  - **Runtime & Web Framework:** Python 3, FastAPI (`>=0.115.0`), Uvicorn (`>=0.30.0`, ASGI).
  - **ORM & Validation:** SQLAlchemy 2.0 (Async), `asyncpg`, Alembic (`>=1.13.1`), Pydantic v2 & `pydantic-settings`.
  - **Security & Integrations:** `python-jose[cryptography]`, `passlib[bcrypt]`, `python-multipart`, `httpx`, `cloudinary` SDK, `Pillow`, `qrcode[pil]`.
- **Communication Protocols:**
  - **From Web App:** `HTTPS / REST` (`JSON`, `multipart/form-data`) and PNG byte streams for QR codes.
  - **To PostgreSQL Database:** Asynchronous `TCP / PostgreSQL Wire Protocol` (`:5432`) via `asyncpg`.
  - **To Cloud Storage (Cloudinary):** Signed server-to-server `HTTPS / REST API` calls offloaded via `asyncio.to_thread()`.
  - **To Google OAuth 2.0:** Outbound `HTTPS` token verification requests.

#### 2.3. PostgreSQL Database (Relational Data Store)
- **Responsibility:**
  - Provides durable, **ACID-compliant** relational persistence for identity records (`users`, `password_resets`), event configurations (`events`, `guest_sessions`), media records (`photos`, `photo_reactions`), asset taxonomies (`assets` with `JSONB` tags indexed via a PostgreSQL **GIN Index**), and governance/moderation tables (`reports`, `audit_logs`).
- **Technology / Framework:**
  - **Database Engine:** PostgreSQL 16 (`postgres:16-alpine` in `docker-compose.yml`).
  - **Schema Versioning:** Alembic Migrations.
- **Communication Protocols:**
  - **From FastAPI Server:** Exclusive access over internal `TCP / PostgreSQL Wire Protocol` (`:5432`) via `asyncpg` (with `TLS/SSL` in cloud deployments), isolated from public client networks.

#### 2.4. External Systems (Cloudinary & Google OAuth 2.0)
- **Cloud Storage — Cloudinary:** Offloads all binary media storage (photostrips, frames, transparent PNG stickers) from the stateless compute tier and serves assets globally via `HTTPS` Edge CDN.
- **Google OAuth 2.0:** External identity provider validating Google Sign-In ID tokens for Host authentication (`GOOGLE_CLIENT_ID`).

### 3. Inter-Container Communication Matrix

| Source | Target | Protocol & Port / Payload | Security & Authentication | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Guest / Host / Admin** | **Web App (SPA)** | `HTTPS` (`:443`) / `HTTP :5173` (Local) | TLS, Role-guarded client routes | Interactive UI for capture, layout/frame selection, editing, and event management |
| **Web App (SPA)** | **FastAPI Server** | `HTTPS / REST` (`JSON`, `multipart/form-data`, PNG stream) | `JWT Bearer Token` (Host/Admin/Guest), CORS | Auth, event/asset CRUD, QR generation, and photo uploads |
| **Web App (SPA)** | **Cloud Storage (Cloudinary)** | `HTTPS / HTTP/2` (CDN `GET`) | TLS, CORS (`crossOrigin="anonymous"`) | Direct rendering of frames, stickers, and photostrips in browser/Canvas |
| **FastAPI Server** | **PostgreSQL Database** | `TCP / PostgreSQL Wire Protocol` (`:5432`, `asyncpg`) | DB credentials, private network, TLS (Prod) | ACID persistence & GIN-indexed JSONB asset queries |
| **FastAPI Server** | **Cloud Storage (Cloudinary)** | `HTTPS / REST API` | Server-side `API Key` & `API Secret` | Upload and delete photostrips, frames, and stickers |
| **FastAPI Server** | **Google OAuth 2.0** | `HTTPS / OAuth 2.0` | `GOOGLE_CLIENT_ID` token verification | Validate Host Google Sign-In ID tokens |

### 4. Key End-to-End Inter-Container Runtime Flows

1. **Guest Onboarding & Camera Capture (`UC01`–`UC02`):**
   `Guest` scans QR or enters event code in `Web App` → `FastAPI Server` validates active `Event` in `PostgreSQL` and issues a scoped `GuestSession` JWT → `Guest` captures photos via WebRTC `getUserMedia`.
2. **Layout/Frame Selection & Photo Editor Upload (`UC03`):**
   `Guest` selects a layout (`1x4`, `2x2`, `polaroid`, `single`) and frame in `Web App` (fetched from `FastAPI Server` `/api/v1/layouts`, `/api/v1/frames`, and `Cloudinary` CDN), decorates the strip in the Fabric.js Canvas Photo Editor, and persists the final image via `POST /api/v1/photos/upload` (or `POST /api/v1/photos`) → `FastAPI Server` validates the payload, uploads to `Cloudinary`, and saves the `Photo` record in `PostgreSQL` (displayed in the Event Album via `GET /api/v1/photos/event/{event_id_or_code}`).

### 5. C4 Model — Level 3: Component Diagrams (Frontend & Backend)

#### 5.1. Frontend Container — Component Diagram

**Performed by:** Trần Quang Minh | **Reviewed by:** All members of Group 03 | **Edited by:** Trần Quang Minh, Phạm Nguyễn Thanh Tùng

The SnapBooth frontend (`src/frontend/src/`) is a React 19 and TypeScript application built with Vite 6. It runs in the browser, where hosts sign in (`Host Auth`, `DashboardPage`) and guests enter an event (`JoinPage`, `EventPage`), select layouts/frames (`LayoutFramePicker`), capture photos (`CameraCapture` / `Studio`), edit a strip on a Fabric.js canvas (`Editor`), and upload or download the final result. The frontend calls the FastAPI backend over HTTP (`/api/v1`) for authentication, layouts/frames, sticker/frame assets, and event photo persistence.

```mermaid
flowchart TB
    subgraph FE["SnapBooth Frontend · Container · React 19 / TypeScript"]
        NAV["Navigation & Event Entry<br/>(app/router.tsx, JoinPage)"]
        AUTH["Host Auth & Dashboard<br/>(features/auth/*, DashboardPage)"]
        ROOM["Event Room & Live Album<br/>(features/events/EventPage)"]
        PICK["Layout & Frame Picker<br/>(features/studio/LayoutFramePicker)"]
        CAM["Camera Capture & Composition<br/>(features/camera/*, features/studio/Studio)"]
        EDIT["Fabric.js Photo Editor<br/>(features/studio/Editor, AssetPicker)"]
        API["API Client & Auth Session<br/>(lib/api.ts, stores/authStore.ts)"]
        DEMO["Album & Live Wall Preview<br/>(features/landing/LandingPage)"]

        NAV -->|Shows preview on home page| DEMO
        NAV -->|Opens host forms| AUTH
        NAV -->|Checks dashboard token| API
        NAV -->|Opens event by code| ROOM
        AUTH -->|Submits forms / saves token| API
        ROOM -->|Fetches saved event photos| API
        ROOM -->|Opens layout & frame selector| PICK
        PICK -->|Fetches layouts & frames| API
        PICK -->|Passes layout & frame selection| CAM
        ROOM -->|Opens Studio capture| CAM
        CAM -->|Uploads captured strip| API
        CAM -->|Passes photos & layout| EDIT
        EDIT -->|Requests frames & stickers| API
    end

    BE["SnapBooth Backend<br/>(Container · FastAPI)"]
    API -->|HTTPS / JSON| BE

    classDef component fill:#eaf2fa,stroke:#345978,color:#142e45
    classDef container fill:#29465d,stroke:#173044,color:#ffffff
    class NAV,AUTH,ROOM,PICK,CAM,EDIT,API,DEMO component
    class BE container
    style FE fill:#f8fafc,stroke:#7890a2
```

Each box inside the frontend boundary represents a component or a group of closely related modules in `src/frontend/src/`. Read each arrow from the caller to the component it uses.

| Frontend Component | Responsibility | Relationships |
| --- | --- | --- |
| **Navigation & Event Entry** (`app/router.tsx`, `features/join/JoinPage.tsx`) | Maps host and guest URLs (`/`, `/login`, `/register`, `/forgot-password`, `/join`, `/e/:code`, `/dashboard`). The join form normalizes the event code and opens `/e/:code`. | Shows **Album & Live Wall Preview** on the home page, opens **Host Auth & Dashboard** for account routes, and opens **Event Room & Live Album** for an event link. Reads the stored token from **API Client & Auth Session** before showing `/dashboard`. |
| **Host Auth & Dashboard** (`features/auth/*`, `features/events/DashboardPage.tsx`) | Provides host registration, sign-in, password-recovery forms, and the authenticated Host dashboard. | Sends form data through **API Client & Auth Session**. After a successful login it saves the returned token and user profile in Zustand and navigates to `/dashboard`. |
| **Event Room & Live Album** (`features/events/EventPage.tsx`) | Displays the event code, nickname input, studio launch actions, and the live event photo grid loaded from PostgreSQL (falling back to placeholder images when empty). | **Navigation & Event Entry** supplies the route. Fetches saved photos via **API Client & Auth Session** (`GET /api/v1/photos/event/{code}`), opens **Layout & Frame Picker** → **Camera Capture**, or launches **Studio** → **Fabric.js Photo Editor**. |
| **Layout & Frame Picker** (`features/studio/LayoutFramePicker.tsx`, `features/studio/api.ts`) | Lets guests browse and select supported layouts (`single`, `2x2`, `1x4`, `polaroid`) and themed frame overlays before shooting. | Invoked by **Event Room & Live Album**; fetches `/api/v1/layouts` and `/api/v1/frames` via **API Client & Auth Session** and passes the chosen `StudioSelection` to **Camera Capture**. |
| **Camera Capture & Composition** (`features/camera/CameraCapture.tsx`, `photoComposition.ts`, `features/studio/Studio.tsx`) | Opens the camera with `getUserMedia`, runs the countdown (`3s`/`5s`/`10s`), supports mirror toggle and local file selection, and composites multi-shot strips. | Receives `StudioSelection` or event code from **Event Room** / **Layout & Frame Picker**. Persists captured strips via `POST /api/v1/photos` (**API Client & Auth Session**) or passes ordered image URLs, layout, and draft state to **Fabric.js Photo Editor**. |
| **Fabric.js Photo Editor** (`features/studio/Editor.tsx`, `AssetPicker.tsx`, `layout.ts`) | Composes the strip on a Fabric.js (`6.9.1`) canvas. Guests can apply frames, stickers, text, and filters (`Gốc`, `Vintage`, `B&W`, `Warm`, `Pastel`), undo/redo changes, and download a PNG. | Uses images and layout from **Camera Capture & Composition**. Its `AssetPicker` requests frames/stickers through **API Client & Auth Session** and returns the selected asset to the canvas. |
| **API Client & Auth Session** (`lib/api.ts`, `stores/authStore.ts`) | The Axios client (`baseURL: /api/v1`) sends HTTP requests. The Zustand store holds the host token and profile in session or local storage according to "Remember me." | **Host Auth** writes the session and **Navigation & Event Entry** reads it. Attaches the bearer header, clears the session on HTTP `401`, and carries layout, frame, asset, and photo requests to **SnapBooth Backend**. |
| **Album & Live Wall Preview** (`features/landing/LandingPage.tsx`, `components/Photo.tsx`) | Shows sample guest album and venue photo-wall previews on the landing page using bundled `/landing/p1.jpg`–`p4.jpg` images. | **Navigation & Event Entry** opens the landing page, which renders the preview grids using the shared `Photo` component. |

#### 5.2. Backend Container — Component Diagram

---

## D - Deployment Diagram

**Performed by:** Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. Deployment Architecture Overview

The **Deployment Diagram** maps the logical containers from Section C onto client devices, local containerized development (`docker-compose.yml`), and the target cloud hosting topology:
1. **Zero Local Disk Policy:** The `FastAPI Server` compute container stores zero persistent media on local disk; images reside on **Cloudinary CDN** while QR PNGs are rendered in memory (`io.BytesIO`).
2. **Mandatory HTTPS in Production:** Enforces TLS 1.3 across browser-facing endpoints so mobile browsers unlock WebRTC `getUserMedia` camera access.
3. **Cloud & Local Parity:** `src/backend/app/core/config.py` normalizes `postgres://` / `postgresql://` to `postgresql+asyncpg://` and sets `DB_PREPARED_STATEMENT_CACHE_SIZE=0` for compatibility with both local Docker PostgreSQL (`snapbooth_postgres`) and managed PgBouncer/Neon/Supabase instances.

### 2. Deployment Diagram (Mermaid)

```mermaid
%%{init: {
  'theme': 'base',
  'flowchart': { 'nodeSpacing': 55, 'rankSpacing': 75, 'curve': 'basis' },
  'themeVariables': {
    'edgeLabelBackground': '#ffffff',
    'fontFamily': 'Segoe UI, Roboto, Arial, sans-serif',
    'fontSize': '12.5px'
  }
}}%%
flowchart TB
    classDef device fill:#08427B,stroke:#052E56,color:#ffffff,stroke-width:2px;
    classDef gateway fill:#0F766E,stroke:#115E59,color:#ffffff,stroke-width:2px;
    classDef container fill:#1168BD,stroke:#0B4884,color:#ffffff,stroke-width:2px;
    classDef db fill:#1168BD,stroke:#0B4884,color:#ffffff,stroke-width:2px;
    classDef extCloud fill:#6C757D,stroke:#495057,color:#ffffff,stroke-width:2px,stroke-dasharray: 5 3;

    %% ==================== 1. CLIENT DEVICES ====================
    subgraph client_tier["📱 Physical Client Devices Tier [End-User Hardware]"]
        direction LR
        guest_dev["📱 <b>«device» Guest Smartphone / Browser</b><br/>iOS Safari ≥ 16 / Android Chrome ≥ 110<br/>────────────────────<br/>📦 Runs: <b>Web App (SPA)</b><br/>WebRTC Camera & Canvas Editor"]:::device

        host_dev["💻 <b>«device» Host / Admin Workstation</b><br/>Desktop / Tablet Modern Browser<br/>────────────────────<br/>📦 Runs: <b>Web App (SPA)</b><br/>Event Dashboard & Asset Management"]:::device
    end

    %% ==================== 2. NETWORK / TLS EDGE ====================
    internet_edge(["🔒 <b>Internet / TLS Security Boundary</b><br/>HTTPS (:443) in Prod | localhost HTTP in Dev"]):::gateway

    %% ==================== 3. COMPUTE & DATA NODES ====================
    subgraph vercel_node["☁️ «node» Vercel Edge Network (Local Dev: Vite Dev Server :5173)"]
        spa_bundle["📦 <b>Static Build: Web App (SPA)</b><br/>[React 19 + TypeScript + Vite 6]<br/>HTML, JS & Tailwind v4 CSS Bundles"]:::container
    end

    subgraph render_node["☁️ «node» Render Web Service (Local Dev: Uvicorn ASGI :8000)"]
        fastapi_c["⚙️ <b>Container: FastAPI Server</b><br/>[Python 3, FastAPI, SQLAlchemy Async]<br/>REST API (/api/v1) & In-Memory QR"]:::container
    end

    subgraph db_node["🐳 «node» Neon / Supabase Managed DB (Local Dev: Docker Engine)"]
        postgres_c[("🗄️ <b>ContainerDb: snapbooth_postgres</b><br/>[postgres:16-alpine + Alembic]<br/>Volume: snapbooth_postgres_data")]:::db
    end

    %% ==================== 4. EXTERNAL SAAS CLOUD NODES ====================
    cloudinary_node["☁️ <b>«external cloud» Cloudinary Platform & CDN</b><br/>Object Storage for Photostrips, Frames & Stickers<br/>(CORS: crossOrigin='anonymous')"]:::extCloud

    google_node["🔐 <b>«external cloud» Google OAuth 2.0</b><br/>Host Sign-In ID Token Verification"]:::extCloud

    %% ==================== NODE STYLING ====================
    style client_tier fill:#F8FAFC,stroke:#475569,stroke-width:1.5px,stroke-dasharray: 6 4,color:#0F172A
    style vercel_node fill:#EFF6FF,stroke:#1D4ED8,stroke-width:2px,color:#0F172A
    style render_node fill:#EFF6FF,stroke:#1D4ED8,stroke-width:2px,color:#0F172A
    style db_node fill:#F0FDF4,stroke:#15803D,stroke-width:2px,color:#0F172A

    %% ==================== 5. NETWORK LINKS & PROTOCOLS ====================
    guest_dev -->|"4G/5G / Wi-Fi<br/>[HTTPS :443 / HTTP Local]"| internet_edge
    host_dev -->|"Broadband / Wi-Fi<br/>[HTTPS :443 / HTTP Local]"| internet_edge

    internet_edge -->|"Downloads SPA Bundle<br/>[HTTPS :443 / HTTP/2]"| spa_bundle
    internet_edge -.->|"Fetches Frames/Stickers/Photos via CDN<br/>[HTTPS :443 / CORS]"| cloudinary_node
    internet_edge -->|"REST API Calls & Photo Uploads<br/>[HTTPS :443 / JSON, Multipart]"| fastapi_c

    fastapi_c -->|"Signed Upload/Delete<br/>[HTTPS :443 / REST API]"| cloudinary_node
    fastapi_c -->|"Verifies Google ID Token<br/>[HTTPS :443 / OAuth 2.0]"| google_node
    fastapi_c -->|"Async SQL & GIN Queries<br/>[TCP :5432 / asyncpg]"| postgres_c
```

### 3. Container-to-Infrastructure Mapping (Cloud Production vs. Local Dev)

| Section C Container | Cloud Production Node | Local Development Node (`docker-compose.yml`) | Protocol & Port |
| :--- | :--- | :--- | :--- |
| **Web App (SPA)** | **Vercel Edge Network** (static `dist/` hosting) & Client Browsers | **Vite Dev Server** (`localhost:5173`) | `HTTPS :443` (Prod) / `HTTP :5173` (Local) |
| **FastAPI Server** | **Render Web Service** (Linux container running `Uvicorn ASGI`) | Local Python ASGI (`uvicorn app.main:app --reload --port 8000`) | `HTTPS :443` → internal `:8000` |
| **PostgreSQL Database** | **Neon / Supabase Managed PostgreSQL** (PostgreSQL 16) | **Docker Compose Container** `snapbooth_postgres` (`postgres:16-alpine`, volume `snapbooth_postgres_data`) | `TCP + TLS :5432` (Prod) / `TCP :5432` (Local) |
| **Cloud Storage** | **Cloudinary Cloud & Global Edge CDN** | **Cloudinary Cloud** (credentials via `.env`) | `HTTPS :443` (REST & CDN) |
| **Identity Provider** | **Google OAuth 2.0** | **Google OAuth 2.0** (`GOOGLE_CLIENT_ID`) | `HTTPS :443` |

### 4. Infrastructure Node Specifications

- **Physical Client Device Nodes (`Guest Smartphone` & `Host/Admin Workstation`):** Execute the **Web App (SPA)** in modern browsers (iOS Safari `>= 16`, Android Chrome `>= 110`, Desktop Chrome/Edge/Firefox/Safari), handling local WebRTC capture and HTML5 Canvas / Fabric.js editing. Communicate over `HTTPS (:443)` in production or `HTTP` on `localhost`.
- **Frontend Hosting Node (`Vercel Edge Network` / `Vite Dev Server`):** Serves compiled React 19 + Vite 6 + Tailwind v4 bundles over `HTTPS (:443)` (`HTTP/2` + `TLS 1.3`), ensuring secure-origin compliance for mobile WebRTC cameras.
- **Backend Compute Node (`Render Web Service` / `Uvicorn ASGI`):** Runs the stateless **FastAPI Server** container (`/api/v1/auth`, `users`, `events`, `layouts`, `assets`, `photos`, `health`), accepting `HTTPS (:443)` (proxied to `:8000`) and initiating outbound `TCP (:5432)` to PostgreSQL and `HTTPS (:443)` to Cloudinary and Google OAuth.
- **Database Node (`Neon / Supabase PostgreSQL` / `Docker Engine`):** Runs PostgreSQL 16 (`snapbooth_postgres` in `docker-compose.yml` with persistent volume `snapbooth_postgres_data` and `pg_isready` healthchecks), serving **FastAPI Server** exclusively over `TCP (:5432)` via `asyncpg`.
- **External Cloud Nodes (`Cloudinary Platform` & `Google OAuth 2.0`):** Accessed over `HTTPS (:443)` for offloaded media storage/CDN delivery (`crossOrigin="anonymous"`) and Host OAuth token verification.

### 5. Network & Communication Protocols Summary (HTTPS, TCP)

| Protocol | Port | Communicating Nodes | Technical Purpose & Security Enforcement |
| :--- | :---: | :--- | :--- |
| **HTTPS** *(HTTP/1.1 & HTTP/2 over TLS 1.3)* | `443` | Client Devices ↔ Vercel, Render (`FastAPI`), Cloudinary; Render ↔ Cloudinary, Google OAuth | Encrypts SPA delivery, REST JSON/Multipart payloads, JWT tokens, and cloud API credentials; satisfies browser secure-context rules for mobile WebRTC cameras. |
| **TCP** *(PostgreSQL Wire Protocol + TLS)* | `5432` | Render (`FastAPI Server`) ↔ Neon/Supabase DB *(or local Docker `snapbooth_postgres`)* | Connection-pooled asynchronous SQL execution and ACID transactions via `asyncpg` over isolated data-tier links. |

---

## E - Implement 2 Functional Groups using Spec Kit

**Performed by:** ... | **Reviewed by:** ... | **Edited by:** ...

---

## F - AI Usage Report and Weekly Report

**Performed by:** ... | **Reviewed by:** ... | **Edited by:** ...

---

## Submission Verification & Git Commit Log
