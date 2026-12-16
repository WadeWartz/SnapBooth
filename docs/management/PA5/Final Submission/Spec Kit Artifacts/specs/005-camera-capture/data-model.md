# Data Model: 3.4 Camera Capture & Photo Persistence

**Feature**: `005-camera-capture`  
**Database**: PostgreSQL 16  
**ORM**: SQLAlchemy 2.0 (Async Declarative)  
**Migration Revision**: `003_create_photos_table` (`src/backend/migrations/versions/003_create_photos_table.py`)

---

## 1. Entity: `Photo` (Table: `photos`)

Represents a captured and finalized photo snapshot contributed to an event by an attendee or host.

### Schema Definition

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `UUID` | `PRIMARY KEY, DEFAULT gen_random_uuid()` | Unique identifier of the photo |
| `event_id` | `UUID` | `FOREIGN KEY (events.id) ON DELETE CASCADE, NOT NULL, INDEX` | Identifier of the associated event |
| `guest_session_id` | `UUID` | `FOREIGN KEY (guest_sessions.id) ON DELETE SET NULL, NULLABLE, INDEX` | Optional link to guest session token |
| `public_id` | `VARCHAR(255)` | `NOT NULL, INDEX` | Public asset identifier |
| `uploader_name` | `VARCHAR(60)` | `NOT NULL` | Display name of the guest/host who took the photo |
| `image_url` | `TEXT` | `NOT NULL` | Full image data URL or secure cloud media URL |
| `thumbnail_url` | `TEXT` | `NOT NULL` | Thumbnail version for album grid display |
| `layout_type` | `VARCHAR(20)` | `CHECK IN ('1x4', '2x2', 'polaroid', 'single'), DEFAULT 'single'` | Layout format of the photo |
| `status` | `VARCHAR(20)` | `CHECK IN ('pending', 'approved', 'rejected'), DEFAULT 'approved'` | Moderation status |
| `is_favorite` | `BOOLEAN` | `DEFAULT FALSE, NOT NULL` | Favorited flag |
| `canvas_metadata` | `JSONB` | `NULLABLE` | Metadata for stickers, frames, or retakes |
| `created_at` | `TIMESTAMPTZ` | `DEFAULT now(), NOT NULL` | Audit timestamp of photo capture |
| `updated_at` | `TIMESTAMPTZ` | `DEFAULT now(), onupdate now(), NOT NULL` | Audit timestamp of modification |
| `deleted_at` | `TIMESTAMPTZ` | `NULLABLE, INDEX` | Soft deletion timestamp |

---

## 2. Table Indexes & Constraints

- `idx_photos_event_status_created`: Composite index on `(event_id, status, created_at DESC)` for high-performance album timeline querying.
- `idx_photos_public_id`: Index on `public_id`.
- `check_photo_layout`: Ensures only approved layouts (`'1x4'`, `'2x2'`, `'polaroid'`, `'single'`) are persisted.
- `check_photo_status`: Ensures status conforms to moderation lifecycle (`'pending'`, `'approved'`, `'rejected'`).

---

## 3. Pydantic Schemas

```python
class PhotoCreateRequest(BaseModel):
    event_id: Optional[uuid.UUID] = None
    event_code: Optional[str] = None
    uploader_name: str = Field(..., min_length=1, max_length=60)
    image_data: str = Field(..., description="Base64 data URL or Cloudinary URL")
    layout_type: str = Field(default="single", pattern="^(1x4|2x2|polaroid|single)$")

class PhotoRead(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    public_id: str
    uploader_name: str
    image_url: str
    thumbnail_url: str
    layout_type: str
    status: str
    is_favorite: bool
    created_at: datetime
```
