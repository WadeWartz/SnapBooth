# Phase 0 Research: Photobooth Session & Event Management (SB-63)

**Feature**: `004-session-event-management`  
**Date**: 2026-11-11  
**Spec**: [spec.md](file:///c:/Users/phtun/SnapBooth/specs/004-session-event-management/spec.md)

---

## 1. Unique 8-Character Event Code Generation & Collision Handling

- **Decision**: Generate `event_code` as an 8-character uppercase alphanumeric string using Python's cryptographically secure `secrets.choice()` over an unambiguous alphabet (`ABCDEFGHJKLMNPQRSTUVWXYZ23456789` — excluding `0/O` and `1/I` for guest readability on printed/projected screens, while normalizing any incoming user-typed code via `.strip().upper()`). Verify uniqueness against `events.event_code` in PostgreSQL with a bounded retry loop (up to 10 attempts) before insert.
- **Rationale**:
  - `32^8` ($\approx 1.1 \times 10^{12}$) combinations make collisions virtually impossible at event scale, while excluding ambiguous glyphs (`0/O`, `1/I`) prevents typing errors when guests manually enter the code at a party venue.
  - Normalizing input with `.strip().upper()` on lookup/join endpoints still accepts any valid 8-character alphanumeric code (including test fixtures with `0`, `1`, `I`, `O`).
- **Alternatives considered**:
  - *Database sequence + Base62 encoding*: Predictable sequential codes allow guests or outsiders to guess adjacent active event codes (` enumeration` risk).
  - *UUID prefix (`str(uuid4())[:8].upper()`)*: Restricted to hex characters (`0-9A-F`), which has a smaller keyspace ($16^8 \approx 4.29 \times 10^9$) and includes `0` and `1`.

---

## 2. In-Memory Static QR Code Generation & Zero-Disk Cloudinary Upload

- **Decision**: Use `qrcode[pil]` (`qrcode.QRCode` + `Pillow`) to render a PNG image into an in-memory `io.BytesIO` buffer encoding `{FRONTEND_URL}/join/{event_code}` (configurable via `FRONTEND_URL` in `app/core/config.py`, defaulting to `http://localhost:5173`). Upload the raw PNG `bytes` directly to Cloudinary using the existing async helper `upload_asset_image(file_bytes, public_id=f"qr_{event_code}", folder="snapbooth/qrcodes")` in `app/services/cloudinary_service.py`. When Cloudinary credentials are not configured in local/test environments (or if a fallback is needed in offline tests when mocked/disabled), provide a deterministic fallback or mockable helper in `event_service.py`.
- **Rationale**:
  - Strictly enforces Constitution Principle 1.2 (**Zero Local File Storage Policy**): no temporary `.png` file is ever written to the server disk.
  - Reuses `cloudinary_service.upload_asset_image`, which already offloads blocking Cloudinary SDK calls via `asyncio.to_thread()` so the FastAPI ASGI event loop is never blocked.
- **Alternatives considered**:
  - *Saving temporary files via `tempfile.NamedTemporaryFile` before uploading*: Violates the Zero Local File Storage Policy in `.specify/memory/constitution.md`.
  - *Generating QR codes only on the frontend*: While `qrcode.react` is used on the frontend dashboard, the database schema (`events.qr_code_url TEXT NOT NULL`) and Vision Document require a persistent cloud-hosted QR image URL so hosts can download/share the printable QR image directly.

---

## 3. Event Lifecycle State Machine & Schedule Enforcement

- **Decision**: Enforce explicit lifecycle states (`draft`, `active`, `locked`, `archived`) and soft deletion (`deleted_at`):
  - **Creation**: Events default to `status = "draft"` (or `"active"` if explicitly requested by the Host on creation).
  - **Transitions**:
    - Owning Host (or Admin) can transition between `draft`, `active`, and `locked`, and from any state into `archived`.
    - Once `status == "archived"`, standard Hosts cannot transition the event back to `active`/`draft`/`locked` or modify studio configuration; only an `admin` role can reopen an archived event.
  - **Guest Join Eligibility (`is_joinable`)**:
    - Event must exist and have `deleted_at IS NULL`.
    - `event.status` must be `"active"`.
    - If `event.start_time` is set, current UTC time must satisfy `now >= event.start_time`.
    - If `event.end_time` is set, current UTC time must satisfy `now <= event.end_time`.
- **Rationale**:
  - Matches the `check_event_status` constraint in `app/models/event.py` (`status IN ('draft', 'active', 'locked', 'archived')`) and the GuestSession lifecycle rule in `specs/001-setup-database/data-model.md`.
  - Separating `status` check and schedule window (`start_time` / `end_time`) gives Hosts both manual override control (locking an event immediately) and automated time-window enforcement.
- **Alternatives considered**:
  - *Background cron job to flip status at `start_time`/`end_time`*: Adds unnecessary background worker state and potential race conditions; evaluating `start_time <= now <= end_time` at request time is deterministic and zero-overhead.

---

## 4. Guest Session Persistence & Integration with `SB-62` Auth

- **Decision**: Expose dedicated REST endpoints under `/api/v1/events`:
  - `GET /api/v1/events/code/{event_code}`: Public lookup returning non-sensitive event configuration (`EventPublicRead`) so the Guest Join screen can display the event title, description, status, and studio parameters upon scanning the QR code.
  - `POST /api/v1/events/code/{event_code}/join` (and keep compatibility with `POST /api/v1/auth/guest`): Validates that the event is active and within schedule, creates a `GuestSession` row in PostgreSQL (recording `display_name`, optional `device_fingerprint`, `token_hash` via SHA-256, `joined_at`, `last_active_at`), and issues a signed Guest JWT (`role="guest"`, `type="guest"`, `sub=str(guest_session.id)`, `event_id=str(event.id)`, `nickname=display_name`).
  - Also update `_find_event_for_guest` / `create_guest_session` in `app/services/auth_service.py` so that `draft` events and out-of-schedule events are consistently rejected across both entry points.
- **Rationale**:
  - Aligns `SB-62` (Ephemeral Guest Identity) with `SB-63` (Photobooth Session & Event Management) so that joining via `/api/v1/events/code/{event_code}/join` returns both the Guest JWT token and the full `EventPublicRead` configuration in a single round-trip.
- **Alternatives considered**:
  - *Requiring two separate API calls from the client (`GET /events/code/{code}` then `POST /auth/guest`)*: Keeping `GET /events/code/{code}` for preview and returning both `guest_token` + `event` in `POST /events/code/{code}/join` supports both 1-step and 2-step frontend onboarding flows seamlessly.

---

## 5. SQLite Test Compatibility for PostgreSQL `JSONB` & `server_default`

- **Decision**: Register SQLAlchemy `@compiles(JSONB, "sqlite")` in `app/db/base.py` (or `app/models/base.py`) so SQLite renders `JSON` for `JSONB` columns during in-memory `pytest` execution (`sqlite+aiosqlite:///:memory:`), and ensure Python-side defaults (`default=uuid.uuid4`, `default=lambda: ["1x4", "2x2"]`) are always populated before flush.
- **Rationale**:
  - `tests/conftest.py` uses `sqlite+aiosqlite:///:memory:` with `Base.metadata.create_all` for fast, isolated unit/integration tests. Without a SQLite compiler hook for PostgreSQL's `JSONB` type, `Base.metadata.create_all` raises `CompileError: Compiler can't render element of type JSONB` when `Event`, `Photo`, `Asset`, and `AuditLog` models are loaded into `Base.metadata`.
- **Alternatives considered**:
  - *Requiring a live Docker PostgreSQL container for all unit tests*: Slows down CI/CD and local test runs when Docker is not running. Supporting both PostgreSQL (`asyncpg`) and in-memory SQLite (`aiosqlite`) matches the pattern established in `002-account-auth-rbac`.
