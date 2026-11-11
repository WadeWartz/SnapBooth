# Phase 1 Data Model: Photobooth Session & Event Management (SB-63)

**Feature**: `004-session-event-management`  
**Date**: 2026-11-11  
**ORM**: SQLAlchemy 2.0 (`DeclarativeBase`, AsyncSession)

---

## 1. Entity Relationship Overview

```mermaid
erDiagram
    USERS ||--o{ EVENTS : "hosts (host_id)"
    EVENTS ||--o{ GUEST_SESSIONS : "accepts (event_id)"
    EVENTS ||--o{ PHOTOS : "aggregates (event_id)"

    EVENTS {
        uuid id PK
        uuid host_id FK "users.id ON DELETE CASCADE"
        varchar(150) title "NOT NULL"
        text description "NULLABLE"
        varchar(8) event_code UK "NOT NULL, UNIQUE, INDEX"
        text qr_code_url "NOT NULL (Cloudinary HTTPS URL)"
        varchar(20) status "NOT NULL DEFAULT 'draft' (draft|active|locked|archived)"
        boolean is_moderated "NOT NULL DEFAULT false"
        integer countdown_sec "NOT NULL DEFAULT 5 (3|5|10)"
        jsonb allowed_layouts "NOT NULL DEFAULT ['1x4', '2x2']"
        timestamptz start_time "NULLABLE"
        timestamptz end_time "NULLABLE"
        timestamptz created_at "NOT NULL DEFAULT now()"
        timestamptz updated_at "NOT NULL DEFAULT now()"
        timestamptz deleted_at "NULLABLE, INDEX (Soft delete)"
    }

    GUEST_SESSIONS {
        uuid id PK
        uuid event_id FK "events.id ON DELETE CASCADE"
        varchar(60) display_name "NOT NULL DEFAULT 'Khách tham gia'"
        text device_fingerprint "NULLABLE"
        varchar(255) token_hash UK "NOT NULL, UNIQUE, INDEX (SHA-256)"
        timestamptz joined_at "NOT NULL DEFAULT now()"
        timestamptz last_active_at "NOT NULL DEFAULT now()"
    }
```

---

## 2. ORM Model Specifications

### 2.1 `Event` (`src/backend/app/models/event.py`)

Already defined in `app/models/event.py` (inheriting `Base`, `TimestampMixin`, `SoftDeleteMixin`).

| Field | Python Type | DB Column Type | Constraints & Defaults | Validation / Business Rules |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid.UUID` | `UUID` | `PK`, `default=uuid.uuid4` | Auto-generated UUID v4 |
| `host_id` | `uuid.UUID` | `UUID` | `FK(users.id, ondelete="CASCADE")`, `NOT NULL`, `INDEX` | Set from authenticated `current_user.id` upon creation |
| `title` | `str` | `VARCHAR(150)` | `NOT NULL` | Trimmed non-empty string, `1 <= len <= 150` |
| `description` | `Optional[str]` | `TEXT` | `NULL` | Optional text, max `2000` chars in Pydantic schema |
| `event_code` | `str` | `VARCHAR(8)` | `UNIQUE`, `NOT NULL`, `INDEX` | Auto-generated 8-char uppercase alphanumeric code |
| `qr_code_url` | `str` | `TEXT` | `NOT NULL` | Cloudinary HTTPS URL (`https://res.cloudinary.com/...`) |
| `status` | `str` | `VARCHAR(20)` | `NOT NULL`, `default="draft"`, `CHECK IN ('draft', 'active', 'locked', 'archived')` | Lifecycle state controlled by Host/Admin |
| `is_moderated` | `bool` | `BOOLEAN` | `NOT NULL`, `default=False` | Controls whether uploaded guest photos start as `pending` or `approved` |
| `countdown_sec` | `int` | `INTEGER` | `NOT NULL`, `default=5`, `CHECK IN (3, 5, 10)` | Must be `3`, `5`, or `10` |
| `allowed_layouts` | `List[str]` | `JSONB` | `NOT NULL`, `default=["1x4", "2x2"]` | Non-empty deduplicated subset of `{"1x4", "2x2", "polaroid", "single"}` |
| `start_time` | `Optional[datetime]` | `TIMESTAMPTZ` | `NULL` | Optional UTC start timestamp |
| `end_time` | `Optional[datetime]` | `TIMESTAMPTZ` | `NULL` | Optional UTC end timestamp; must satisfy `end_time > start_time` if both set |
| `created_at` | `datetime` | `TIMESTAMPTZ` | `NOT NULL`, `default=now()` | Managed via `TimestampMixin` |
| `updated_at` | `datetime` | `TIMESTAMPTZ` | `NOT NULL`, `default=now()`, `onupdate=now()` | Managed via `TimestampMixin` |
| `deleted_at` | `Optional[datetime]` | `TIMESTAMPTZ` | `NULL`, `INDEX` | Managed via `SoftDeleteMixin` (`is_deleted` property) |

---

### 2.2 `GuestSession` (`src/backend/app/models/guest_session.py`)

Already defined in `app/models/guest_session.py` (inheriting `Base`).

| Field | Python Type | DB Column Type | Constraints & Defaults | Validation / Business Rules |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `uuid.UUID` | `UUID` | `PK`, `default=uuid.uuid4` | Becomes `sub` claim in Guest JWT |
| `event_id` | `uuid.UUID` | `UUID` | `FK(events.id, ondelete="CASCADE")`, `NOT NULL`, `INDEX` | Target active `Event.id` |
| `display_name` | `str` | `VARCHAR(60)` | `NOT NULL`, `default="Khách tham gia"` | Trimmed custom name (`1..60` chars) or generated creative fallback (`Guest_842`) |
| `device_fingerprint` | `Optional[str]` | `TEXT` | `NULL` | Optional client browser fingerprint identifier (`max 255` chars) |
| `token_hash` | `str` | `VARCHAR(255)` | `UNIQUE`, `NOT NULL`, `INDEX` | SHA-256 hex digest of the issued Guest JWT |
| `joined_at` | `datetime` | `TIMESTAMPTZ` | `NOT NULL`, `default=now()` | Session creation timestamp |
| `last_active_at` | `datetime` | `TIMESTAMPTZ` | `NOT NULL`, `default=now()`, `onupdate=now()` | Updated on nickname change or photo activity |

---

## 3. Event Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> draft : Host creates event (default)
    [*] --> active : Host creates event with status='active'
    draft --> active : Host opens event
    draft --> locked : Host locks before start
    draft --> archived : Host archives draft
    active --> locked : Host pauses/locks photo capture
    locked --> active : Host reopens event
    active --> archived : Host concludes & archives event
    locked --> archived : Host concludes & archives event
    archived --> active : Admin only (unlock archive)
```

### State Rules
- **`draft`**: Event is being configured by the Host. Public lookup returns basic status, but Guest join (`POST /api/v1/events/code/{event_code}/join`) is rejected (`403 Forbidden`).
- **`active`**: Event is live. Guests can look up and join the session provided current UTC time is within `[start_time, end_time]` (when those bounds are non-null).
- **`locked`**: Event no longer accepts new guest sessions or photo uploads, but existing gallery remains viewable. Host can reopen to `active` or finalize to `archived`.
- **`archived`**: Post-event read-only archive state. Standard Hosts cannot edit configuration or transition out of `archived` (returns `400 Bad Request` / `403 Forbidden`); Admins may override if needed.
- **Soft-Deleted (`deleted_at != NULL`)**: Hidden from all Host listings, detail views, and Guest lookups (`404 Not Found`).

---

## 4. Pydantic Schema Definitions (`src/backend/app/schemas/event.py`)

- **`AllowedLayout`**: `Literal["1x4", "2x2", "polaroid", "single"]`
- **`EventStatus`**: `Literal["draft", "active", "locked", "archived"]`
- **`CountdownSec`**: `Literal[3, 5, 10]`
- **`EventCreateRequest`**:
  - `title: str` (`min_length=1`, `max_length=150`)
  - `description: Optional[str] = Field(default=None, max_length=2000)`
  - `status: EventStatus = "draft"`
  - `is_moderated: bool = False`
  - `countdown_sec: CountdownSec = 5`
  - `allowed_layouts: List[AllowedLayout] = ["1x4", "2x2"]` (min 1 item, deduplicated preserving order)
  - `start_time: Optional[datetime] = None`
  - `end_time: Optional[datetime] = None`
  - Model validator: if `start_time` and `end_time` are both present, `end_time > start_time`.
- **`EventUpdateRequest`**:
  - All fields optional (`title`, `description`, `is_moderated`, `countdown_sec`, `allowed_layouts`, `start_time`, `end_time`, `status`).
  - Validates time ordering against existing or updated `start_time`/`end_time`.
- **`EventStatusUpdateRequest`**:
  - `status: EventStatus`
- **`EventRead`**:
  - Full event representation for Host/Admin (`id`, `host_id`, `title`, `description`, `event_code`, `qr_code_url`, `status`, `is_moderated`, `countdown_sec`, `allowed_layouts`, `start_time`, `end_time`, `created_at`, `updated_at`, `guest_count`, `photo_count`).
- **`EventListResponse`**:
  - `items: List[EventRead]`
  - `total: int`
  - `page: int`
  - `size: int`
- **`EventPublicRead`**:
  - Public/Guest-facing representation (`id`, `title`, `description`, `event_code`, `status`, `is_moderated`, `countdown_sec`, `allowed_layouts`, `start_time`, `end_time`, `is_accepting_guests: bool`).
- **`GuestJoinRequest`**:
  - `display_name: Optional[str] = Field(default=None, max_length=60)`
  - `device_fingerprint: Optional[str] = Field(default=None, max_length=255)`
- **`GuestJoinResponse`**:
  - `access_token: str`
  - `token_type: str = "bearer"`
  - `expires_in: int`
  - `guest: GuestPrincipal`
  - `session_id: uuid.UUID`
  - `event: EventPublicRead`
