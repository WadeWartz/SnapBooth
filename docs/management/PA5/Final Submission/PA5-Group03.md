# PA5-2026 — SnapBooth

**CS300 / CSC13002 — Introduction to Software Engineering**\
**Project Assignment 5 (PA5-2026)**\
**Team:** Group 03\
**Project:** SnapBooth

---

## Contents

- [A - Test Plan and Test Cases](#a---test-plan-and-test-cases)
  - [1. Test Plan](#1-test-plan)
  - [2. Test Cases & Execution — UC01 & UC02](#2-test-cases--execution--uc01--uc02)
  - [3. Test Cases & Execution — UC03 & UC04](#3-test-cases--execution--uc03--uc04)
  - [4. Test Cases & Execution — UC08 & UC10](#4-test-cases--execution--uc08--uc10)
  - [5. Test Cases & Execution — UC09 & UC12](#5-test-cases--execution--uc09--uc12)
  - [6. Test Cases & Execution — UC05 & UC06](#6-test-cases--execution--uc05--uc06)
  - [7. Test Cases & Execution — UC07 & UC11](#7-test-cases--execution--uc07--uc11)
  - [8. Test Execution Summary & Bug Report](#8-test-execution-summary--bug-report)
- [B - Final Product Demo](#b---final-product-demo)
  - [1. Brief Introduction](#1-brief-introduction)
  - [2. Technical Overview](#2-technical-overview)
- [C - Reflective Report](#c---reflective-report)
  - [1. Team Experience](#1-team-experience)
  - [2. Spec Kit Experience](#2-spec-kit-experience)
  - [3. AI Tools Usage](#3-ai-tools-usage)
  - [4. SDLC Feedback](#4-sdlc-feedback)
  - [5. Individual Contributions](#5-individual-contributions)
- [D - Final Submission, Spec Kit & AI Usage Report](#d---final-submission-spec-kit--ai-usage-report)
  - [1. Spec Kit Artifacts Inventory & AI Usage Report](#1-spec-kit-artifacts-inventory--ai-usage-report)

---

## A - Test Plan and Test Cases

**Performed by:** Phạm Nguyễn Thanh Tùng *(Test Plan & Consolidation)*, Nguyễn Minh Hoàng, Trần Quang Minh, Phan Ngọc Duy, Phạm Lâm Quyền | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. Test Plan

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

#### 1.1. Test Objectives and Scope
- **Test Objectives:**
  1. Verify that all SnapBooth functional groups (`UC01`–`UC12`) operate end-to-end across the React SPA, FastAPI backend, PostgreSQL 16 database, Cloudinary CDN, Google OAuth 2.0, and Groq AI Concept Advisor without critical or high-severity defects.
  2. Validate that Spec Kit–generated test cases from PA3–PA4 have been reviewed, refined with edge cases, and manually executed against the integrated `main` branch.
  3. Verify Role-Based Access Control (RBAC) across `Guest` (`24h` scoped JWT), `Host` (`require_host`), and `Admin` (`require_admin`) boundaries, including `session_revision` token revocation and file upload constraints (`JPEG`/`PNG`/`WEBP`, `<= 5 MB`).
  4. Validate functional correctness and graceful fallback behavior of AI-powered recommendations (`POST /api/v1/ai/recommend`) when Groq returns valid themes or encounters timeouts/unavailable keys.
- **Test Scope:**
  - **In Scope:**
    - Manual functional testing (`>= 10` test cases per selected Use Case, `>= 50` total test cases across `UC01`, `UC02`, `UC03`, `UC04`, `UC08`, `UC09`, `UC10`, `UC12`).
    - Automated backend test suite verification (`pytest -v` in `src/backend/tests/`).
    - Cross-browser/responsive sanity checks on Desktop Chrome/Edge and Mobile Chrome/Safari (`localhost` / `HTTPS`).
  - **Out of Scope:**
    - High-concurrency load/stress testing beyond event demo scale.
    - Native mobile app testing (SnapBooth is a browser-based SPA).
    - Internal availability/SLA testing of third-party SaaS providers (Cloudinary, Google OAuth, Groq).

#### 1.2. Features to be Tested
| Feature Group | Related Use Cases | Key Endpoints & UI Routes Under Test |
|---|---|---|
| **Guest Join & Camera Studio** | `UC01`, `UC02` | `/join`, `/e/:code`, `POST /api/v1/events/join`, WebRTC `getUserMedia`, countdown (`3s`/`5s`/`10s`), mirror & retake |
| **Layout/Frame Selection, Photo Editor & Sharing** | `UC03`, `UC04` | `/e/:code` Studio (`Fabric.js` canvas, `1x1`/`2x2`/`1x4`/`polaroid`, 20-sticker cap, filters, text), `GET /api/v1/layouts`, `GET /api/v1/frames`, `POST /api/v1/photos/upload`, local export & share link |
| **Event Album, Bulk ZIP & Live Photo Wall Moderation** | `UC08`, `UC10` | `/e/:code/album`, `/wall/:code`, `/dashboard/events/:eventId`, lightbox, violation report, Host bulk `.zip` download, `Pending`/`Approved`/`Hidden` moderation |
| **AI Concept Advisor** | `UC09` | AI Advisor bar in Photo Editor, `POST /api/v1/ai/recommend` (theme/mood/color matching + fallback tray) |
| **System Admin Governance** | `UC12` | `/admin`, `/admin/assets`, Host suspend/unban, global asset moderation, reported photo resolution |

#### 1.3. Test Environment and Tools

- **Deployment & Local Environments:**

| Layer | Production (Cloud) | Local Development Parity |
|---|---|---|
| **Frontend** | **Vercel** (`React 19 + Vite 6 + TypeScript 5.8`, HTTPS for WebRTC) | `http://localhost:5173` (Vite Dev Server) |
| **Backend** | **Render** (`FastAPI + Python 3.10+ + Uvicorn ASGI`, `/api/v1/docs`) | `http://localhost:8000` (Uvicorn ASGI) |
| **Database** | **Neon** Managed PostgreSQL 16 (`asyncpg` SSL normalization) | Docker PostgreSQL 16 (`docker compose up -d postgres`, port `5432`) |
| **Seed & Migrations** | `alembic upgrade head` & `seed_data.py` | `DEMO2026`, `host@snapbooth.local`, `admin@snapbooth.local` |

- **External Services & Render Environment Variables:**

| Service / Purpose | Render Environment Keys | Role in System |
|---|---|---|
| **Cloudinary CDN** | `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Cloud media storage & CDN for stickers, frames, and photostrips |
| **Google OAuth 2.0** | `GOOGLE_CLIENT_ID` | Host sign-in via Google ID token verification |
| **Groq AI** | `GROQ_API_KEY`, `GROQ_MODEL` | AI Concept Advisor (`POST /api/v1/ai/recommend`) |
| **Brevo HTTP API** | `BREVO_API_KEY` | Transactional password reset emails over HTTPS (avoids Render's paid-tier limit on Google/SMTP mail) |
| **Runtime & Routing** | `APP_ENV`, `ENVIRONMENT`, `DEBUG`, `DATABASE_URL`, `CORS_ORIGINS`, `FRONTEND_URL` | Connects Vercel SPA, Render API, and Neon DB |

- **Testing & Tracking Tools:** Chrome DevTools, `pytest` (`src/backend/tests/`), Atlassian Jira (`SnapBooth_03`).

#### 1.4. Test Schedule and Responsibilities
| Task Key | Responsibility | Owner | Target Date |
|---|---|---|---|
| `SB-159` | Write Test Plan (Objectives, Scope, Features, Environment, Schedule, Criteria) | Phạm Nguyễn Thanh Tùng | Dec 14 |
| `SB-160` | Review, Refine & Execute Test Cases (`10+` cases) for `UC01` & `UC02` | Nguyễn Minh Hoàng | Dec 16 |
| `SB-161` | Review, Refine & Execute Test Cases (`10+` cases) for `UC03` & `UC04` | Trần Quang Minh | Dec 16 |
| `SB-162` | Design & Execute Test Cases (`10+` cases) for `UC08` & `UC10` | Phan Ngọc Duy | Dec 16 |
| `SB-163` | Design & Execute Test Cases (`10+` cases) for `UC09` & `UC12` | Phạm Lâm Quyền | Dec 16 |
| `SB-164` | Consolidate Test Execution Results, Bug Reports & Test Summary Table | Phạm Nguyễn Thanh Tùng | Dec 16 |

#### 1.5. Entry and Exit Criteria
- **Entry Criteria:**
  1. All Sprint 5 feature branches (`Backend`, `Frontend`, `DuyPhan_AI`) are integrated onto `main` (`SB-157`).
  2. `alembic upgrade head` and `python scripts/seed_data.py` execute cleanly on a fresh database.
  3. Backend and Frontend servers run locally with valid `.env` settings.
- **Exit Criteria:**
  1. At least 5 Use Cases tested with `>= 10` refined test cases each (`>= 50` total test cases executed).
  2. Every test case has a recorded Execution Date, Pass/Fail Status, and Actual Result.
  3. Every failed test case (and any defect discovered & fixed during testing) is linked to a Bug Report with full reproduction details.
  4. Zero open **Critical** or **High** severity bugs blocking the 15-minute live demo.

---

### 2. Test Cases & Execution — UC01 & UC02
**Performed by:** Nguyễn Minh Hoàng | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Nguyễn Minh Hoàng, Phạm Nguyễn Thanh Tùng

#### 2.1. Test Cases (`15` Cases — `UC01` & `UC02`)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC01-01` | `UC01` | **Join Active Event with Nickname:** Open `/join`, enter `DEMO2026`, submit nickname `"Minh Hoàng"` | Redirects to `/e/DEMO2026`, issues `24h` Guest JWT, displays Guest Studio | Pass | Pass | Passed as expected |
| `TC-UC01-02` | `UC01` | **Join Without Nickname Fallback:** Enter `DEMO2026` with empty nickname | System assigns fallback guest nickname and issues valid Guest JWT | Pass | Pass | Passed as expected |
| `TC-UC01-03` | `UC01` | **Join via QR Code on Mobile:** Scan event QR on `/dashboard/events/:eventId` from mobile browser | Opens production Vercel `/e/:code` URL without CORS errors and loads event info | **Fail** | Pass | Initial: Blocked by stale preview URL / CORS (`BUG-07`). Final: Passed |
| `TC-UC01-04` | `UC01` | **Join Draft / Locked / Expired Event:** Attempt `POST /api/v1/events/code/{code}/join` on `draft`, `locked`, or past-`end_time` event | Backend rejects with `403 Forbidden` and UI displays clear unavailable message | Pass | Pass | Passed as expected |
| `TC-UC01-05` | `UC01` | **Lookup During Render Cold Start:** Enter valid code on `/join` while Render backend is waking from cold start | Client retries transient 5xx/network error and loads event room cleanly | **Fail** | Pass | Initial: Failed immediately with `"Không thể tải thông tin sự kiện"` (`BUG-07`). Final: Passed |
| `TC-UC01-06` | `UC01` | **Update Guest Nickname:** Call `PATCH /api/v1/auth/guest/nickname` with valid Guest JWT | Returns `200 OK` and updates persisted `display_name` | Pass | Pass | Passed as expected |
| `TC-UC01-AUTH-01` | `UC05` (`Auth`) | **Google OAuth 2.0 Sign-In on Production:** Open `/login` on Vercel and click *"Tiếp tục với Google"* | Google Identity Services button renders and signs in Host via `POST /api/v1/auth/google` | **Fail** | Pass | Initial: Missing `VITE_GOOGLE_CLIENT_ID` on Vercel (`BUG-15`). Final: Passed |
| `TC-UC01-AUTH-02` | `UC05` (`Auth`) | **Forgot Password Email Delivery:** Submit registered Host email on `/forgot-password` in production | Hides `dev_reset_token` (`ENVIRONMENT=production`) and sends reset link via Brevo HTTP API | **Fail** | Pass | Initial: Gmail SMTP blocked on Render Free (`BUG-12`). Final: Passed via Brevo |
| `TC-UC01-AUTH-03` | `UC05` (`Auth`) | **Host Login CORS Preflight:** Submit email/password on `/login` from deployed Vercel origin | `OPTIONS /api/v1/auth/login` returns `200 OK` with `Access-Control-Allow-Origin` and logs in | **Fail** | Pass | Initial: `400 Bad Request` on `OPTIONS` preflight (`BUG-16`). Final: Passed |
| `TC-UC02-01` | `UC02` | **Camera Permission Denied Alert:** Deny browser camera permission in `/e/DEMO2026` | Displays inline alert instructing Guest to enable camera permissions instead of crashing | Pass | Pass | Passed as expected |
| `TC-UC02-02` | `UC02` | **Countdown (`3s`/`5s`/`10s`) & Visual Flash:** Select `3s`, `5s`, and `10s` timers and capture photo | Disables capture button during countdown, triggers flash, and captures shot | Pass | Pass | Passed as expected |
| `TC-UC02-03` | `UC02` | **Mirror Toggle & Instant Retake:** Toggle mirror preview, capture shot, then click Retake | Mirror state updates live; Retake discards shot cleanly for immediate re-capture | Pass | Pass | Passed as expected |
| `TC-UC02-04` | `UC02` | **Camera-Free Upload-to-Edit (`2x2`, `1x4`):** Click *"Tải ảnh từ máy lên để chỉnh sửa"*, choose `2x2` or `1x4`, upload/replace slots | No camera prompt; supports multi-slot selection, replacement, and enters Editor when full | **Fail** | Pass | Initial: Missing entry / broken `2x2` & `1x4` multi-slot flow (`BUG-05`). Final: Passed |
| `TC-UC02-05` | `UC02` | **Event Room CTA Clarity:** Inspect action buttons inside `/e/DEMO2026` Photobooth Studio card | Only 2 non-overlapping buttons appear (Camera Capture & Upload from Device) | **Fail** | Pass | Initial: Redundant 3rd *"Mở Fabric.js Photo Editor Studio"* button (`BUG-13`). Final: Passed |
| `TC-UC02-06` | `UC02` | **Upload Validation (`<= 5 MB`, MIME):** Upload `> 5 MB` file or non-image (`.txt`/`.pdf`) to `POST /api/v1/photos/upload` | Backend rejects with `413 Payload Too Large` or `400 Bad Request` | Pass | Pass | Passed as expected |

#### 2.2. Linked Defects Discovered & Fixed (`BUG-05`, `BUG-07`, `BUG-12`, `BUG-13`, `BUG-15`, `BUG-16`)

| Bug ID | Linked Test Case(s) | Description | Steps to Reproduce | Expected vs. Actual Result | Severity | Status |
|---|---|---|---|---|---|---|
| `BUG-05` | `TC-UC02-04` | Missing camera-free upload-to-edit flow and multi-photo (`2x2`, `1x4`) upload failure | Enter `/e/:code`, choose *"Tải ảnh từ máy lên để chỉnh sửa"*, select `2x2`/`1x4`, and upload photos | **Expected:** No camera prompt; multi-slot upload & re-selection work cleanly. **Actual:** Initially missing entry; first iteration failed on `2x2`/`1x4` multi-slot selection | High | Fixed (`e050e9d`, `3e24a06`) |
| `BUG-07` | `TC-UC01-03`, `TC-UC01-05` | Guest join via QR code or event code fails with connection/CORS errors | Scan QR on `/dashboard/events/:eventId` on mobile or join via `/join` during Render cold start | **Expected:** QR points to production Vercel origin, passes CORS, and retries cold-start 5xx. **Actual:** Stale preview URL/CORS mismatch blocked requests with `"Không thể tải thông tin sự kiện"` | Critical | Fixed (`e050e9d` + Vercel/Render Env) |
| `BUG-12` | `TC-UC01-AUTH-02` | Password reset emails missing in production, `ENVIRONMENT` flag unchecked, and Gmail SMTP blocked on Render Free tier | Submit `/forgot-password` on production Vercel and inspect inbox & Render logs | **Expected:** Hides `dev_reset_token` in production and sends reset link via HTTPS. **Actual:** No email initially; Gmail SMTP failed on Render Free (`Errno 101 Network is unreachable`). Resolved via **Brevo HTTP API** (`BREVO_API_KEY`) | High | Fixed (`2cfe552`, `0bc64fb`) |
| `BUG-13` | `TC-UC02-05` | Duplicate `"Mở Fabric.js Photo Editor Studio"` entry button in Event Room | Join `/e/:code` and inspect Photobooth Studio CTA buttons | **Expected:** Two non-overlapping flows (Camera Capture & Upload from Device). **Actual:** Redundant third button duplicated flows | Low | Fixed (`d107bc2`) |
| `BUG-15` | `TC-UC01-AUTH-01` | Google OAuth Sign-In disabled on production Vercel due to missing `VITE_GOOGLE_CLIENT_ID` | Open `/login` on Vercel and click *"Tiếp tục với Google"* | **Expected:** Google Identity Services button renders and signs in via `POST /api/v1/auth/google`. **Actual:** Toast showed missing `VITE_GOOGLE_CLIENT_ID` | High | Fixed (Google Cloud / Vercel / Render Env) |
| `BUG-16` | `TC-UC01-AUTH-03` | CORS preflight `OPTIONS /api/v1/auth/login` rejected with `400 Bad Request` on Render | Submit `/login` from deployed Vercel frontend and inspect Render logs | **Expected:** `OPTIONS` preflight returns `200 OK` with `Access-Control-Allow-Origin`. **Actual:** `400 Bad Request` due to mismatched/trailing-slash origin in `CORS_ORIGINS` | High | Fixed (Render `CORS_ORIGINS`) |

#### 2.3. Automated API Integration Verification (`UC01` & `UC02` — `pytest`)
- **Source:** `PA5-C-UC01-UC02-Test-Execution.md` (Executed Dec 14, re-verified on `main` @ `f4b642a`).
- **Scope & Result:** `tests/integration/test_guest_join.py` and `tests/integration/test_photo_upload.py` verify `20` API functional scenarios (`UC01-T01`–`UC01-T10`, `UC02-T01`–`UC02-T10`) covering normalized event-code lookup, custom/fallback guest nicknames, `403` guards on draft/locked/archived/expired events, `404` on soft-deleted/unknown events, and upload MIME/layout/empty-file validation (`21` collected `pytest` items in current `main` after adding `5 MB` size & provider checks; all pass with mocked Cloudinary and in-memory SQLite).
- **Documentation Note (`BUG-UC02-DOC-001` — Low / Open):** `specs/005-camera-capture/spec.md` still describes single-photo `POST /api/v1/photos` rather than the current layout-driven multi-shot flow and `POST /api/v1/photos/upload` multipart constraints (documented in PA4 revised `UC02` and verified in Section A.2.1 above).

---

### 3. Test Cases & Execution — UC03 & UC04
**Performed by:** Trần Quang Minh | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Trần Quang Minh, Phạm Nguyễn Thanh Tùng

#### 3.1. Test Cases (`15` Cases — `UC03` & `UC04`)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC03-01` | `UC03` | **Fetch Layouts & Active Frames:** Enter Studio and query `GET /api/v1/layouts` and `GET /api/v1/frames` | Renders supported layouts (`1x1`, `2x2`, `1x4`, `polaroid`) and active frames only | Pass | Pass | Passed as expected |
| `TC-UC03-02` | `UC03` | **Sticker Manipulation & Deletion:** Add sticker, drag/rotate/scale, and delete via button or `Delete`/`Backspace` | Smooth canvas transforms; visible delete button near header & keyboard `Delete` remove object | **Fail** | Pass | Initial: Delete button hidden on mobile & `Delete` key ignored (`BUG-04`). Final: Passed |
| `TC-UC03-03` | `UC03` | **20-Sticker Cap Enforcement:** Add 20 stickers to canvas, then attempt to add a 21st sticker | Blocks 21st sticker and displays toast (*"Maximum 20 stickers per strip"*) | Pass | Pass | Passed as expected |
| `TC-UC03-04` | `UC03` | **Custom Text Caption:** Add text layer, edit content, color, and position on Fabric.js canvas | Text renders crisply on canvas and exports in final PNG | Pass | Pass | Passed as expected |
| `TC-UC03-05` | `UC03` | **Color Filters & Error Clearing:** Trigger asset load error, switch to *"Bộ lọc"* tab, apply `Vintage`/`Warm`/`B&W`/`Pastel` | Prior error alert clears on tab switch/filter apply and filter renders cleanly | **Fail** | Pass | Initial: Stale CORS error stayed visible under Filters (`BUG-03`). Final: Passed |
| `TC-UC03-06` | `UC03` | **Switch Frame Overlay:** Select a frame, then switch to another frame in `AssetPicker` | Frame overlay updates without discarding captured shots or stickers | Pass | Pass | Passed as expected |
| `TC-UC03-07` | `UC03` | **CORS-Safe Canvas Export:** Composite Cloudinary frame + stickers (`crossOrigin="anonymous"`) and rasterize canvas | Canvas exports to PNG/JPEG blob without tainted-canvas `SecurityError` | Pass | Pass | Passed as expected |
| `TC-UC03-08` | `UC03` | **Save Decorated Strip to Event Album:** Click *"Lưu vào album"* in Studio footer and confirm | `AlbumSaveDialog` enables submit and uploads PNG to `POST /api/v1/photos/upload` (`201 Created`) | **Fail** | Pass | Initial: Disabled with `"Chờ kết nối API"` (`BUG-01`). Final: Passed |
| `TC-UC03-09` | `UC03` | **Frame Layout Aspect Filtering:** Upload `1x4` frame, open `2x2` Studio, check default filter & `1×1`/`2×2`/`1×4` chips | Frames auto-filter to match layout and allow switching filter chips without stretching | **Fail** | Pass | Initial: No layout tag/filter on upload or picker (`BUG-06`). Final: Passed |
| `TC-UC03-10` | `UC03` | **Pre-Capture Layout Picker Simplicity:** Click Camera or Upload in `/e/:code` and inspect modal | Modal shows only photo layout selection (`frame: null`), deferring frame choice to Studio | **Fail** | Pass | Initial: Redundant frame gallery loaded before capture (`BUG-14`). Final: Passed |
| `TC-UC04-01` | `UC04` | **Desktop Local PNG Download:** Click *"Xuất PNG"* on desktop Chrome/Edge | Downloads rendered photostrip `.png` file to local Downloads folder | Pass | Pass | Passed as expected |
| `TC-UC04-02` | `UC04` | **Shareable Photo Link:** Copy/open generated share link for an approved photo | Opens public photo view/album entry without requiring Host login | Pass | Pass | Passed as expected |
| `TC-UC04-03` | `UC04` | **iOS Safari & Messenger In-App Download:** Export PNG or download QR on iPhone Safari / Messenger | Triggers native iOS Share Sheet (`navigator.share({ files })`) or new-tab save fallback | **Fail** | Pass | Initial: `<a download>` / `saveAs()` ignored on iOS WebKit (`BUG-02`). Final: Passed |
| `TC-UC04-04` | `UC04` | **Authorized Individual Photo Download:** Download approved photo as same-event Guest or owning Host | Returns `200 OK` with original image stream | Pass | Pass | Passed as expected |
| `TC-UC04-05` | `UC04` | **Unauthorized Photo Download Guard:** Attempt download of `draft`, `hidden`, `deleted`, or cross-event photo | Backend rejects with `403 Forbidden` or `404 Not Found` | Pass | Pass | Passed as expected |

#### 3.2. Linked Defects Discovered & Fixed (`BUG-01`, `BUG-02`, `BUG-03`, `BUG-04`, `BUG-06`, `BUG-14`)

| Bug ID | Linked Test Case(s) | Description | Steps to Reproduce | Expected vs. Actual Result | Severity | Status |
|---|---|---|---|---|---|---|
| `BUG-01` | `TC-UC03-08` | Photo Editor Studio blocked by `"Chờ kết nối API"` when saving to event album | Enter Studio at `/e/:code`, decorate strip, click *"Lưu vào album"* | **Expected:** `AlbumSaveDialog` enables submit and uploads to `POST /api/v1/photos/upload`. **Actual:** `onSaveToAlbum` prop not passed in `EventPage.tsx`, leaving button disabled | Critical | Fixed (`e050e9d`) |
| `BUG-02` | `TC-UC04-03` | Image and QR downloads fail on iOS Safari and Messenger in-app browser | Export PNG or download QR on iPhone Safari / Messenger | **Expected:** Saves PNG to iOS Photos or opens native share sheet (`navigator.share`). **Actual:** `<a download>` / `saveAs()` ignored on iOS WebKit | High | Fixed (`e050e9d`) |
| `BUG-03` | `TC-UC03-05` | Stale CORS / image-load error persists when switching to Filters tab | Trigger asset load error in `Editor.tsx`, then switch to *"Bộ lọc"* and apply filter | **Expected:** Error alert clears on tab switch or filter apply. **Actual:** Stale CORS error remained visible | Medium | Fixed (`e050e9d`) |
| `BUG-04` | `TC-UC03-02` | Sticker deletion button hidden on mobile and missing keyboard shortcut | Add sticker on Fabric.js canvas, select it, press `Delete`/`Backspace` or view on mobile | **Expected:** Visible delete button near canvas header and `Delete`/`Backspace` removes object. **Actual:** Button scrolled out of view and `Delete` key did nothing | Low | Fixed (`e050e9d`) |
| `BUG-06` | `TC-UC03-09` | Uploaded frames lack layout dimensions (`1x1`, `2x2`, `1x4`), causing stretched frames | Upload a `1x4` frame, then select `2x2` layout in Studio | **Expected:** Frames tagged with `1x1`/`2x2`/`1x4` and auto-filtered in Studio. **Actual:** No layout tag or filter existed | Medium | Fixed (`47752b3`) |
| `BUG-14` | `TC-UC03-10` | Redundant frame selection step in Layout Picker before photo capture or upload | Click Camera or Upload in `/e/:code` and inspect pre-capture modal | **Expected:** Modal focuses solely on photo layout selection (`frame: null`), deferring frame choice to Studio Editor. **Actual:** Loaded entire frame gallery before capture | Low | Fixed (`28f1277`) |

#### 3.3. Automated Browser & API Regression Verification (`UC03` & `UC04`)
- **Source:** `PA5-A-UC03-UC04.md` (Executed Dec 15 via Playwright/Edge headless at revision `1c56e20` + `pytest` on `tests/test_layouts_photos.py`).
- **Scope & Result:** `43` automated checks executed (`33` browser scenarios + `10` API regression cases `API-01`–`API-10` in `tests/test_layouts_photos.py`). All `10` backend API cases pass on current `main` (`f4b642a`); `28 / 33` browser checks passed at `1c56e20`, validating layout slot order (`single`, `2x2`, `1x4`, `polaroid`), filters (`Warm`, `B&W`, `Vintage`, `Pastel`), undo/redo captions, 20-sticker boundary enforcement, Quick Edit PNG/JPEG export, and ZXing QR decoding.
- **Status Reconciliation Against Current `main` (`f4b642a`):**
  - `B03` (*Fabric cannot submit edited photo — `"Chờ kết nối API"`*): **Fixed** on `main` (`e050e9d`, tracked as `BUG-01` above; `EventPage.tsx` now passes `onSaveToAlbum`).
  - **Remaining UI/UX Observations (Non-Blocking for Demo):** `B01` (Fabric canvas export pixel dimensions differ from layout API metadata), `B02` (no toast alert when clicking the disabled 21st sticker tile, though the `20/20` cap blocks insertion), `B04` (returning to Camera Studio and re-entering Fabric Editor with a saved draft can leave export disabled), and `B05` (browser-cancelled download still displays `"Đã tải ảnh PNG."`).

---

### 4. Test Cases & Execution — UC08 & UC10
**Performed by:** Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phan Ngọc Duy, Phạm Nguyễn Thanh Tùng

#### 4.1. Test Cases (`10` Cases — `UC08` & `UC10`)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC08-01` | `UC08` | **Host Dashboard Live Counts:** Have guests join & upload photos, then inspect `/dashboard` | Displays accurate aggregated `photo_count` and `guest_count` | **Fail** | Pass | Initial: Counts stuck at `0` (`BUG-08`). Final: Passed |
| `TC-UC08-02` | `UC08` | **Event Album Gallery & Lightbox:** Open `/e/DEMO2026/album` and click an approved photo | Renders responsive gallery grid and opens high-res Lightbox preview | Pass | Pass | Passed as expected |
| `TC-UC08-03` | `UC08` | **Violation Report & Cancel Flow:** Open Report dialog in Lightbox, test *Cancel*, then submit valid report | *Cancel* closes without persisting; submit creates `Report` row (`201 Created`) | Pass | Pass | Passed as expected |
| `TC-UC08-04` | `UC08` | **QR PNG Download & Regeneration:** Click *"Tải QR"* and *"Tạo lại QR"* on `/dashboard/events/:eventId` | Downloads `512x512` `.png`; *"Tạo lại QR"* calls `POST /api/v1/events/{id}/qr` & updates URL | **Fail** | Pass | Initial: Downloaded `.svg`; regenerate showed placeholder (`BUG-08`). Final: Passed |
| `TC-UC08-05` | `UC08` | **Event Soft-Delete:** Click *"Xóa sự kiện"* and confirm in Manage Event | Calls `DELETE /api/v1/events/{id}`, sets `deleted_at`, and removes event from active list | **Fail** | Pass | Initial: Showed `"đang chờ kết nối máy chủ"` placeholder (`BUG-08`). Final: Passed |
| `TC-UC08-06` | `UC08` | **Host Bulk ZIP Download & Guest Guard:** Trigger Bulk ZIP as Host; attempt endpoint as Guest | Host receives `.zip` archive of approved photos; Guest receives `403 Forbidden` | Pass | Pass | Passed as expected |
| `TC-UC10-01` | `UC10` | **Host Pre-Moderation & Live Photo Wall:** Upload photo on moderated event (`is_moderated=True`), approve in Host Console | Photo enters `Pending`, disappears from public wall until approved, then appears on `/wall/:code` | Pass | Pass | Passed as expected |
| `TC-UC10-02` | `UC10` | **Hide & Restore Approved Photo:** Hide an approved photo in Host Console, verify Live Wall/Album, then restore from `Hidden` tab | Hidden photo leaves Live Wall/Album; restoring returns it to `Approved` state | **Fail** | Pass | Initial: Hidden photo still appeared as broken card on Live Wall when viewed with Host JWT (`BUG-17`). Final: Passed |
| `TC-UC10-03` | `UC10` | **Unmoderated Auto-Approve Mode:** Disable moderation (`is_moderated=False`) and upload a new photo | Photo immediately receives `approved` status and appears on Live Wall | Pass | Pass | Passed as expected |
| `TC-UC10-04` | `UC10` | **Empty Album / Live Wall Empty State:** Open `/e/:code/album` and `/wall/:code` for an event with `0` approved photos | Renders friendly empty-state UI without console errors and disables Bulk ZIP | Pass | Pass | Passed as expected |

#### 4.2. Linked Defects Discovered & Fixed (`BUG-08`, `BUG-17`)

| Bug ID | Linked Test Case(s) | Description | Steps to Reproduce | Expected vs. Actual Result | Severity | Status |
|---|---|---|---|---|---|---|
| `BUG-08` | `TC-UC08-01`, `TC-UC08-04`, `TC-UC08-05` | Host Dashboard counts stuck at `0`, QR downloads as `.svg`, and QR regenerate / soft-delete unimplemented | View `/dashboard` after guest uploads; click *"Tải QR"*, *"Tạo lại QR"*, or *"Xóa sự kiện"* on `/dashboard/events/:eventId` | **Expected:** Live `photo_count`/`guest_count`, `512x512` `.png` QR download, and wired `POST .../qr` & `DELETE .../events/{id}`. **Actual:** Counts stayed `0`, QR exported `.svg`, and buttons showed placeholder alerts | High | Fixed (`e050e9d`) |
| `BUG-17` | `TC-UC10-02` | Host-hidden photo still appears as broken card on Live Photo Wall & Public Album when viewed in Host browser | Hide a photo in Host Console (`/dashboard/events/:eventId`), then open `/wall/:code` or `/e/:code/album` in the same browser | **Expected:** `LiveWall.tsx` and `EventAlbumPage.tsx` display only `status === "approved"` photos. **Actual:** `GET /api/v1/photos/event/{code}` returns all statuses for Host JWT and frontend did not filter to `"approved"` | High | Fixed (`af6cf5b`) |

---

### 5. Test Cases & Execution — UC09 & UC12
**Performed by:** Phạm Lâm Quyền | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền, Phạm Nguyễn Thanh Tùng

#### 5.1. Test Cases (`20` Cases — `10` for `UC09` & `10` for `UC12`)

##### A. AI Concept Advisor (`UC09` — `10` Cases)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC09-01` | `UC09` | **Theme Prompt Matching (VN/EN):** Enter `"Đám cưới vintage"` or `"travel"` in *"Gợi ý AI"* and submit | Groq extracts canonical tags and returns matching active frames & stickers | **Fail** | Pass | Initial: Excluded frames & timed out at `3.0s` (`BUG-11`). Final: Passed |
| `TC-UC09-02` | `UC09` | **Empty / Short Prompt Guard:** Submit empty or `< 3`-char prompt in AI Concept Advisor | Client blocks API call and shows inline validation hint | Pass | Pass | Passed as expected |
| `TC-UC09-03` | `UC09` | **Host/Admin Asset Visibility & Guest Token Priority:** Host/Admin logged in same browser opens `/e/:code` AI Advisor | Uses `guestApi` token priority and recommends all active non-`Others` assets | **Fail** | Pass | Initial: Host token overrode guest scope & hid admin assets (`BUG-11`). Final: Passed |
| `TC-UC09-04` | `UC09` | **Canonical Tag Picker on Upload:** Upload sticker/frame in `/dashboard/assets` or `/admin/assets` | Displays canonical `GET /api/v1/ai/tags` theme/mood/color/`Others` picker | **Fail** | Pass | Initial: Used free-text comma input (`BUG-11`). Final: Passed |
| `TC-UC09-05` | `UC09` | **Type Filter in AI Results:** Toggle `Tất cả / Khung / Sticker` filter inside AI Advisor panel | Filters returned recommendations accurately by asset type | Pass | Pass | Passed as expected |
| `TC-UC09-06` | `UC09` | **`Others` & Inactive Asset Exclusion:** Tag an asset `Others` or mark `is_active=False`, then query AI | Excluded from AI recommendations (`strictly_excludes_others_and_inactive_assets`) | Pass | Pass | Passed as expected |
| `TC-UC09-07` | `UC09` | **Groq Timeout / Missing Key Fallback:** Simulate Groq timeout or unconfigured `GROQ_API_KEY` | Returns `200 OK` fallback recommendations with non-blocking banner | Pass | Pass | Passed as expected |
| `TC-UC09-08` | `UC09` | **Single-Shot Extraction Cache:** Submit the same prompt twice consecutively | Reuses cached tag extraction without redundant Groq API call | Pass | Pass | Passed as expected |
| `TC-UC09-09` | `UC09` | **Switch Back to Manual Library:** Switch from *"Gợi ý AI"* tab back to manual sticker/frame drawer | Preserves current Fabric.js canvas edits without resetting strip | Pass | Pass | Passed as expected |
| `TC-UC09-10` | `UC09` | **Apply AI Recommendation to Canvas:** Click an AI-recommended sticker/frame | Immediately adds sticker or applies frame onto Fabric.js canvas | Pass | Pass | Passed as expected |

##### B. System Admin Governance (`UC12` — `10` Cases)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC12-01` | `UC12` | **Non-Admin RBAC Guard:** Access `/admin` or `/api/v1/admin/*` as Guest or Host | Returns `403 Forbidden` / Access Denied UI | Pass | Pass | Passed as expected |
| `TC-UC12-02` | `UC12` | **Host Search, Filter & Suspend/Unban:** Filter Hosts (`All`/`Active`/`Banned`), suspend a Host, then unban | Updates Host status, increments `session_revision` (revoking old JWTs), and restores on unban | Pass | Pass | Passed as expected |
| `TC-UC12-03` | `UC12` | **Admin Event Management & Deletion:** Open `/admin` → *"Sự kiện"*, inspect Host events, and delete a policy-violating event | Lists all events via `GET /api/v1/admin/events` and soft-deletes via `DELETE /api/v1/admin/events/{id}` | **Fail** | Pass | Initial: Missing `/admin/events` tab & delete API (`BUG-10`). Final: Passed |
| `TC-UC12-04` | `UC12` | **Admin Hidden-Photo Queue Scope:** Host hides an unreported photo; Admin checks `/admin/photos` → *"Đã ẩn"* | Host-hidden unreported photos stay out of Admin's global hidden queue | **Fail** | Pass | Initial: Exposed all Host-hidden photos globally (`BUG-09`). Final: Passed |
| `TC-UC12-05` | `UC12` | **Self-Suspension Prevention:** Admin attempts to suspend their own Admin account | Blocked with `400`/`403` and Self-Suspension Warning | Pass | Pass | Passed as expected |
| `TC-UC12-06` | `UC12` | **Admin Asset Route & Header Navigation:** Navigate from `/` and `/dashboard` to `/admin/assets`; test Host vs. Admin delete | *"Quản trị Admin"* buttons appear on `/` & `/dashboard`; Admin manages all assets at `/admin/assets` | **Fail** | Pass | Initial: Missing `/admin/assets` separation & nav links (`BUG-10`). Final: Passed |
| `TC-UC12-07` | `UC12` | **Review & Resolve Reported Photo:** Open pending report in `/admin` and click Resolve / Hide Photo | Updates report status to `resolved` and hides/removes offending photo | Pass | Pass | Passed as expected |
| `TC-UC12-08` | `UC12` | **Report on Already-Deleted Photo:** Host deletes a reported photo before Admin resolves the report | Admin clicks Resolve/Dismiss and marks report `resolved` without `404` error | Pass | Pass | Passed as expected |
| `TC-UC12-09` | `UC12` | **Admin Dashboard KPIs & Pagination:** Load `/admin` overview and paginate Host/Photo/Report tables | Displays accurate live counts and safe pagination bounds | Pass | Pass | Passed as expected |
| `TC-UC12-10` | `UC12` | **Admin Audit Logging:** Perform Host suspend, photo hide, and event delete | Persists corresponding `AuditLog` entries with actor, action, and target | Pass | Pass | Passed as expected |

#### 5.2. Linked Defects Discovered & Fixed (`BUG-09`, `BUG-10`, `BUG-11`)

| Bug ID | Linked Test Case(s) | Description | Steps to Reproduce | Expected vs. Actual Result | Severity | Status |
|---|---|---|---|---|---|---|
| `BUG-09` | `TC-UC12-04` | Host-hidden photos exposed in Admin's global moderation queue | Hide a photo as Host in `/dashboard/events/:eventId`, then check `/admin/photos` → *"Đã ẩn"* | **Expected:** Only reported or Admin-hidden photos appear in Admin's hidden queue. **Actual:** All Host-hidden photos appeared globally | Medium | Fixed (`e050e9d`) |
| `BUG-10` | `TC-UC12-03`, `TC-UC12-06` | Missing Admin event deletion, Admin asset route separation, and Admin dashboard links | Log in as Admin, check `/` and `/dashboard` headers, and open `/admin` to manage events/assets | **Expected:** `/admin/events` and `/admin/assets` tabs exist, Hosts only delete own assets, and *"Quản trị Admin"* links appear on `/` & `/dashboard`. **Actual:** Tabs and navigation links were missing | High | Fixed (`e050e9d`, `c4f3465`) |
| `BUG-11` | `TC-UC09-01`, `TC-UC09-03`, `TC-UC09-04` | AI Concept Advisor fails to recommend uploaded themes/frames and lacks canonical tag picker | Upload frame/sticker tagged `travel`/`tet`/`wedding`, enter matching prompt in *"Gợi ý AI"* | **Expected:** AI extracts canonical tags and recommends all matching active non-`Others` frames & stickers. **Actual:** Excluded frames/host-scoped assets, used free-text tags, and timed out at `3.0s` | High | Fixed (`d130ab6`, `47752b3`, `3e24a06`, `f910230`, `04ab8ff`) |

---

### 6. Test Cases & Execution — UC05 & UC06
**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

#### 6.1. Test Cases (`10` Cases — `5` for `UC05` & `5` for `UC06`)

##### A. Host Authentication & Account (`UC05` — `5` Cases)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC05-01` | `UC05` | **Host Registration & Duplicate Email Guard:** Register new Host at `/register`, then re-submit same email | First submit returns `201 Created`; duplicate email returns `409 Conflict` | Pass | Pass | Passed as expected |
| `TC-UC05-02` | `UC05` | **Host Email/Password Login & CORS:** Submit valid credentials on `/login` from Vercel origin | `OPTIONS` & `POST /api/v1/auth/login` return `200 OK` and issue Host JWT | **Fail** | Pass | Initial: `400` on `OPTIONS` preflight (`BUG-16`). Final: Passed |
| `TC-UC05-03` | `UC05` | **Google OAuth 2.0 Sign-In:** Click *"Tiếp tục với Google"* on `/login` and complete Google popup | Verifies ID token via `POST /api/v1/auth/google` and redirects to `/dashboard` | **Fail** | Pass | Initial: Missing `VITE_GOOGLE_CLIENT_ID` on Vercel (`BUG-15`). Final: Passed |
| `TC-UC05-04` | `UC05` | **Forgot & Reset Password Flow:** Request reset at `/forgot-password`, open email link, set new password | Sends reset email via Brevo HTTP API without leaking `dev_reset_token`; updates password | **Fail** | Pass | Initial: Gmail SMTP blocked on Render Free (`BUG-12`). Final: Passed via Brevo |
| `TC-UC05-05` | `UC05` | **Refresh Token & `session_revision` Revocation:** Call `POST /api/v1/auth/logout` or suspend Host, then reuse old JWT | Protected endpoints reject old token with `401 Unauthorized` / `403 Forbidden` | Pass | Pass | Passed as expected |

##### B. Event Management Dashboard & QR (`UC06` — `5` Cases)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC06-01` | `UC06` | **Create Event & Auto-Generated Code:** Submit new event form on `/dashboard` (`title`, `start_time`, `end_time`, `layouts`) | Returns `201 Created` with unique uppercase event code and lists event on `/dashboard` | Pass | Pass | Passed as expected |
| `TC-UC06-02` | `UC06` | **Dashboard Live Counts (`photo_count`, `guest_count`):** Have guests join & upload, then reload `/dashboard` | Displays aggregated `photo_count` and `guest_count` per event | **Fail** | Pass | Initial: Counts stuck at `0` (`BUG-08`). Final: Passed |
| `TC-UC06-03` | `UC06` | **Event Lifecycle & Moderation Toggle:** Switch event between `Active`, `Locked`, `Archived` and toggle `is_moderated` | `PATCH /api/v1/events/{id}` persists state and enforces guest join/moderation rules immediately | Pass | Pass | Passed as expected |
| `TC-UC06-04` | `UC06` | **In-Memory PNG QR Download & Regeneration:** Click *"Tải QR"* and *"Tạo lại QR"* on `/dashboard/events/:eventId` | Downloads `512x512` `.png` pointing to production origin; regenerate calls `POST .../qr` | **Fail** | Pass | Initial: Downloaded `.svg` & stale origin (`BUG-07`, `BUG-08`). Final: Passed |
| `TC-UC06-05` | `UC06` | **Soft-Delete Event & Guest Guard:** Click *"Xóa sự kiện"* and confirm, then attempt `/e/:code` | `DELETE /api/v1/events/{id}` sets `deleted_at`, hides event from `/dashboard`, guest join returns `404` | **Fail** | Pass | Initial: Button showed placeholder alert (`BUG-08`). Final: Passed |

---

### 7. Test Cases & Execution — UC07 & UC11
**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

#### 7.1. Test Cases (`10` Cases — `5` for `UC07` & `5` for `UC11`)

##### A. Live Photo Wall & Host Moderation Console (`UC07` — `5` Cases)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC07-01` | `UC07` | **Moderation Queue Tab Filtering:** Open `/dashboard/events/:eventId` and switch `Pending` / `Approved` / `Hidden` tabs | Each tab accurately lists photos matching its `status` with live badge counts | Pass | Pass | Passed as expected |
| `TC-UC07-02` | `UC07` | **Approve Pending Photo to Live Wall:** Click *Approve* on a `Pending` photo while `/wall/:code` is open | `PATCH /api/v1/photos/{id}/moderate` updates status to `approved` and photo appears on `/wall/:code` | Pass | Pass | Passed as expected |
| `TC-UC07-03` | `UC07` | **Hide Approved Photo & Live Wall Sync:** Hide an approved photo in Host Console, then inspect `/wall/:code` | Photo is removed from `/wall/:code` and `/e/:code/album` even in Host's own browser | **Fail** | Pass | Initial: Broken card still shown for Host JWT (`BUG-17`). Final: Passed |
| `TC-UC07-04` | `UC07` | **Host-Hidden Scope Isolation:** Hide an unreported photo as Host, then inspect Admin `/admin/photos` → *"Đã ẩn"* | Unreported Host-hidden photo stays scoped to Host event and out of Admin global queue | **Fail** | Pass | Initial: Exposed globally in Admin queue (`BUG-09`). Final: Passed |
| `TC-UC07-05` | `UC07` | **Live Wall Slideshow, Wake Lock & Empty State:** Open `/wall/:code` in fullscreen on empty vs. populated event | Empty event shows friendly placeholder; populated event cycles slides every `8s` with sync badge | Pass | Pass | Passed as expected |

##### B. Asset & Sticker Library Management (`UC11` — `5` Cases)

| TC ID | Use Case | Test Scenario & Steps | Expected Result | Initial Run (Dec 11) | Final Run (Dec 13) | Actual Result & Linked Bug |
|---|---|---|---|---|---|---|
| `TC-UC11-01` | `UC11` | **Upload Sticker/Frame with Canonical Tags:** Upload PNG/WEBP (`<= 5 MB`) in `/dashboard/assets` with `theme`/`mood`/`color` | Uploads to Cloudinary via `POST /api/v1/assets` (`201 Created`) and persists `JSONB` tags | **Fail** | Pass | Initial: Used free-text comma input (`BUG-11`). Final: Passed |
| `TC-UC11-02` | `UC11` | **Frame Layout Tagging (`1x1` / `2x2` / `1x4`):** Upload a `1x4` frame in Asset Library and inspect tag badge | Saves `tags.layout = "1x4"` and renders `Frame · 1×4` badge in Studio & Library | **Fail** | Pass | Initial: Missing layout selector on upload (`BUG-06`). Final: Passed |
| `TC-UC11-03` | `UC11` | **Asset File Size & MIME Guard:** Attempt to upload `> 5 MB` image or `.txt`/`.svg` file to `POST /api/v1/assets` | Backend rejects with `413 Payload Too Large` or `400 Bad Request` before Cloudinary upload | Pass | Pass | Passed as expected |
| `TC-UC11-04` | `UC11` | **Host vs. Admin Asset Deletion RBAC:** Host attempts to delete Admin/system asset; Admin deletes any asset at `/admin/assets` | Host delete button hidden/returns `403` for non-owned assets; Admin deletes any asset | **Fail** | Pass | Initial: Missing `/admin/assets` route separation (`BUG-10`). Final: Passed |
| `TC-UC11-05` | `UC11` | **`Others` Tag Fallback & Search Filter:** Search by keyword or filter by theme/type in `/dashboard/assets` | Filters catalog accurately; assets tagged `Others` stay in manual library and out of AI | Pass | Pass | Passed as expected |

---

### 8. Test Execution Summary & Bug Report

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

#### 8.1. Summary Overview
- **Number of Features Tested:** `7` Feature Groups covering all `12` Use Cases (`UC01`–`UC12`)
- **Automated Verification Baseline (Post-Fix):**
  - **Backend (`pytest -v --tb=short`):** `209 passed`, `9 skipped` (PostgreSQL-only concurrency/seed checks), `0 failed` (re-verified `31 passed` on `test_guest_join.py`, `test_photo_upload.py`, and `test_layouts_photos.py`).
  - **Frontend (`tsc -b && vite build`):** `0` TypeScript or Vite bundling errors.
- **Defects Discovered & Resolved During Testing:** `17` bugs (`BUG-01`–`BUG-17`), all fixed on `main` (`e050e9d` .. `f291221`) and cloud environment configuration (Vercel / Render / Google Cloud / Brevo).

#### 8.2. Test Summary Table

| # | Feature / Use Case Group | Jira Key | Owner | Test Cases | Initial Run: Passed | Initial Run: Failed | Final Run: Passed | Final Run: Failed | Linked Bug IDs | Defects Fixed |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | `UC01` & `UC02` — Guest Join, Auth & Camera Studio | `SB-160` | Nguyễn Minh Hoàng | 15 | 8 | 7 | 15 | 0 | `BUG-05`, `BUG-07`, `BUG-12`, `BUG-13`, `BUG-15`, `BUG-16` | 6 / 6 |
| 2 | `UC03` & `UC04` — Layout/Frame, Photo Editor & Sharing | `SB-161` | Trần Quang Minh | 15 | 9 | 6 | 15 | 0 | `BUG-01`, `BUG-02`, `BUG-03`, `BUG-04`, `BUG-06`, `BUG-14` | 6 / 6 |
| 3 | `UC08` & `UC10` — Event Album, Dashboard & Live Wall | `SB-162` | Phan Ngọc Duy | 10 | 6 | 4 | 10 | 0 | `BUG-08`, `BUG-17` | 2 / 2 |
| 4 | `UC09` — AI Concept Advisor | `SB-163` | Phạm Lâm Quyền | 10 | 7 | 3 | 10 | 0 | `BUG-11` | 1 / 1 |
| 5 | `UC12` — System Admin Governance | `SB-163` | Phạm Lâm Quyền | 10 | 7 | 3 | 10 | 0 | `BUG-09`, `BUG-10` | 2 / 2 |
| 6 | `UC05` & `UC06` — Host Auth, Account & Event/QR Management | `SB-164` | Phạm Nguyễn Thanh Tùng | 10 | 4 | 6 | 10 | 0 | `BUG-07`, `BUG-08`, `BUG-12`, `BUG-15`, `BUG-16` | *(covered above)* |
| 7 | `UC07` & `UC11` — Host Moderation, Live Wall & Asset Library | `SB-164` | Phạm Nguyễn Thanh Tùng | 10 | 5 | 5 | 10 | 0 | `BUG-06`, `BUG-09`, `BUG-10`, `BUG-11`, `BUG-17` | *(covered above)* |
| **Total** | **7 Feature Groups (`UC01`–`UC12`)** | `SB-160`–`SB-164` | **Group 03** | **80** | **46** | **34** | **80** | **0** | `BUG-01`–`BUG-17` | **17 / 17** |

#### 8.3. Consolidated Bug Report Summary

| Bug ID | Linked Test Case(s) | Feature / Area | Jira Group | Severity | Status | Fix Commit(s) |
|---|---|---|---|---|---|---|
| `BUG-01` | `TC-UC03-08` | Photo Editor Studio (`UC03`) | `SB-161` | Critical | Fixed | `e050e9d` |
| `BUG-02` | `TC-UC04-03` | Photo & QR Download on iOS (`UC04`) | `SB-161` | High | Fixed | `e050e9d` |
| `BUG-03` | `TC-UC03-05` | Photo Editor Filters (`UC03`) | `SB-161` | Medium | Fixed | `e050e9d` |
| `BUG-04` | `TC-UC03-02` | Sticker Editing UX (`UC03`) | `SB-161` | Low | Fixed | `e050e9d` |
| `BUG-05` | `TC-UC02-04` | Direct Upload-to-Edit & Multi-Photo Upload (`UC02`) | `SB-160` | High | Fixed | `e050e9d`, `3e24a06` |
| `BUG-06` | `TC-UC03-09` | Frame Aspect Ratio Filtering (`UC03`) | `SB-161` | Medium | Fixed | `47752b3` |
| `BUG-07` | `TC-UC01-03`, `TC-UC01-05` | Guest Join via Code / QR & Preview Origin (`UC01`) | `SB-160` | Critical | Fixed | `e050e9d` + Env Config |
| `BUG-08` | `TC-UC08-01`, `TC-UC08-04`, `TC-UC08-05` | Host Dashboard Counts, PNG QR & Event Delete (`UC08`) | `SB-162` | High | Fixed | `e050e9d` |
| `BUG-09` | `TC-UC12-04` | Admin Hidden-Photo Moderation Scope (`UC10`, `UC12`) | `SB-163` | Medium | Fixed | `e050e9d` |
| `BUG-10` | `TC-UC12-03`, `TC-UC12-06` | Admin Event Management, `/admin/assets` & Navigation (`UC12`) | `SB-163` | High | Fixed | `e050e9d`, `c4f3465` |
| `BUG-11` | `TC-UC09-01`, `TC-UC09-03`, `TC-UC09-04` | AI Concept Advisor Asset Visibility, Frames & Taxonomy (`UC09`) | `SB-163` | High | Fixed | `d130ab6`, `47752b3`, `3e24a06`, `f910230`, `04ab8ff` |
| `BUG-12` | `TC-UC01-AUTH-02` | Password Reset Email & Brevo HTTP API on Render (`UC01`/Auth) | `SB-160` | High | Fixed | `2cfe552`, `0bc64fb` |
| `BUG-13` | `TC-UC02-05` | Duplicate Studio Entry Button (`UC02`) | `SB-160` | Low | Fixed | `d107bc2` |
| `BUG-14` | `TC-UC03-10` | Redundant Frame Selection in Layout Picker (`UC03`) | `SB-161` | Low | Fixed | `28f1277` |
| `BUG-15` | `TC-UC01-AUTH-01` | Google OAuth Sign-In on Production Vercel (`UC01`/Auth) | `SB-160` | High | Fixed | Vercel / Render Env Config |
| `BUG-16` | `TC-UC01-AUTH-03` | CORS Preflight `OPTIONS /api/v1/auth/login` `400` (`UC01`/Auth) | `SB-160` | High | Fixed | Render `CORS_ORIGINS` Config |
| `BUG-17` | `TC-UC10-02` | Hidden Photo Shown on Live Wall & Public Album for Host JWT (`UC10`) | `SB-162` | High | Fixed | `af6cf5b` |

#### 8.4. Detailed Bug Reports (`BUG-01` – `BUG-17`)

##### BUG-01: Photo Editor Studio blocked by "Chờ kết nối API" when saving to event album
- **Linked Test Case:** `TC-UC03-08` · **Severity:** Critical · **Status:** Fixed (`e050e9d`)
- **Description:** Entering the Fabric.js Photo Editor Studio from `EventPage.tsx` disabled the album submission button with `"Chờ kết nối API"` because the `onSaveToAlbum` callback prop was never passed to `<Studio>`.
- **Steps to Reproduce:** Join `/e/:code` as Guest → open Photo Editor Studio → decorate strip → click **"Lưu vào album"**.
- **Expected vs. Actual:** **Expected:** `AlbumSaveDialog` enables **"Gửi vào album"** and uploads PNG to `POST /api/v1/photos/upload`. **Actual:** Button stayed disabled with `"Chờ kết nối API"`.
- **Resolution:** Wired `onSaveToAlbum` in `src/frontend/src/features/events/EventPage.tsx` to invoke `uploadPhoto`.

##### BUG-02: Image and QR downloads fail on iOS Safari and Messenger in-app browser
- **Linked Test Case:** `TC-UC04-03` · **Severity:** High · **Status:** Fixed (`e050e9d`)
- **Description:** `<a download>` with `data:` URLs and `file-saver` `saveAs()` are blocked/ignored on iOS WebKit.
- **Steps to Reproduce:** Open `/e/:code` on iOS Safari or Messenger in-app browser → tap **"Xuất PNG"** or **"Tải QR"**.
- **Expected vs. Actual:** **Expected:** Saves PNG to iOS Photos or opens native share sheet. **Actual:** No file was saved.
- **Resolution:** Created `src/frontend/src/lib/download.ts` (`downloadImageBlob`, `downloadImageDataUrl`) prioritizing `navigator.share({ files })` on iOS with new-tab fallback.

##### BUG-03: Stale CORS / image-load error persists when switching to Filters tab
- **Linked Test Case:** `TC-UC03-05` · **Severity:** Medium · **Status:** Fixed (`e050e9d`)
- **Description:** In `Editor.tsx`, switching to **"Bộ lọc"** or applying a filter did not clear a prior frame/sticker load error.
- **Steps to Reproduce:** Trigger asset load error in Frame/Sticker tab → switch to **"Bộ lọc"** → apply `Vintage`/`Warm`.
- **Expected vs. Actual:** **Expected:** Error alert clears on tab switch/filter apply. **Actual:** Stale error remained visible.
- **Resolution:** Cleared `error` state on tool tab switches and filter selection in `Editor.tsx`.

##### BUG-04: Sticker deletion button hidden on mobile and missing keyboard shortcut
- **Linked Test Case:** `TC-UC03-02` · **Severity:** Low · **Status:** Fixed (`e050e9d`)
- **Description:** `"Xóa mục đang chọn"` was scrolled below the asset grid on mobile, and `Delete`/`Backspace` did nothing.
- **Steps to Reproduce:** Add sticker on Fabric.js canvas → select it → press `Delete` or view on mobile.
- **Expected vs. Actual:** **Expected:** Visible delete button near canvas preview and `Delete`/`Backspace` removes object. **Actual:** Hidden on mobile and keyboard shortcut ignored.
- **Resolution:** Added `"Xóa sticker"` button in Canvas Preview header bar and `Delete`/`Backspace` key handling in `Editor.tsx`.

##### BUG-05: Missing camera-free upload-to-edit flow and multi-photo (`2x2`, `1x4`) upload failure
- **Linked Test Case:** `TC-UC02-04` · **Severity:** High · **Status:** Fixed (`e050e9d`, `3e24a06`)
- **Description:** Guests lacked a direct camera-free upload entry, and the initial `uploadOnly` mode failed on `2x2`/`1x4` multi-slot selection.
- **Steps to Reproduce:** Enter `/e/:code` → choose **"Tải ảnh từ máy lên để chỉnh sửa"** → select `2x2`/`1x4` and upload photos.
- **Expected vs. Actual:** **Expected:** No camera prompt; multi-slot upload & replacement work cleanly. **Actual:** Initially missing; first iteration failed on `2x2`/`1x4`.
- **Resolution:** Added upload-only entry in `EventPage.tsx` and fixed multi-slot `uploadOnly` handling in `Studio.tsx`.

##### BUG-06: Uploaded frames lack layout dimensions (`1x1`, `2x2`, `1x4`), causing stretched frames
- **Linked Test Case:** `TC-UC03-09`, `TC-UC11-02` · **Severity:** Medium · **Status:** Fixed (`47752b3`)
- **Description:** Uploaders could not tag frames with `1x1`/`2x2`/`1x4`, causing aspect-ratio mismatch on canvas.
- **Steps to Reproduce:** Upload a `1x4` frame in `/dashboard/assets` → select `2x2` layout in Studio.
- **Expected vs. Actual:** **Expected:** Frames tagged with layout and auto-filtered in Studio. **Actual:** No layout tag or filter existed.
- **Resolution:** Added `layout` to `AssetTags` (`asset.py`, `assets.py`, `layouts.py`), upload selector in `AssetLibrary.tsx`, and filter chips in `AssetPicker.tsx`.

##### BUG-07: Guest join via QR code or event code fails with connection/CORS errors
- **Linked Test Case:** `TC-UC01-03`, `TC-UC01-05`, `TC-UC06-04` · **Severity:** Critical · **Status:** Fixed (`e050e9d` + Env Config)
- **Description:** Preview Vercel URLs / stale `FRONTEND_URL` caused CORS mismatches on QR scans, `/join` failed on internal spaces, and React Query lacked retries during Render cold starts.
- **Steps to Reproduce:** Scan QR on mobile or join `/join` while Render backend is cold-starting.
- **Expected vs. Actual:** **Expected:** QR points to production origin, passes CORS, and retries cold-start 5xx. **Actual:** Blocked with `"Không thể tải thông tin sự kiện"`.
- **Resolution:** Normalized codes in `JoinPage.tsx`, enabled 2 retries in `App.tsx`, and aligned `VITE_PUBLIC_APP_URL`, `FRONTEND_URL`, and `CORS_ORIGINS`.

##### BUG-08: Host Dashboard counts stuck at `0`, QR downloads as `.svg`, and QR regenerate / soft-delete unimplemented
- **Linked Test Case:** `TC-UC08-01`, `TC-UC08-04`, `TC-UC08-05`, `TC-UC06-02`, `TC-UC06-04`, `TC-UC06-05` · **Severity:** High · **Status:** Fixed (`e050e9d`)
- **Description:** `list_events`/`get_event` omitted aggregated counts, **"Tải QR"** exported `.svg`, and **"Tạo lại QR"** / **"Xóa sự kiện"** showed placeholders.
- **Steps to Reproduce:** View `/dashboard` after guest uploads; click **"Tải QR"**, **"Tạo lại QR"**, or **"Xóa sự kiện"** on `/dashboard/events/:eventId`.
- **Expected vs. Actual:** **Expected:** Live counts, `512x512` `.png` QR, and wired `POST .../qr` & `DELETE .../events/{id}`. **Actual:** Counts stayed `0`, `.svg` exported, and buttons showed placeholders.
- **Resolution:** Added `get_event_counts()` in `event_service.py`, `.png` QR export in `EventInvitation.tsx`, and wired APIs in `ManageEventPage.tsx`.

##### BUG-09: Host-hidden photos exposed in Admin's global moderation queue
- **Linked Test Case:** `TC-UC12-04`, `TC-UC07-04` · **Severity:** Medium · **Status:** Fixed (`e050e9d`)
- **Description:** Unreported Host-hidden photos appeared in Admin's global **"Kiểm duyệt → Đã ẩn"** tab.
- **Steps to Reproduce:** Hide photo as Host → log in as Admin → open `/admin/photos` → **"Đã ẩn"**.
- **Expected vs. Actual:** **Expected:** Only reported or Admin-hidden photos appear in Admin's hidden queue. **Actual:** All Host-hidden photos appeared globally.
- **Resolution:** Filtered `status_filter == "hidden"` in `admin_moderation_service.py` to photos with `Report` or `AuditLog` (`photo.hide`).

##### BUG-10: Missing Admin event deletion, Admin asset route separation, and Admin dashboard links
- **Linked Test Case:** `TC-UC12-03`, `TC-UC12-06`, `TC-UC11-04` · **Severity:** High · **Status:** Fixed (`e050e9d`, `c4f3465`)
- **Description:** Admins lacked `/admin/events` and `/admin/assets` tabs, Hosts shared asset UI without clear ownership separation, and `/` & `/dashboard` lacked `"Quản trị Admin"` links.
- **Steps to Reproduce:** Log in as Admin → check `/` and `/dashboard` headers → open `/admin` to manage events/assets.
- **Expected vs. Actual:** **Expected:** `/admin/events`, `/admin/assets`, owner-only Host delete, and Admin nav links exist. **Actual:** Tabs and nav links were missing.
- **Resolution:** Added `GET/DELETE /api/v1/admin/events` (`admin.py`), `"Sự kiện"` and `"Kho tài nguyên"` tabs (`AdminPortal.tsx`), owner-only delete UI (`AssetLibrary.tsx`), and header links (`LandingPage.tsx`, `DashboardPage.tsx`).

##### BUG-11: AI Concept Advisor fails to recommend uploaded themes/frames and lacks canonical tag picker
- **Linked Test Case:** `TC-UC09-01`, `TC-UC09-03`, `TC-UC09-04`, `TC-UC11-01` · **Severity:** High · **Status:** Fixed (`d130ab6`, `47752b3`, `3e24a06`, `f910230`, `04ab8ff`)
- **Description:** Asset upload used free-text tags, `AssetPicker.tsx` excluded frames and prioritized Host JWT over Guest JWT, `ai_service.py` filtered out Admin/Host-scoped assets, and `GROQ_TIMEOUT_SECONDS` defaulted to `3.0s`.
- **Steps to Reproduce:** Upload `travel`/`tet`/`wedding` asset → query matching prompt in **"Gợi ý AI"**.
- **Expected vs. Actual:** **Expected:** Extracts canonical tags and recommends all matching active non-`Others` frames & stickers. **Actual:** Returned no match or timed out.
- **Resolution:** Added canonical tag picker (`d130ab6`), included frames & `guestApi` priority (`47752b3`, `3e24a06`), aligned `fetch_eligible_assets` (`f910230`), and set `GROQ_TIMEOUT_SECONDS=8.0` + `llama-3.3-70b-versatile` (`04ab8ff`).

##### BUG-12: Password reset emails missing in production, `ENVIRONMENT` flag unchecked, and Gmail SMTP blocked on Render Free tier
- **Linked Test Case:** `TC-UC01-AUTH-02`, `TC-UC05-04` · **Severity:** High · **Status:** Fixed (`2cfe552`, `0bc64fb`)
- **Description:** `forgot-password` lacked an outbound email service, `auth.py` ignored `ENVIRONMENT=production`, and Render Free blocked outbound SMTP (`Errno 101`).
- **Steps to Reproduce:** Submit `/forgot-password` on production Vercel and inspect inbox & Render logs.
- **Expected vs. Actual:** **Expected:** Hides `dev_reset_token` in production and sends reset link via HTTPS. **Actual:** No email sent / `Errno 101` on SMTP.
- **Resolution:** Added `email_service.py` with **Brevo HTTP API** (`BREVO_API_KEY` over HTTPS `443`) + SMTP fallback (`2cfe552`, `0bc64fb`), and checked `ENVIRONMENT` in `auth.py`.

##### BUG-13: Duplicate "Mở Fabric.js Photo Editor Studio" entry button in Event Room
- **Linked Test Case:** `TC-UC02-05` · **Severity:** Low · **Status:** Fixed (`d107bc2`)
- **Description:** `EventPage.tsx` rendered a redundant third `"Mở Fabric.js Photo Editor Studio"` button alongside Camera Capture and Upload from Device.
- **Steps to Reproduce:** Join `/e/:code` and inspect Photobooth Studio CTA buttons.
- **Expected vs. Actual:** **Expected:** Two non-overlapping CTA buttons. **Actual:** Three overlapping entry buttons.
- **Resolution:** Removed redundant `"fabric-picker"` button in `EventPage.tsx` (`d107bc2`).

##### BUG-14: Redundant frame selection step in Layout Picker before photo capture or upload
- **Linked Test Case:** `TC-UC03-10` · **Severity:** Low · **Status:** Fixed (`28f1277`)
- **Description:** `LayoutFramePicker.tsx` loaded the entire frame gallery before photo capture/upload even though frames are chosen in the Studio Editor.
- **Steps to Reproduce:** Click Camera or Upload in `/e/:code` and inspect modal.
- **Expected vs. Actual:** **Expected:** Layout-only selection (`frame: null`). **Actual:** Loaded full frame gallery pre-capture.
- **Resolution:** Simplified `LayoutFramePicker.tsx` (`28f1277`) to layout selection only.

##### BUG-15: Google OAuth Sign-In disabled on production Vercel due to missing `VITE_GOOGLE_CLIENT_ID`
- **Linked Test Case:** `TC-UC01-AUTH-01`, `TC-UC05-03` · **Severity:** High · **Status:** Fixed (Google Cloud / Vercel / Render Env)
- **Description:** `VITE_GOOGLE_CLIENT_ID` was missing from Vercel build-time environment variables.
- **Steps to Reproduce:** Open `https://snap-booth-amber.vercel.app/login` and click **"Tiếp tục với Google"**.
- **Expected vs. Actual:** **Expected:** Google Sign-In button renders and authenticates via `POST /api/v1/auth/google`. **Actual:** Toast showed missing `VITE_GOOGLE_CLIENT_ID`.
- **Resolution:** Configured matching `GOOGLE_CLIENT_ID` (Render) and `VITE_GOOGLE_CLIENT_ID` (Vercel) + Google Cloud authorized origins, and redeployed Vercel.

##### BUG-16: CORS preflight `OPTIONS /api/v1/auth/login` rejected with `400 Bad Request` on Render
- **Linked Test Case:** `TC-UC01-AUTH-03`, `TC-UC05-02` · **Severity:** High · **Status:** Fixed (Render `CORS_ORIGINS`)
- **Description:** `CORS_ORIGINS` on Render had an origin mismatch (trailing slash / unwhitelisted origin), causing `400 Bad Request` on `OPTIONS`.
- **Steps to Reproduce:** Submit `/login` from deployed Vercel frontend and inspect Render logs.
- **Expected vs. Actual:** **Expected:** `OPTIONS` returns `200 OK` with `Access-Control-Allow-Origin`. **Actual:** `400 Bad Request`.
- **Resolution:** Updated Render `CORS_ORIGINS` to `["https://snap-booth-amber.vercel.app","http://localhost:5173"]`.

##### BUG-17: Hidden photo still appears as broken card on Live Photo Wall & Public Album for Host JWT
- **Linked Test Case:** `TC-UC10-02`, `TC-UC07-03` · **Severity:** High · **Status:** Fixed (`af6cf5b`)
- **Description:** `GET /api/v1/photos/event/{code}` returns all statuses when called with the owning Host's JWT, and `LiveWall.tsx` / `EventAlbumPage.tsx` did not filter to `status === "approved"`.
- **Steps to Reproduce:** Hide a photo in Host Console, then open `/wall/:code` or `/e/:code/album` in the same Host browser.
- **Expected vs. Actual:** **Expected:** Only `approved` photos render on Live Wall and Public Album. **Actual:** Hidden photo appeared as broken card.
- **Resolution:** Filtered `photos` to `status === "approved"` in `LiveWall.tsx`, `EventAlbumPage.tsx`, `EventPage.tsx`, and `PhotoExportPage.tsx` (`af6cf5b`, `f4b642a`).

---

## B - Final Product Demo

**Performed by:** Phạm Nguyễn Thanh Tùng *(Coordinator)* & All Members | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. Brief Introduction
- **Problem Statement:** Traditional physical photobooths are expensive to rent, inflexible in customization, and slow to share photos digitally, while mobile camera apps lack shared event albums, themed frames, and venue-wide live displays.
- **Product Position Statement:** **SnapBooth** is a zero-install, browser-based online photobooth and digital event album platform where guests scan a QR code or enter an event code to capture multi-shot photostrips, decorate them with themed frames, stickers, and **AI Concept Advisor** suggestions, and share them to a moderated live event wall.
- **Target Users:**
  1. **Event Guests:** Party/wedding/campus event attendees using mobile or desktop browsers without downloading an app or creating an account.
  2. **Event Hosts:** Organizers creating events, generating QR codes, curating stickers/frames, moderating photos, and downloading bulk event albums.
  3. **System Admins:** Platform administrators governing hosts, global assets, and reported content.

### 2. Technical Overview
- **Tech Stack & Cloud Deployment Summary:** React 19 + TypeScript + Vite 6 + Tailwind CSS 4 + Fabric.js 6 deployed on **Vercel**; FastAPI + SQLAlchemy 2.0 (Async) + Alembic deployed on **Render**; **Neon** Managed PostgreSQL 16 (`asyncpg`) as the relational database (storing Host/Admin accounts in `users`, `guest_sessions`, `password_resets`, `events`, and metadata/URLs for `assets` and `photos`); **Cloudinary** as cloud media storage & CDN (storing all actual image files for stickers, frames, and captured photostrips); Google OAuth 2.0 for host sign-in; Groq API for AI Concept Advisor; and **Brevo HTTP API** (configured in Render environment variables) for transactional password reset emails.
- **Architecture Highlights (Referencing C4 Diagrams):**
  1. **Zero Local Disk Storage:** Uploaded strips/assets stream directly to Cloudinary (`cloudinary_service.py` via `asyncio.to_thread()`), while QR PNGs and Bulk ZIPs are generated in memory (`io.BytesIO`).
  2. **Dual-Tier JWT & RBAC:** Scoped `24h` Guest JWTs vs. Host/Admin JWTs with `session_revision` validation for immediate revocation.
  3. **CORS-Safe Canvas & AI Fallback:** Cloudinary `crossOrigin="anonymous"` prevents tainted-canvas export errors; `POST /api/v1/ai/recommend` includes automatic fallback recommendations if Groq times out.
  4. **Cloud Deployment & Brevo Email Integration:** Because Render's free tier requires a paid plan for outbound Google/Gmail SMTP connections, the backend uses **Brevo HTTP API** over HTTPS (`BREVO_API_KEY` in Render environment) for password reset emails while retaining Google OAuth 2.0 for sign-in, and normalizes Neon `DATABASE_URL` (`asyncpg` SSL).
- **Spec Kit Workflow:** Walk through `specs/001`–`010` (`spec.md -> plan.md -> tasks.md -> implementation & tests`) showing how every functional group was specified before coding.


#### 2.1. Updated Tech Stack & C4 Level 1 System Context
**Performed by:** Phạm Lâm Quyền | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền, Phạm Nguyễn Thanh Tùng

##### 1.1. Architecture Evolution Summary (PA4 → PA5)

This update checks the current manifests and implementation rather than treating planned architecture as delivered functionality.

| Area | PA4 baseline | PA5 update verified in the repository |
|---|---|---|
| **Groq AI** | Described as planned and not active in the PA4 stack. | The Backend AI service now calls the Groq OpenAI-compatible REST API through `httpx`; a configured key is still required for live requests. |
| **Realtime** | Described as planned in the PA4 stack. | The Backend now mounts a Python Socket.IO `AsyncServer` in its ASGI application and implements event rooms and photo notifications. The frontend has no `socket.io-client` dependency or browser-side Socket.IO connection (currently polling via TanStack Query in `LiveWall.tsx`), so end-to-end browser realtime is not verified. |
| **Features 008–010** | Not represented as completed in the PA4 Tech Stack. | Current Backend code includes Event Album access and realtime notification support, individual/album download operations, and Admin & Moderation endpoints. |

##### 1.2. Updated Tech Stack

This update checks the current frontend and backend manifests against application code. A package is listed as an active technology only where its use is visible in the implementation.

###### 1.2.1. Client and Presentation

| Technology / package | Role in SnapBooth | Verified use |
|---|---|---|
| Modern browser, HTML, CSS, TypeScript | Runs the web client and browser-side camera, canvas, and UI functionality. | The client is a TypeScript React application; camera and canvas functionality use browser APIs. |
| React 19 (`react`, `react-dom`) | Component-based user interface. | `^19.1.0`; used throughout `src/frontend/src`. |
| TypeScript (`typescript`) | Typed client application code. | `~5.8.3`; the frontend source uses `.ts` and `.tsx`. |
| Vite 6 (`vite`, `@vitejs/plugin-react`) | Frontend development server and production build. | `^6.3.5` and `^4.4.1`; configured in `src/frontend/vite.config.ts`. |
| Tailwind CSS 4 (`tailwindcss`, `@tailwindcss/vite`) | Utility-based client styling. | `^4.1.7`; imported by `src/frontend/src/index.css`. |
| React Router (`react-router-dom`) | Client-side navigation. | `^7.6.2`; routes are defined in the frontend app. |
| Axios (`axios`) | HTTP requests to the Backend REST API. | `^1.8.4`; used by frontend API modules. |
| TanStack Query (`@tanstack/react-query`) | Fetching, caching, and mutation state for API-backed views. | `^5.108.4`; used by event, album, and admin views. |
| Zustand (`zustand`) | Client-side session and application state. | `^5.0.5`; used by authentication and Guest stores. |
| React Hook Form, Zod, `@hookform/resolvers` | Form state and schema-based validation. | Used by authentication and event forms. |
| Fabric.js (`fabric`) | Interactive photo composition and editing. | `^6.9.1`; used by the Studio editor. |
| `qrcode.react` | Renders event and photo QR codes in the browser. | `^4.2.0`; used in event and photo views. |
| `file-saver` | Saves individual photos and downloaded album archives in the browser. | `^2.0.5`; used by album and Host download views. |
| `react-masonry-css` | Masonry-style event album layout. | `^1.0.16`; used by the album component. |
| `lucide-react`, `sonner` | UI icons and toast notifications. | Both are imported in the client. |

###### 1.2.2. Backend, API, and Data

| Technology / package | Role in SnapBooth | Verified use |
|---|---|---|
| Python 3.10+ and FastAPI (`fastapi`) | Asynchronous application and versioned REST API, including request handling and OpenAPI documentation. | `fastapi>=0.115.0`; routes are registered by the application. |
| Uvicorn (`uvicorn[standard]`) and ASGI | Runs the application and serves the FastAPI / Socket.IO ASGI stack. | `uvicorn[standard]>=0.30.0`; the application exposes an ASGI Socket.IO wrapper. |
| Pydantic v2 and `pydantic-settings` | Request/response schemas, validation, and environment-based configuration. | `pydantic>=2.7.0`, `pydantic-settings>=2.3.0`; used in schemas and settings. |
| SQLAlchemy 2.0 Async (`sqlalchemy[asyncio]`) | Async ORM, database sessions, and queries. | `>=2.0.30`; used by models, services, and API routes. |
| PostgreSQL and `asyncpg` | Persistent store for accounts, events, photos, moderation, reports, audit data, and outbox records. | PostgreSQL is the configured application database; `asyncpg>=0.29.0` is its async driver. The repository's Docker Compose configuration specifies PostgreSQL 16. |
| Alembic | Database schema migrations. | `>=1.13.1`; the Backend contains Alembic configuration and migration files. |
| `aiosqlite` | SQLite adapter for isolated automated tests. | `>=0.20.0`; it is a test adapter, not the configured production database. |
| `python-jose[cryptography]` and `bcrypt` | Signs/verifies JWTs and hashes/verifies passwords for authentication. | JWT handling and direct `bcrypt` operations are implemented in Backend security code. |
| `python-multipart` | Parses multipart form uploads. | `>=0.0.9`; photo upload routes accept uploaded files. |
| `httpx` and Python `asyncio` | Async outbound HTTP, including Groq, Google token verification, email-provider calls, and media retrieval. | `httpx>=0.27.0`; used by Backend services and application lifecycle code. |
| `Pillow` | Validates uploaded image content and processes image metadata. | `>=10.2.0`; used by photo and download services. |

###### 1.2.3. Realtime, AI, and External Services

| Technology / package | Role in SnapBooth | Verified use |
|---|---|---|
| Python Socket.IO (`python-socketio[asyncio_client]`) | Event-room connections and approved-photo/removal notifications, integrated with the ASGI application. | `>=5.11.0,<6.0`; an `AsyncServer` and ASGI wrapper are implemented in `src/backend/app/realtime/photo_socket.py` and `src/backend/app/main.py`. |
| Socket.IO / Engine.IO transport | Client-to-Backend realtime protocol. The Socket.IO endpoint supports WebSocket transport with Engine.IO HTTP long-polling available as a fallback. | Backend endpoint and event-room handling are implemented. The current frontend manifest does **not** contain `socket.io-client`, and no browser-side Socket.IO connection was found; therefore an integrated browser client is not verified. |
| Groq API (OpenAI-compatible REST API) | Extracts structured intent for the AI Concept Advisor. | Implemented in `src/backend/app/services/ai_service.py` using `httpx.AsyncClient` and the configured Groq API base URL. No dedicated Groq SDK is used. |
| Cloudinary SDK and media CDN | Stores and delivers photo and asset media. | `cloudinary>=1.39.0`; upload, deletion, and media URL handling are implemented in the Cloudinary service. |
| Google Identity / OAuth 2.0 | Verifies Google ID tokens for Host sign-in. | Implemented through the Google tokeninfo endpoint in the authentication service. |
| Brevo API or configured SMTP provider | Sends password-reset email. | Both delivery paths are implemented as alternatives in `email_service.py` (Brevo HTTP API is active on Render production). |

###### 1.2.4. Feature Implementation Evidence

| Feature | Verified implementation |
|---|---|
| **008 — Event Album & Gallery** | Event photo routes, album access, Socket.IO room handling, and an outbox-based notification service are present in `src/backend/app/api/v1/photos.py`, `src/backend/app/realtime/photo_socket.py`, and `src/backend/app/services/photo_outbox_service.py`. |
| **009 — Sharing & Bulk Download** | Individual photo download and Host album-download routes are present in `src/backend/app/api/v1/photos.py`; download operations are managed by `src/backend/app/services/download_service.py`. Archive bytes are transient and held in process memory. |
| **010 — Admin & Moderation** | Admin-protected Host, photo, report, and dashboard operations are present in `src/backend/app/api/v1/admin.py` and the associated admin services. |

###### 1.2.5. Client-to-Backend Communication Status

| Interaction | Protocol | Verification |
|---|---|---|
| Browser client → Backend API | HTTPS / REST; JSON and multipart requests. | The React application uses Axios API modules; FastAPI routes handle these requests. |
| Browser client ↔ Backend realtime endpoint | Socket.IO protocol over Engine.IO, with WebSocket transport and HTTP long-polling fallback. | The Backend ASGI endpoint and event-room handlers are implemented. The current frontend does not contain `socket.io-client`, so an active browser connection is not verified. |

##### 1.3. C4 Model — Level 1: System Context Diagram

The diagram treats SnapBooth as one software system and shows its human users and verified external dependencies. It does not split the system into containers or components.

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
    classDef system fill:#1168BD,stroke:#0B4884,color:#ffffff,stroke-width:2px;
    classDef external fill:#6C757D,stroke:#495057,color:#ffffff,stroke-width:2px,stroke-dasharray:5 3;

    guest(["👤 <b>Guest</b><br/>(Person)<br/>Joins events, captures and views photos"]):::person
    host(["👤 <b>Event Host</b><br/>(Person)<br/>Manages events, galleries and downloads"]):::person
    admin(["👤 <b>System Admin</b><br/>(Person)<br/>Administers accounts and moderates content"]):::person

    snapbooth["📸 <b>SnapBooth</b><br/>(Software System)<br/>Browser-based event photobooth platform<br/>React web client and FastAPI Backend"]:::system

    postgres["🗄️ <b>PostgreSQL 16</b><br/>(External Data Store)<br/>Persists application records"]:::external
    cloudinary["☁️ <b>Cloudinary</b><br/>(External System)<br/>Media storage and CDN delivery"]:::external
    groq["🤖 <b>Groq API</b><br/>(External System)<br/>OpenAI-compatible AI inference API"]:::external
    google["🔐 <b>Google Identity</b><br/>(External System)<br/>Google ID-token verification"]:::external
    email["✉️ <b>Email Provider</b><br/>(External System)<br/>Brevo API or configured SMTP"]:::external

    guest -->|"Joins, captures, views and shares photos<br/>(HTTPS / REST)"| snapbooth
    host -->|"Manages Events, galleries and downloads<br/>(HTTPS / REST)"| snapbooth
    admin -->|"Uses protected governance capabilities<br/>(HTTPS / REST)"| snapbooth

    guest -.->|"Backend realtime endpoint available:<br/>Socket.IO / Engine.IO over WebSocket<br/>(HTTP long-polling fallback); browser client unverified"| snapbooth
    host -.->|"Backend realtime endpoint available:<br/>Socket.IO / Engine.IO over WebSocket<br/>(HTTP long-polling fallback); browser client unverified"| snapbooth

    snapbooth -->|"PostgreSQL wire protocol<br/>(asyncpg)"| postgres
    snapbooth <-->|"HTTPS API and media delivery"| cloudinary
    snapbooth -->|"HTTPS / OpenAI-compatible REST"| groq
    snapbooth -->|"HTTPS / OAuth token verification"| google
    snapbooth -->|"HTTPS API or SMTP/TLS"| email
```

###### Context and Verification Notes
- This is a C4 Level 1 view: SnapBooth remains one software-system node. The dotted realtime relationships identify a Backend capability, not a separate Socket.IO system. The implementation uses the Socket.IO protocol over Engine.IO; WebSocket is a transport, with HTTP long-polling fallback.
- The frontend manifest has no `socket.io-client` dependency and no browser-side Socket.IO connection was found. The diagram therefore does not claim that the current browser client consumes the realtime endpoint.
- Groq is an actual Backend integration path using `httpx` and an OpenAI-compatible REST endpoint (`GROQ_API_KEY` configured in Render production).
- Brevo HTTP API and SMTP are alternative email delivery paths in `email_service.py` (Brevo HTTP API is active in Render production to avoid free-tier outbound SMTP restrictions).

#### 2.2. Updated C4 Level 2/3 & Deployment Diagrams
**Performed by:** Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phan Ngọc Duy, Phạm Nguyễn Thanh Tùng

> **Verification Note (against `main` @ `f4b642a`):** Diagrams below were authored against `main` @ `f910230`. On the final `main` branch (`f4b642a`), `email_service.py` additionally supports **Brevo HTTP API** (`BREVO_API_KEY`, commit `0bc64fb`) alongside Gmail SMTP for password-reset emails, and `LiveWall.tsx` currently polls every `2s` via TanStack Query (`socket.io-client` is not yet installed on the frontend, matching Section D.1).

##### 2.1. Architecture Evolution Summary (PA4 → PA5)

Compared to the PA4 architecture submission (where Groq AI, Socket.IO/WebSocket, Event Album/Bulk ZIP, and Admin Governance were still planned features), the **PA5** revision updates all four architecture diagrams to accurately reflect the completed implementation on `main`:

| Diagram | PA4 Baseline Status | PA5 Additions & Updates |
| :--- | :--- | :--- |
| **C4 Level 2 — Container Diagram** | Only 2 external systems (`Cloudinary`, `Google OAuth 2.0`); Backend served REST API only. | Added **Groq AI API (Llama 3)** as an active External System; upgraded Backend to **FastAPI & Socket.IO Server** (REST + WebSocket `/socket.io/` + Transactional Outbox Worker + In-Memory Bulk ZIP); updated **PostgreSQL 16** with `photo_event_outbox`, `photo_submission_keys`, `reports`, and `audit_logs`. |
| **C4 Level 3 — Frontend Component Diagram** | 8 baseline components covering Auth, Join, Camera, Layout Picker, and Editor. | Added **AI Concept Advisor & Asset Library** (`AssetPicker`, `AssetLibrary`), **Event Album, Lightbox & Host ZIP** (`EventAlbumPage`, `PhotoActions`, `HostAlbum`), **Host Moderation & Live Wall** (`HostModerationQueue`, `LiveWall`), **Admin Governance Portal** (`AdminPortal`), and the **TanStack Query** cache layer. |
| **C4 Level 3 — Backend Component Diagram** | 6 baseline components (`auth`, `users`, `events`, `layouts`, `assets`, `photos`). | Added **AI Concept Advisor Service** (`ai.py`, `ai_service.py`), **Bulk ZIP Download Manager** (`download_service.py`), **Admin Governance Services** (`admin.py`, `admin_*_service.py`), and **Realtime Socket.IO & Transactional Outbox** (`photo_socket.py`, `photo_outbox_service.py`, `socketio.ASGIApp`). |
| **Deployment Diagram** | Covered `HTTPS (:443)` and `TCP (:5432)` with 2 external SaaS nodes. | Added **Venue Display / Projector (`Live Wall`)** in the Client Tier, **Groq Cloud API** in the External Cloud Tier, Backend runtime workers (`Socket.IO ASGI`, `Outbox Worker`, `In-Memory DownloadManager`), and **WSS (WebSocket Secure :443)**. |

##### 2.2. C4 Model — Level 2: Container Diagram (Updated PA5)

At **C4 Level 2**, **SnapBooth** consists of three internal containers following an **Asynchronous Client–Server + Event-Driven Outbox** architecture while strictly enforcing a **Zero Local Disk Storage** policy (all media resides on Cloudinary; event QR codes and Bulk ZIP archives are assembled entirely in RAM) and integrating external systems (**Groq AI API**, **Cloudinary**, **Google OAuth 2.0**, and **Brevo HTTP API / SMTP** via `email_service.py`).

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
    guest(["👤 <b>Guest (Event Attendee)</b><br/>(Person)<br/>Joins via QR/code, captures & edits strips,<br/>uses AI Advisor, views Album & reports photos"]):::person
    host(["👤 <b>Event Host</b><br/>(Person)<br/>Manages events & assets, moderates photos,<br/>exports Bulk ZIP & launches Live Wall"]):::person
    admin(["👤 <b>System Admin</b><br/>(Person)<br/>Governs Host accounts, resolves reports,<br/>moderates global photos & inspects audit logs"]):::person

    %% ==================== 2. SNAPBOOTH SYSTEM BOUNDARY ====================
    subgraph snapbooth["📸 SnapBooth Platform (System Boundary)"]
        direction TB

        web_app["💻 <b>Web App (SPA)</b><br/>(Container: React 19, TypeScript, Vite 6, Tailwind v4, TanStack Query)<br/>UI for Camera Studio, Fabric.js Editor, AI Concept Advisor,<br/>Event Album, Host Moderation, Live Wall & Admin Portal"]:::container

        api_server["⚙️ <b>FastAPI & Socket.IO Server</b><br/>(Container: Python 3, FastAPI, python-socketio ASGI, SQLAlchemy Async)<br/>REST API (/api/v1): Auth, Events, Photos, Bulk ZIP, AI Advisor, Admin<br/>Realtime: Socket.IO Rooms (/socket.io/) & Photo Outbox Worker"]:::container

        postgres_db[("🗄️ <b>PostgreSQL Database</b><br/>(ContainerDb: PostgreSQL 16 Alpine, Alembic)<br/>Users, Events, Guest Sessions, Photos, Assets (JSONB + GIN),<br/>Photo Event Outbox, Reports & Audit Logs")]:::database
    end

    style snapbooth fill:#F8FAFC,stroke:#334155,stroke-width:2px,stroke-dasharray: 8 4,color:#0F172A

    %% ==================== 3. EXTERNAL SYSTEMS ====================
    groq_ai["🤖 <b>Groq AI API (Llama 3)</b><br/>(External System: LLM Inference API)<br/>Extracts canonical theme, mood & color tags<br/>from natural-language prompts for UC09"]:::external

    cloud_storage["☁️ <b>Cloud Storage (Cloudinary)</b><br/>(External System: Managed Media Storage & CDN)<br/>Stores uploaded photostrips, frames & stickers;<br/>delivers media via CDN & original media for ZIP"]:::external

    google_oauth["🔐 <b>Google OAuth 2.0</b><br/>(External System: Identity Provider)<br/>Verifies Google Sign-In ID tokens<br/>for Host authentication"]:::external

    %% ==================== 4. RELATIONSHIPS & PROTOCOLS ====================
    guest -->|"Captures, edits, AI recommends & views Album<br/>(HTTPS)"| web_app
    host -->|"Manages events, moderates, downloads ZIP & opens Wall<br/>(HTTPS)"| web_app
    admin -->|"Governs hosts, resolves reports & views audit logs<br/>(HTTPS)"| web_app

    web_app -.->|"Loads frames, stickers & photostrips directly<br/>(HTTPS / CDN CORS)"| cloud_storage
    web_app -->|"Invokes REST API, uploads photos & downloads ZIP<br/>(HTTPS / REST, JSON, Multipart, ZIP Stream, JWT)"| api_server
    web_app <-->|"Subscribes to event rooms & receives photo updates<br/>(WSS / Socket.IO WebSocket)"| api_server

    api_server -->|"Sends prompts for JSON tag extraction<br/>(HTTPS / REST, Groq API Key)"| groq_ai
    api_server -->|"Uploads, deletes & streams original media<br/>(HTTPS / Cloudinary REST API)"| cloud_storage
    api_server -->|"Verifies Google ID tokens<br/>(HTTPS / OAuth 2.0)"| google_oauth
    api_server -->|"Reads/writes ACID records, GIN tags & Outbox queue<br/>(TCP / asyncpg :5432)"| postgres_db
```

###### Updated Inter-Container Communication Matrix

| Source | Target | Protocol & Port / Payload | Security & Authentication | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Guest / Host / Admin** | **Web App (SPA)** | `HTTPS (:443)` / `HTTP :5173` (Local) | TLS 1.3, Role-guarded routes (`HostRoutes`, `AdminRoute`) | Access Studio, AI Advisor, Album, Moderation, Live Wall, and Admin Portal |
| **Web App (SPA)** | **FastAPI & Socket.IO Server** | `HTTPS / REST` (`JSON`, `multipart/form-data`, `application/zip`, `Range`) | `JWT Bearer Token` (Guest / Host / Admin), CORS | Auth, Event/Asset CRUD, AI Recommend/Refine, Album, Bulk ZIP, Moderation, Admin |
| **Web App (SPA)** | **FastAPI & Socket.IO Server** | `WSS / Socket.IO` (`/socket.io/`) | Scoped Event JWT (`connect` auth handshake + room enforcement) | Real-time broadcast of `new_photo_approved`, `photo_removed`, and `event_unavailable` to Live Wall |
| **Web App (SPA)** | **Cloudinary CDN** | `HTTPS / HTTP/2` (`GET`) | TLS, `crossOrigin="anonymous"` | Direct loading of frames, stickers, and photostrips into Canvas, Album, and Live Wall |
| **FastAPI & Socket.IO Server** | **Groq AI API (Llama 3)** | `HTTPS / REST` (`JSON`, timeout `<= 3s`) | `GROQ_API_KEY` (server-side secret) | Extract canonical `{theme, mood, color}` tags from natural-language prompts (`UC09`) with deterministic fallback |
| **FastAPI & Socket.IO Server** | **Cloudinary** | `HTTPS / REST API` | Server-side `API Key` & `API Secret` | Upload/delete media and stream original image bytes into RAM for Bulk ZIP assembly |
| **FastAPI & Socket.IO Server** | **Google OAuth 2.0** | `HTTPS / OAuth 2.0` | `GOOGLE_CLIENT_ID` token verification | Verify Host Google Sign-In ID tokens |
| **FastAPI & Socket.IO Server** | **PostgreSQL Database** | `TCP / PostgreSQL Wire Protocol (:5432)` (`asyncpg`) | DB credentials, TLS (Prod), Private Network | ACID persistence, `JSONB` GIN-indexed asset/AI queries, and `photo_event_outbox` processing |

##### 2.3. C4 Model — Level 3: Component Diagrams (Updated PA5)

###### 2.3.1. Frontend Container — Component Diagram (`src/frontend/src/`)

The frontend follows a **Feature-Based Modular Architecture** built with React 19, TypeScript, Vite 6, React Router v7, Zustand v5, and TanStack Query v5, covering all 12 Use Cases across Guest Studio, AI Concept Advisor, Event Album, Host Moderation, Live Wall, and the Admin Governance Portal.

```mermaid
%%{init: {
  'theme': 'base',
  'flowchart': { 'nodeSpacing': 50, 'rankSpacing': 70, 'curve': 'basis' },
  'themeVariables': {
    'edgeLabelBackground': '#ffffff',
    'fontFamily': 'Segoe UI, Roboto, Arial, sans-serif',
    'fontSize': '12.5px'
  }
}}%%
flowchart TB
    subgraph FE["💻 SnapBooth Frontend Container (React 19 / TypeScript / Vite 6)"]
        NAV["Navigation, Route Guards & Entry<br/>(app/router.tsx, LandingPage, features/join/*)"]
        AUTH["Host Auth, Profile & Dashboard<br/>(features/auth/*, DashboardPage, ManageEventPage)"]
        STUDIO["Camera, Layout Picker & Fabric.js Editor<br/>(features/camera/*, features/studio/LayoutFramePicker,<br/>Studio, Editor, AlbumSaveDialog, PhotoExportPage)"]
        AI_UI["AI Concept Advisor & Asset Library<br/>(features/studio/AssetPicker, features/assets/AssetLibrary)"]
        ALBUM["Event Album, Lightbox, Reports & Host ZIP<br/>(features/album/EventAlbumPage, EventAlbum,<br/>PhotoActions, features/events/HostAlbum)"]
        MOD_WALL["Host Moderation Queue & Live Wall<br/>(features/events/HostModerationQueue,<br/>features/wall/LiveWall)"]
        ADMIN_UI["System Admin Governance Portal<br/>(features/admin/AdminPortal, features/admin/api.ts)"]
        API["API Client, Query Cache & Auth Store<br/>(lib/api.ts, stores/authStore.ts, TanStack Query)"]

        NAV -->|"Routes Host & Account pages"| AUTH
        NAV -->|"Routes Guest Event & Studio"| STUDIO
        NAV -->|"Routes /e/:code/album"| ALBUM
        NAV -->|"Routes /wall/:code"| MOD_WALL
        NAV -->|"Guards /admin/* (AdminRoute)"| ADMIN_UI
        NAV -->|"Reads JWT & role state"| API

        AUTH -->|"Auth, Events & Settings requests"| API
        AUTH -->|"Embeds Host Album & Moderation"| ALBUM
        AUTH -->|"Embeds Host Moderation Queue"| MOD_WALL
        AUTH -->|"Opens Asset Library (/dashboard/assets)"| AI_UI

        STUDIO -->|"Requests AI recommendations & assets"| AI_UI
        STUDIO -->|"Uploads photos & fetches layouts/frames"| API
        AI_UI -->|"Calls /api/v1/ai/* & /api/v1/assets"| API
        ALBUM -->|"Fetches album, submits reports & exports ZIP"| API
        MOD_WALL -->|"Lists & patches photo moderation status"| API
        ADMIN_UI -->|"Calls /api/v1/admin/* governance APIs"| API
    end

    BE["⚙️ FastAPI & Socket.IO Server<br/>(Container · Python 3 / ASGI)"]
    CDN["☁️ Cloudinary CDN<br/>(External · Media Assets)"]

    API -->|"HTTPS / REST (JSON, Multipart, ZIP, JWT)"| BE
    MOD_WALL -.->|"Real-time Live Wall sync<br/>(WSS / Socket.IO target; HTTP polling fallback)"| BE
    STUDIO -.->|"Loads frames & stickers (CORS)"| CDN
    ALBUM -.->|"Renders & downloads photostrips"| CDN

    classDef component fill:#eaf2fa,stroke:#345978,color:#142e45,stroke-width:1.5px;
    classDef container fill:#1168BD,stroke:#0B4884,color:#ffffff,stroke-width:2px;
    classDef external fill:#6C757D,stroke:#495057,color:#ffffff,stroke-dasharray: 5 3;
    class NAV,AUTH,STUDIO,AI_UI,ALBUM,MOD_WALL,ADMIN_UI,API component
    class BE container
    class CDN external
    style FE fill:#f8fafc,stroke:#334155,stroke-width:2px,stroke-dasharray: 6 4
```

| Frontend Component | Primary Source Files (`src/frontend/src/`) | Key Responsibilities (PA5) |
| :--- | :--- | :--- |
| **Navigation, Route Guards & Entry** | `app/router.tsx`, `features/landing/LandingPage.tsx`, `features/join/*` | Maps all application routes (`/`, `/join`, `/e/:code`, `/e/:code/album`, `/wall/:code`, `/dashboard/*`, `/admin/*`), enforces `HostRoutes` and `AdminRoute` guards, and normalizes join codes. |
| **Host Auth, Profile & Dashboard** | `features/auth/*`, `features/events/DashboardPage.tsx`, `ManageEventPage.tsx`, `EventInvitation.tsx` | Handles registration/login (Email/Password & Google OAuth), password recovery, profile management, event creation/settings, and QR invitations. |
| **Camera, Layout Picker & Fabric.js Editor** | `features/camera/*`, `features/studio/LayoutFramePicker.tsx`, `Studio.tsx`, `Editor.tsx`, `AlbumSaveDialog.tsx` | Runs WebRTC `getUserMedia` capture (`3s/5s/10s`), layout (`single`, `1x4`, `2x2`, `polaroid`) & frame selection, Fabric.js Canvas editing (stickers, text, filters), and photo export (`PhotoExportPage`). |
| **AI Concept Advisor & Asset Library** | `features/studio/AssetPicker.tsx`, `features/assets/AssetLibrary.tsx`, `features/assets/api.ts` | Sends natural-language prompts to AI Concept Advisor (`/api/v1/ai/recommend`, `/refine`, `/tags`), applies theme/mood/color filters, and provides sticker/frame library CRUD for Hosts & Admins. |
| **Event Album, Lightbox, Reports & Host ZIP** | `features/album/EventAlbumPage.tsx`, `EventAlbum.tsx`, `PhotoActions.tsx`, `features/events/HostAlbum.tsx` | Renders the event photo gallery, Lightbox detail view, single-photo download, violation reporting (`POST /api/v1/photos/{id}/reports`), and Host Bulk ZIP export. |
| **Host Moderation Queue & Live Wall** | `features/events/HostModerationQueue.tsx`, `features/wall/LiveWall.tsx`, `features/album/moderationApi.ts` | Provides Host moderation tabs (`Pending`, `Approved`, `Hidden/Rejected`) and the venue Live Wall (`/wall/:code`). *(PA5-A QA Note: `LiveWall.tsx` currently polls every 2s via TanStack Query and is scheduled to bind `socket.io-client` to `/socket.io/`).* |
| **System Admin Governance Portal** | `features/admin/AdminPortal.tsx`, `features/admin/api.ts` | Delivers Admin governance: system metrics, Host account suspension/restoration, violation report resolution queue (`reports`), photo hide/restore, and audit log inspection (`audit_logs`). |
| **API Client, Query Cache & Auth Store** | `lib/api.ts`, `stores/authStore.ts` | Centralized Axios client (`/api/v1`) injecting `Bearer JWT`, handling `401` session expiration, persisting auth state via Zustand, and caching server queries via TanStack Query. |

###### 2.3.2. Backend Container — Component Diagram (`src/backend/app/`)

The backend runs on a **unified ASGI application (`asgi_app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)`)**, combining layered REST APIs (`Routers → Services → Async ORM`), the AI Concept Advisor service (`ai_service.py`), an in-memory asynchronous Bulk ZIP manager (`download_service.py`), Admin Governance services (`admin_*_service.py`), and a **Transactional Outbox Worker + Socket.IO Server** (`photo_outbox_service.py`, `photo_socket.py`).

```mermaid
%%{init: {
  'theme': 'base',
  'flowchart': { 'nodeSpacing': 45, 'rankSpacing': 70, 'curve': 'basis' },
  'themeVariables': {
    'edgeLabelBackground': '#ffffff',
    'fontFamily': 'Segoe UI, Roboto, Arial, sans-serif',
    'fontSize': '12.5px'
  }
}}%%
flowchart TB
    FE["💻 Web App (SPA)<br/>(Container · React 19 / TypeScript)"]

    subgraph BE["⚙️ SnapBooth Backend Container (Python 3 / FastAPI / Socket.IO ASGI)"]
        ENTRY["ASGI Entry, Lifespan & Middleware<br/>(app/main.py: asgi_app, fastapi_app,<br/>CORS, core/exceptions.py)"]
        API["API v1 Routers<br/>(app/api/v1/: auth, users, events, layouts,<br/>assets, photos, ai, admin, health)"]
        AUTH["Auth & RBAC Dependencies<br/>(core/deps.py, core/security.py)<br/>JWT, session_revision, role & album guards"]

        SVC["Core Domain Services<br/>(auth_service, user_service, event_service,<br/>photo_service, email_service)"]
        AI_SVC["AI Concept Advisor Service<br/>(services/ai_service.py)<br/>Groq LLM tag extraction & GIN matching"]
        DL_SVC["Bulk ZIP Download Manager<br/>(services/download_service.py)<br/>Async in-memory ZIP, Range/ETag streaming"]
        ADMIN_SVC["Admin Governance Services<br/>(admin_dashboard, admin_account,<br/>admin_moderation services)"]
        RT_OUTBOX["Realtime Socket.IO & Outbox Worker<br/>(realtime/photo_socket.py,<br/>services/photo_outbox_service.py)"]

        STORAGE["Cloudinary Storage Adapter<br/>(services/cloudinary_service.py)<br/>Async wrapper via asyncio.to_thread()"]
        ORM["SQLAlchemy 2.0 Async ORM & Alembic<br/>(app/models/*, app/db/session.py)"]

        ENTRY -->|"Dispatches HTTP /api/v1"| API
        ENTRY -->|"Mounts /socket.io/ & starts Outbox Worker"| RT_OUTBOX
        API -->|"Enforces JWT & RBAC"| AUTH
        API -->|"Delegates core workflows"| SVC
        API -->|"Calls /ai/recommend, /refine, /tags"| AI_SVC
        API -->|"Creates & streams Bulk ZIP ops"| DL_SVC
        API -->|"Delegates governance & reports"| ADMIN_SVC

        AUTH -->|"Verifies User & GuestSession"| ORM
        SVC -->|"Reads/writes DB & enqueues Outbox"| ORM
        AI_SVC -->|"Queries active assets & JSONB tags"| ORM
        DL_SVC -->|"Revalidates photo eligibility"| ORM
        ADMIN_SVC -->|"Updates users/reports/audit & Outbox"| ORM
        RT_OUTBOX -->|"Claims & marks Outbox rows delivered"| ORM
        RT_OUTBOX -->|"Validates socket JWT & event rooms"| AUTH

        SVC -->|"Uploads & deletes media"| STORAGE
        API -->|"Uploads asset files"| STORAGE
        DL_SVC -->|"Streams original media bytes"| STORAGE
        RT_OUTBOX -->|"Async Cloudinary cleanup"| STORAGE
    end

    PG[("🗄️ PostgreSQL 16<br/>(ContainerDb · snapbooth_postgres)")]
    GROQ["🤖 Groq AI API (Llama 3)<br/>(External · LLM Inference)"]
    CDN["☁️ Cloudinary<br/>(External · Media Storage & CDN)"]
    GOOGLE["🔐 Google OAuth 2.0<br/>(External · Identity Provider)"]

    FE -->|"HTTPS / REST (JSON, Multipart, ZIP, JWT)"| ENTRY
    FE <-->|"WSS / Socket.IO (/socket.io/)"| ENTRY
    ORM -->|"TCP / asyncpg :5432"| PG
    AI_SVC -->|"HTTPS / REST (GROQ_API_KEY)"| GROQ
    STORAGE -->|"HTTPS / Cloudinary REST API"| CDN
    SVC -->|"HTTPS / OAuth 2.0 (auth_service)"| GOOGLE

    classDef component fill:#eaf2fa,stroke:#345978,color:#142e45,stroke-width:1.5px;
    classDef container fill:#1168BD,stroke:#0B4884,color:#ffffff,stroke-width:2px;
    classDef external fill:#6C757D,stroke:#495057,color:#ffffff,stroke-dasharray: 5 3;
    class ENTRY,API,AUTH,SVC,AI_SVC,DL_SVC,ADMIN_SVC,RT_OUTBOX,STORAGE,ORM component
    class FE,PG container
    class GROQ,CDN,GOOGLE external
    style BE fill:#f8fafc,stroke:#334155,stroke-width:2px,stroke-dasharray: 6 4
```

| Backend Component | Primary Source Files (`src/backend/app/`) | Key Responsibilities (PA5) |
| :--- | :--- | :--- |
| **ASGI Entry, Lifespan & Middleware** | `main.py`, `core/exceptions.py`, `core/responses.py` | Creates `fastapi_app` and wraps `asgi_app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)`; manages `DownloadManager` and `run_outbox_worker` inside ASGI lifespan; configures CORS and exposed headers (`X-Page`, `Content-Range`, `ETag`). |
| **API v1 Routers** | `api/v1/auth.py`, `users.py`, `events.py`, `layouts.py`, `assets.py`, `photos.py`, `ai.py`, `admin.py`, `health.py` | Exposes all `/api/v1/*` REST routes including Event Album, Single Download, 3-step Bulk ZIP, Reporting, Host Moderation, AI Concept Advisor (`/ai/recommend`, `/refine`, `/tags`), and Admin Portal (`/admin/*`). |
| **Auth & RBAC Dependencies** | `core/deps.py`, `core/security.py` | Handles `bcrypt` password hashing, `HS256` JWT signing/decoding, `session_revision` revocation checks, and FastAPI guards (`require_guest`, `require_host`, `require_admin`, `require_photo_album_actor`). |
| **Core Domain Services** | `services/auth_service.py`, `user_service.py`, `event_service.py`, `photo_service.py`, `email_service.py` | Executes registration/login/OAuth, password reset email delivery (Brevo HTTP API / SMTP), event lifecycle & in-memory QR PNG streaming (`io.BytesIO`), idempotent photo submission (`PhotoSubmissionKey`), and soft-delete workflows. |
| **AI Concept Advisor Service** | `services/ai_service.py` | Calls **Groq API** (`llama-3.3-70b-versatile`) to extract canonical `{theme, mood, color}` tags under a strict timeout, ranks active `assets` via weighted `JSONB` GIN matching, and triggers deterministic fallback on timeout/error/no-match. |
| **Bulk ZIP Download Manager** | `services/download_service.py` | Orchestrates asynchronous 3-step Bulk ZIP preparation (`queued → preparing → ready/failed`) purely in RAM (Zero Local Disk), enforces concurrency limits, retries `429/503` upstream errors, revalidates photo eligibility before transfer, and supports HTTP `Range` / `206 Partial Content` / `ETag`. |
| **Admin Governance Services** | `services/admin_dashboard_service.py`, `admin_account_service.py`, `admin_moderation_service.py` | Aggregates system KPIs, suspends/restores Host accounts (incrementing `session_revision` for immediate revocation), and resolves violation reports (`accept`/`dismiss`) atomically with `AuditLog` and `PhotoEventOutbox`. |
| **Realtime Socket.IO & Outbox Worker** | `realtime/photo_socket.py`, `services/photo_outbox_service.py` | Authenticates Socket.IO handshakes via JWT, enforces event-scoped rooms (`event:<event_id>`), and runs a background outbox worker (`FOR UPDATE SKIP LOCKED`, lease + exponential retry) to emit `new_photo_approved`, `photo_removed`, `event_unavailable`, and asynchronous Cloudinary cleanup. |
| **Cloudinary Storage Adapter** | `services/cloudinary_service.py` | Wraps the synchronous Cloudinary Python SDK via `asyncio.to_thread()` for media uploads/deletes and validates trusted Cloudinary URLs for original media streaming. |
| **SQLAlchemy 2.0 Async ORM & Alembic** | `models/*`, `db/session.py`, `alembic/versions/*` | Maps all 11 relational models (`User`, `PasswordResetToken`, `Event`, `GuestSession`, `Asset`, `Photo`, `PhotoReaction`, `PhotoSubmissionKey`, `PhotoEventOutbox`, `Report`, `AuditLog`) and manages PostgreSQL 16 migrations. |

##### 2.4. Deployment Diagram (Updated PA5)

The updated PA5 Deployment Diagram maps all containers and background workers (FastAPI REST, Socket.IO ASGI, Photo Outbox Worker, In-Memory Bulk ZIP DownloadManager) onto the **Cloud Production topology (Vercel + Render + Neon/Supabase + Cloudinary + Groq Cloud + Google OAuth)** and the **Local Development environment (`docker-compose.yml`)**.

```mermaid
%%{init: {
  'theme': 'base',
  'flowchart': { 'nodeSpacing': 50, 'rankSpacing': 75, 'curve': 'basis' },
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

    %% ==================== 1. CLIENT DEVICES TIER ====================
    subgraph client_tier["📱 Physical Client Devices Tier (End-User & Venue Hardware)"]
        direction LR
        guest_dev["📱 <b>«device» Guest Smartphone</b><br/>iOS Safari ≥ 16 / Android Chrome ≥ 110<br/>────────────────────<br/>📦 Runs: <b>Web App (SPA)</b><br/>WebRTC Camera, Canvas, AI Bar & Album"]:::device

        host_dev["💻 <b>«device» Host / Admin Workstation</b><br/>Desktop / Tablet Modern Browser<br/>────────────────────<br/>📦 Runs: <b>Web App (SPA)</b><br/>Moderation, Bulk ZIP & Admin Portal"]:::device

        wall_dev["🖥️ <b>«device» Venue Display / Projector</b><br/>Full-Screen Kiosk Browser (16:9)<br/>────────────────────<br/>📦 Runs: <b>Live Wall (/wall/:code)</b><br/>Real-time Photo Slideshow"]:::device
    end

    %% ==================== 2. NETWORK / TLS EDGE ====================
    internet_edge(["🔒 <b>Internet / TLS 1.3 Security Boundary</b><br/>HTTPS & WSS (:443) in Prod | localhost HTTP/WS in Dev"]):::gateway

    %% ==================== 3. COMPUTE & DATA NODES ====================
    subgraph vercel_node["☁️ «node» Vercel Edge Network (Local Dev: Vite Dev Server :5173)"]
        spa_bundle["📦 <b>Static Build: Web App (SPA)</b><br/>(React 19 + TypeScript + Vite 6 + Tailwind v4)<br/>HTML, JS, CSS & Fabric.js Bundles"]:::container
    end

    subgraph render_node["☁️ «node» Render Web Service (Local Dev: Uvicorn ASGI :8000)"]
        direction TB
        asgi_c["⚙️ <b>Container: FastAPI & Socket.IO ASGI Server</b><br/>(Python 3, Uvicorn, socketio.ASGIApp)<br/>REST API (/api/v1) + Socket.IO (/socket.io/)<br/>In-Memory Bulk ZIP Manager & QR Stream<br/>Background Photo Outbox Worker"]:::container
    end

    subgraph db_node["🐳 «node» Neon / Supabase Managed DB (Local Dev: Docker Engine)"]
        postgres_c[("🗄️ <b>ContainerDb: snapbooth_postgres</b><br/>(postgres:16-alpine + Alembic Migrations)<br/>Volume: snapbooth_postgres_data<br/>Tables + JSONB GIN Index + Outbox")]:::db
    end

    %% ==================== 4. EXTERNAL SAAS CLOUD NODES ====================
    subgraph ext_tier["🌐 External Managed Cloud Services (HTTPS :443)"]
        direction LR
        groq_node["🤖 <b>«external cloud» Groq Cloud API</b><br/>Llama 3 LLM Inference<br/>(AI Concept Advisor Tagging)"]:::extCloud

        cloudinary_node["☁️ <b>«external cloud» Cloudinary & Edge CDN</b><br/>Object Storage for Photostrips, Frames & Stickers<br/>(Zero Local Disk, CORS enabled)"]:::extCloud

        google_node["🔐 <b>«external cloud» Google OAuth 2.0</b><br/>Host Sign-In ID Token Verification"]:::extCloud
    end

    %% ==================== NODE STYLING ====================
    style client_tier fill:#F8FAFC,stroke:#475569,stroke-width:1.5px,stroke-dasharray: 6 4,color:#0F172A
    style vercel_node fill:#EFF6FF,stroke:#1D4ED8,stroke-width:2px,color:#0F172A
    style render_node fill:#EFF6FF,stroke:#1D4ED8,stroke-width:2px,color:#0F172A
    style db_node fill:#F0FDF4,stroke:#15803D,stroke-width:2px,color:#0F172A
    style ext_tier fill:#F8FAFC,stroke:#64748B,stroke-width:1.5px,stroke-dasharray: 6 4,color:#0F172A

    %% ==================== 5. NETWORK LINKS & PROTOCOLS ====================
    guest_dev -->|"4G/5G / Wi-Fi (HTTPS :443)"| internet_edge
    host_dev -->|"Broadband / Wi-Fi (HTTPS :443)"| internet_edge
    wall_dev <-->|"Venue Wi-Fi (HTTPS & WSS :443)"| internet_edge

    internet_edge -->|"Downloads SPA Bundle<br/>(HTTPS :443 / HTTP/2)"| spa_bundle
    internet_edge -.->|"Fetches Frames/Stickers/Photos<br/>(HTTPS :443 / CDN CORS)"| cloudinary_node
    internet_edge -->|"REST API, Uploads & Bulk ZIP<br/>(HTTPS :443)"| asgi_c
    internet_edge <-->|"Real-time Photo Broadcasts<br/>(WSS :443 / Socket.IO)"| asgi_c

    asgi_c -->|"Prompt Tag Extraction<br/>(HTTPS :443 / Groq REST)"| groq_node
    asgi_c -->|"Signed Upload, Delete & Original Fetch<br/>(HTTPS :443 / Cloudinary API)"| cloudinary_node
    asgi_c -->|"ID Token Verification<br/>(HTTPS :443 / OAuth 2.0)"| google_node
    asgi_c -->|"Async SQL, GIN & Outbox Poll<br/>(TCP :5432 / asyncpg)"| postgres_c
```

###### 2.4.1. Container-to-Infrastructure Mapping (Cloud Production vs. Local Dev)

| Container / External Service | Cloud Production Node | Local Development Node (`docker-compose.yml`) | Protocol & Port |
| :--- | :--- | :--- | :--- |
| **Web App (SPA)** | **Vercel Edge Network** (static `dist/`) & Client/Venue Browsers | **Vite Dev Server** (`localhost:5173`) | `HTTPS :443` (Prod) / `HTTP :5173` (Local) |
| **FastAPI & Socket.IO Server** | **Render Web Service** (Linux container running `uvicorn app.main:asgi_app`) | Local ASGI (`uvicorn app.main:asgi_app --reload --port 8000`) | `HTTPS & WSS :443` → internal `:8000` |
| **PostgreSQL Database** | **Neon / Supabase Managed PostgreSQL 16** | **Docker Container** `snapbooth_postgres` (`postgres:16-alpine`, volume `snapbooth_postgres_data`) | `TCP + TLS :5432` (Prod) / `TCP :5432` (Local) |
| **Groq AI API (Llama 3)** | **Groq Cloud API** (`GROQ_API_KEY` secret) | **Groq Cloud API** (`GROQ_API_KEY` in `.env`; automatic fallback when unset) | `HTTPS :443` |
| **Cloud Storage** | **Cloudinary Cloud & Global Edge CDN** | **Cloudinary Cloud** (credentials in `.env`) | `HTTPS :443` |
| **Identity Provider** | **Google OAuth 2.0** | **Google OAuth 2.0** (`GOOGLE_CLIENT_ID`) | `HTTPS :443` |

###### 2.4.2. Network & Communication Protocols Summary (`HTTPS`, `WSS`, `TCP`)

| Protocol | Port | Communicating Nodes | Technical Purpose & Security Enforcement |
| :--- | :---: | :--- | :--- |
| **HTTPS** *(HTTP/1.1 & HTTP/2 over TLS 1.3)* | `443` | Client Devices ↔ Vercel, Render, Cloudinary; Render ↔ Groq Cloud, Cloudinary, Google OAuth | Encrypts SPA delivery, REST JSON/Multipart payloads, JWT tokens, cloud API keys, and Bulk ZIP downloads (`Range`/`ETag`); satisfies browser secure-context rules for mobile WebRTC cameras. |
| **WSS** *(WebSocket Secure over TLS 1.3 / Socket.IO)* | `443` | Client/Venue Live Wall ↔ Render (`socketio.ASGIApp` at `/socket.io/`) | Low-latency bidirectional push channel delivering `new_photo_approved`, `photo_removed`, and `event_unavailable` to scoped `event:<event_id>` rooms authenticated via JWT at handshake. |
| **TCP** *(PostgreSQL Wire Protocol + TLS)* | `5432` | Render (`FastAPI & Outbox Worker`) ↔ Neon/Supabase DB *(or local Docker `snapbooth_postgres`)* | Connection-pooled async SQL (`asyncpg`), ACID transactions, GIN-indexed `JSONB` asset queries, and `photo_event_outbox` polling (`FOR UPDATE SKIP LOCKED`). |

---

## C - Reflective Report

**Performed by:** Phạm Nguyễn Thanh Tùng *(Team Sections & Individual)* | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. Team Experience
- **What Went Well:**
  - Group 03 successfully delivered an end-to-end full-stack platform (`UC01`–`UC12`) across 5 Scrum sprints, dividing ownership cleanly across Frontend, Backend, Full-Stack, and PM/Integration.
  - Adopting a shared repository structure (`src/backend/`, `src/frontend/`, `specs/`), Jira sprint tracking (`SnapBooth_03`), and automated backend testing (`pytest`) kept features verifiable as the codebase grew.
- **Challenges Faced:**
  - **Parallel Branch Divergence:** During PA4, `Frontend` and `demo` branches evolved overlapping Studio/Event routes (`router.py`, `photos.py`, `EventPage.tsx`), creating merge conflicts at integration time. We mitigated this in PA5 by enforcing frequent mid-sprint syncs onto `main` and a dedicated stabilization task (`SB-157`).
  - **Third-Party Integration & Cloud Deployment Constraints:** Configuring CORS-safe Cloudinary rendering on Fabric.js Canvas, iOS/mobile download behavior, Groq API timeout handling, and cloud deployment on **Vercel + Render + Neon** required iterative debugging. In particular, Render restricts outbound Google/Gmail SMTP email delivery unless using a paid tier, so we integrated **Brevo HTTP API** (`BREVO_API_KEY` in Render environment variables) to keep password reset emails working over HTTPS without requiring a paid Render plan.

### 2. Spec Kit Experience
- **Benefits Compared to Traditional Development:**
  - Writing `spec.md`, `plan.md`, and `tasks.md` under `specs/001`–`010` forced the team to agree on exact API contracts, validation rules (`JPEG/PNG/WEBP <= 5 MB`), and RBAC guards (`require_guest`, `require_host`, `require_admin`) *before* implementation. For example, `specs/006-layout-frame-selection` and `specs/007-photo-editor` let Frontend and Backend work in parallel with minimal guesswork.
  - Spec Kit also generated structured test plans/cases (`src/backend/tests/contract/`, `integration/`), accelerating regression checks.
- **Limitations Encountered:**
  - When UI/UX decisions changed rapidly during integration (e.g., removing duplicate studio entry buttons in `d107bc2` or adjusting AI theme scoring across host/admin assets in `3e24a06`), specs could lag behind code unless explicitly updated (`speckit-converge`).
  - Auto-generated test cases still required human review to catch domain-specific edge cases (such as `20`-sticker canvas caps or `413 Payload Too Large` responses).

### 3. AI Tools Usage
- **How AI Tools Contributed:**
  - AI coding assistants (Antigravity / LLM coding agents) accelerated FastAPI router/service scaffolding, Alembic migrations, `pytest` test authoring, Mermaid C4/Deployment diagram generation, and cross-document consistency audits.
  - Concretely, AI assisted with wiring `POST /api/v1/ai/recommend` fallback scoring, normalizing `asyncpg` SSL/prepared-statement settings for Neon/Render deployment (`1c56e20`), and structuring PA4/PA5 reports from git history and Jira records.
- **What Was Effective vs. Limitations:**
  - **Effective:** Explaining existing code, generating repetitive boilerplate/tests, and checking consistency between `specs/`, `package.json`, `requirements.txt`, and `PA4`/`PA5` docs when given explicit file context.
  - **Limitations:** Early AI-generated architecture drafts referenced planned libraries (`Socket.IO`, `Groq`) before they were actually implemented in `main`, and occasionally hallucinated minor field names if not anchored to actual files. This taught us to always verify AI output directly against source code and test runs.

### 4. SDLC Feedback
- **Constructive Suggestions for CS300 SDLC:**
  1. **Add a Formal Mid-Sprint Integration Checkpoint:** Require teams to merge feature branches to `main` at least once mid-sprint during PA3–PA5, preventing last-minute integration conflicts right before demo/submission.
  2. **Lightweight Spec-Sync Checklist:** Include a short "Spec-to-Code Diff" check in PA4/PA5 so teams update `spec.md` whenever late UI/API refinements occur, rather than treating specs as write-once documents.
  3. **Earlier Test Plan Review:** Having TAs review the PA5 Test Plan outline (`50+` cases structure) at the end of PA4 would help teams balance manual vs. automated test effort earlier.

### 5. Individual Contributions

#### 5.1. Phạm Nguyễn Thanh Tùng (Project Manager / Full-Stack)
Working as Project Manager and Full-Stack integrator on SnapBooth taught me how essential early API contract alignment and frequent branch synchronization are when five developers build features concurrently. Throughout PA1–PA5, I coordinated Sprint planning and Jira tracking, led end-to-end branch integration and cloud deployment (**Vercel**, **Render**, **Neon**, and **Brevo HTTP API** to work around Render's paid-plan restriction on Google SMTP), and audited Use-Case and C4 architecture documents against actual source code. Using Spec Kit alongside AI tools accelerated delivery significantly, while reinforcing that rigorous manual verification and testing are what guarantee a reliable release.

#### 5.2. Trần Quang Minh (Frontend Lead)
As SnapBooth’s frontend lead, I built the layout and frame picker and the Fabric.js photo editor. One PA5 test showed me why a draft can look fully restored and still be unusable. When a guest returned to the editor from Camera Studio, the sticker reappeared in the right place, but the Export button stayed disabled. In future regression tests, I’ll reopen the draft, download the photo, and check that the sticker appears in the saved file.

#### 5.3. Nguyễn Minh Hoàng (Full-Stack Developer)
I contributed to PA5-C by running the UC01 and UC02 backend integration tests and checking that the reported results matched pytest’s output. I helped clarify the difference between nine pytest items and twenty functional scenarios, making the test evidence easier to interpret. I learned that API tests can verify guest access and upload rules, but they do not prove the browser camera flow or full end-to-end integration. In future, I would add UI and end-to-end checks alongside API tests so the evidence better reflects the user experience.

#### 5.4. Phan Ngọc Duy (Backend Lead)
As the Backend Lead for SnapBooth, I was responsible for task delegation, supervising and monitoring the progress of the backend team, and managing the source code on the backend branch. Technically, I spearheaded the setup of the PostgreSQL database foundation and the Alembic migration system. I implemented a management system for the sticker and asset repository, utilizing Cloudinary alongside JSONB GIN indexing. Furthermore, I developed the complete backend for the "AI Concept Advisor" (UC09) feature, integrating Groq Llama 3 with a robust fallback mechanism. Beyond backend-specific tasks, I was involved throughout the entire software development lifecycle—from designing UI prototypes and drafting specifications for UC08–UC12, to creating and maintaining C4 model architecture diagrams (Levels 2/3) and deployment schematics, as well as conducting testing and bug identification. The process of connecting the database design, the tagged asset repository, and the AI-driven suggestion engine highlighted the critical importance of standardized data structures, well-defined API contracts, and fault-tolerant fallback mechanisms when relying on external LLM APIs. In particular, my experience managing the backend branch and identifying integration issues during testing significantly strengthened my end-to-end testing mindset and my ability to collaborate effectively within a structured development process.

#### 5.5. Phạm Lâm Quyền (Backend Developer)
I contributed to the Backend work for Features 008 — Event Album & Gallery, 009 — Sharing & Bulk Download, and 010 — Admin & Moderation, supporting event galleries, photo downloads, and administrative controls. Spec Kit helped me turn requirements into specifications, plans, and tasks, while GitHub Copilot and AI assisted with prompts, design exploration, and implementation. I gained practical experience with APIs, database-backed authorization, image handling, download workflows, and testing. Most importantly, I learned to understand and verify AI-assisted code against requirements and tests instead of relying on it blindly or presenting it as wholly independent work.

---

## D - Final Submission, Spec Kit & AI Usage Report

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. Spec Kit Artifacts Inventory & AI Usage Report
**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** All Members | **Edited by:** Phạm Nguyễn Thanh Tùng

#### 1.1. Spec Kit Artifacts (`specs/`)
All 11 Spec Kit directories in `specs/` are included in the final submission:
1. `specs/001-setup-database/`
2. `specs/002-account-auth-rbac/`
3. `specs/003-sticker-asset-management/`
4. `specs/004-session-event-management/`
5. `specs/005-camera-capture/`
6. `specs/006-layout-frame-selection/`
7. `specs/007-photo-editor/`
8. `specs/008-event-album-gallery/`
9. `specs/009-ai-concept-advisor/`
10. `specs/009-sharing-bulk-download/`
11. `specs/010-admin-moderation/`

#### 1.2. AI Usage Report (Phạm Nguyễn Thanh Tùng)
- **Tool:** Antigravity
- **Scope of Assistance:**
  - **Integration & Stabilization (`SB-157`):** Assisted in resolving cross-branch merge conflicts (`Backend`, `Frontend`, `DuyPhan_AI`), aligning API payloads, and configuring deployment files (Vercel, Render, Neon/Supabase).
  - **PA5 Documentation (`SB-159`, `SB-170`–`SB-172`):** Assisted in drafting the PA5 Test Plan, 15-minute Live Demo run-of-show, Technical Overview, Reflective Report, and Sprint 5 Weekly Report grounded in `PA5-2026.pdf`, Jira backlog screenshots, and `main` source files.
- **Verification:** All generated text and code integrations were manually reviewed and verified against the actual repository.
