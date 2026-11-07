# Mô Hình Dữ Liệu (Data Model): Khởi Tạo Cơ Sở Dữ Liệu

**Tính năng**: `001-setup-database`  
**Ngày**: 2026-11-06  
**Hệ CSDL**: PostgreSQL 16+ (Hỗ trợ extension `pgcrypto`)

---

## 1. Sơ Đồ Thực Thể Liên Kết (Entity-Relationship Diagram — ERD)

```mermaid
erDiagram
    USERS ||--o{ EVENTS : "quản lý / sở hữu"
    USERS ||--o{ ASSETS : "tải lên (custom / admin)"
    USERS ||--o{ AUDIT_LOGS : "thực hiện hành động"
    
    EVENTS ||--o{ GUEST_SESSIONS : "tiếp nhận khách"
    EVENTS ||--o{ PHOTOS : "chứa dải ảnh"
    
    GUEST_SESSIONS ||--o{ PHOTOS : "tải lên"
    GUEST_SESSIONS ||--o{ PHOTO_REACTIONS : "thả cảm xúc"
    
    PHOTOS ||--o{ PHOTO_REACTIONS : "nhận tương tác"
    PHOTOS ||--o{ REPORTS : "bị báo cáo"

    USERS {
        uuid id PK "gen_random_uuid()"
        string email UK "VARCHAR(255)"
        string hashed_password "VARCHAR(255)"
        string full_name "VARCHAR(100)"
        string role "admin | host"
        string avatar_url "TEXT nullable"
        boolean is_active "BOOLEAN DEFAULT TRUE"
        timestamptz created_at "TIMESTAMPTZ DEFAULT NOW()"
        timestamptz updated_at "TIMESTAMPTZ DEFAULT NOW()"
        timestamptz deleted_at "TIMESTAMPTZ NULL (Xóa mềm)"
    }

    EVENTS {
        uuid id PK "gen_random_uuid()"
        uuid host_id FK "FK -> users.id (CASCADE)"
        string title "VARCHAR(150)"
        string description "TEXT nullable"
        string event_code UK "VARCHAR(8) Unique"
        string qr_code_url "TEXT NOT NULL"
        string status "draft | active | locked | archived"
        boolean is_moderated "BOOLEAN DEFAULT FALSE"
        integer countdown_sec "CHECK (countdown_sec IN (3, 5, 10))"
        jsonb allowed_layouts "JSONB DEFAULT ['1x4', '2x2']"
        timestamptz start_time "TIMESTAMPTZ nullable"
        timestamptz end_time "TIMESTAMPTZ nullable"
        timestamptz created_at "TIMESTAMPTZ DEFAULT NOW()"
        timestamptz updated_at "TIMESTAMPTZ DEFAULT NOW()"
        timestamptz deleted_at "TIMESTAMPTZ NULL (Xóa mềm)"
    }

    GUEST_SESSIONS {
        uuid id PK "gen_random_uuid()"
        uuid event_id FK "FK -> events.id (CASCADE)"
        string display_name "VARCHAR(60) DEFAULT 'Khách tham gia'"
        string device_fingerprint "TEXT nullable"
        string token_hash UK "VARCHAR(255) Unique"
        timestamptz joined_at "TIMESTAMPTZ DEFAULT NOW()"
        timestamptz last_active_at "TIMESTAMPTZ DEFAULT NOW()"
    }

    PHOTOS {
        uuid id PK "gen_random_uuid()"
        uuid event_id FK "FK -> events.id (CASCADE)"
        uuid guest_session_id FK "FK -> guest_sessions.id (SET NULL)"
        string public_id "VARCHAR(255) Cloudinary public ID"
        string uploader_name "VARCHAR(60)"
        string image_url "TEXT NOT NULL"
        string thumbnail_url "TEXT NOT NULL"
        string layout_type "1x4 | 2x2 | polaroid | single"
        string status "pending | approved | rejected"
        boolean is_favorite "BOOLEAN DEFAULT FALSE"
        jsonb canvas_metadata "JSONB nullable (vị trí sticker/khung)"
        timestamptz created_at "TIMESTAMPTZ DEFAULT NOW()"
        timestamptz updated_at "TIMESTAMPTZ DEFAULT NOW()"
        timestamptz deleted_at "TIMESTAMPTZ NULL (Xóa mềm)"
    }

    ASSETS {
        uuid id PK "gen_random_uuid()"
        uuid created_by FK "FK -> users.id (SET NULL)"
        string public_id "VARCHAR(255) Cloudinary public ID"
        string name "VARCHAR(100)"
        string type "sticker | frame | filter | background"
        string file_url "TEXT NOT NULL"
        string preview_url "TEXT nullable"
        jsonb tags "JSONB GIN Indexed: mood, occasion, color"
        boolean is_system "BOOLEAN DEFAULT TRUE"
        boolean is_active "BOOLEAN DEFAULT TRUE"
        timestamptz created_at "TIMESTAMPTZ DEFAULT NOW()"
    }

    PHOTO_REACTIONS {
        uuid id PK "gen_random_uuid()"
        uuid photo_id FK "FK -> photos.id (CASCADE)"
        uuid guest_session_id FK "FK -> guest_sessions.id (CASCADE)"
        string reaction_type "heart | fire | cheer"
        timestamptz created_at "TIMESTAMPTZ DEFAULT NOW()"
    }

    REPORTS {
        uuid id PK "gen_random_uuid()"
        uuid photo_id FK "FK -> photos.id (CASCADE)"
        string reporter_name "VARCHAR(60)"
        string reason "TEXT NOT NULL"
        string status "pending | reviewed | dismissed"
        timestamptz created_at "TIMESTAMPTZ DEFAULT NOW()"
        timestamptz resolved_at "TIMESTAMPTZ nullable"
    }

    AUDIT_LOGS {
        uuid id PK "gen_random_uuid()"
        uuid user_id FK "FK -> users.id (SET NULL)"
        string action "VARCHAR(100)"
        string target_type "VARCHAR(50)"
        string target_id "VARCHAR(64)"
        jsonb details "JSONB nullable"
        string ip_address "VARCHAR(45) IPv4/IPv6"
        timestamptz created_at "TIMESTAMPTZ DEFAULT NOW()"
    }
```

---

## 2. Chi Tiết Thực Thể & Thuộc Tính

### 2.1. Bảng `users` (Tài khoản Quản trị & Chủ sự kiện)

| Cột | Kiểu dữ liệu | Ràng buộc | Giá trị mặc định | Mô tả |
|---|---|---|---|---|
| `id` | `UUID` | PK | `gen_random_uuid()` | Khóa chính ngẫu nhiên |
| `email` | `VARCHAR(255)` | NOT NULL, UNIQUE, INDEX | - | Email đăng nhập |
| `hashed_password` | `VARCHAR(255)` | NOT NULL | - | Mật khẩu băm (bcrypt) |
| `full_name` | `VARCHAR(100)` | NOT NULL | - | Tên hiển thị người dùng |
| `role` | `VARCHAR(20)` | NOT NULL, CHECK in ('admin', 'host') | `'host'` | Phân quyền truy cập |
| `avatar_url` | `TEXT` | NULL | NULL | Ảnh đại diện trên Cloudinary |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | Trạng thái kích hoạt tài khoản |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm tạo tài khoản |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm cập nhật cuối |
| `deleted_at` | `TIMESTAMPTZ` | NULL, INDEX | NULL | Mốc thời gian xóa mềm |

---

### 2.2. Bảng `events` (Sự kiện Photobooth)

| Cột | Kiểu dữ liệu | Ràng buộc | Giá trị mặc định | Mô tả |
|---|---|---|---|---|
| `id` | `UUID` | PK | `gen_random_uuid()` | Khóa chính sự kiện |
| `host_id` | `UUID` | NOT NULL, FK -> `users(id)` ON DELETE CASCADE | - | Chủ sở hữu sự kiện |
| `title` | `VARCHAR(150)` | NOT NULL | - | Tên sự kiện (VD: Đám cưới Duy & Trang) |
| `description` | `TEXT` | NULL | NULL | Mô tả sự kiện |
| `event_code` | `VARCHAR(8)` | NOT NULL, UNIQUE, INDEX | - | Mã số tham gia 8 ký tự |
| `qr_code_url` | `TEXT` | NOT NULL | - | Link ảnh QR tham gia sự kiện |
| `status` | `VARCHAR(20)` | NOT NULL, CHECK in ('draft', 'active', 'locked', 'archived') | `'draft'` | Trạng thái sự kiện |
| `is_moderated` | `BOOLEAN` | NOT NULL | `FALSE` | Cờ bật kiểm duyệt ảnh trước khi lên Live Wall |
| `countdown_sec` | `INTEGER` | NOT NULL, CHECK in (3, 5, 10) | `5` | Thời gian đếm ngược chụp ảnh |
| `allowed_layouts` | `JSONB` | NOT NULL | `'["1x4", "2x2"]'::jsonb` | Các loại bố cục được phép chọn |
| `start_time` | `TIMESTAMPTZ` | NULL | NULL | Thời gian bắt đầu sự kiện |
| `end_time` | `TIMESTAMPTZ` | NULL | NULL | Thời gian kết thúc sự kiện |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm tạo |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm cập nhật |
| `deleted_at` | `TIMESTAMPTZ` | NULL, INDEX | NULL | Mốc thời gian xóa mềm |

---

### 2.3. Bảng `guest_sessions` (Phiên Tham Gia Khách)

| Cột | Kiểu dữ liệu | Ràng buộc | Giá trị mặc định | Mô tả |
|---|---|---|---|---|
| `id` | `UUID` | PK | `gen_random_uuid()` | Khóa chính phiên |
| `event_id` | `UUID` | NOT NULL, FK -> `events(id)` ON DELETE CASCADE | - | Thuộc sự kiện nào |
| `display_name` | `VARCHAR(60)` | NOT NULL | `'Khách tham gia'` | Tên khách nhập vào |
| `device_fingerprint`| `TEXT` | NULL | NULL | Dấu vân tay thiết bị trình duyệt |
| `token_hash` | `VARCHAR(255)` | NOT NULL, UNIQUE | - | Hash của JWT/Session Token cấp cho khách |
| `joined_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm quét mã tham gia |
| `last_active_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm tương tác cuối cùng |

*Quy tắc vòng đời*: Phiên khách có hiệu lực tương tác khi và chỉ khi `events.status == 'active'`.

---

### 2.4. Bảng `photos` (Dải Ảnh Đã Biên Tập)

| Cột | Kiểu dữ liệu | Ràng buộc | Giá trị mặc định | Mô tả |
|---|---|---|---|---|
| `id` | `UUID` | PK | `gen_random_uuid()` | Khóa chính ảnh |
| `event_id` | `UUID` | NOT NULL, FK -> `events(id)` ON DELETE CASCADE | - | Thuộc sự kiện nào |
| `guest_session_id` | `UUID` | NULL, FK -> `guest_sessions(id)` ON DELETE SET NULL | NULL | Khách nào tạo |
| `public_id` | `VARCHAR(255)` | NOT NULL, INDEX | - | Định danh asset trên Cloudinary |
| `uploader_name` | `VARCHAR(60)` | NOT NULL | - | Tên người chụp hiển thị trên ảnh |
| `image_url` | `TEXT` | NOT NULL | - | URL ảnh dải hoàn chỉnh trên Cloudinary |
| `thumbnail_url` | `TEXT` | NOT NULL | - | URL ảnh thu nhỏ (tối ưu tải Live Wall) |
| `layout_type` | `VARCHAR(20)` | NOT NULL, CHECK in ('1x4', '2x2', 'polaroid', 'single') | `'1x4'` | Loại layout chụp |
| `status` | `VARCHAR(20)` | NOT NULL, CHECK in ('pending', 'approved', 'rejected') | `'approved'` | Trạng thái kiểm duyệt |
| `is_favorite` | `BOOLEAN` | NOT NULL | `FALSE` | Đánh dấu ảnh yêu thích bởi Host |
| `canvas_metadata` | `JSONB` | NULL | NULL | Vị trí, góc xoay của sticker, frame |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm nộp ảnh |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm cập nhật |
| `deleted_at` | `TIMESTAMPTZ` | NULL, INDEX | NULL | Mốc thời gian xóa mềm |

---

### 2.5. Bảng `assets` (Tài Nguyên Trang Trí & AI Tags)

| Cột | Kiểu dữ liệu | Ràng buộc | Giá trị mặc định | Mô tả |
|---|---|---|---|---|
| `id` | `UUID` | PK | `gen_random_uuid()` | Khóa chính tài nguyên |
| `created_by` | `UUID` | NULL, FK -> `users(id)` ON DELETE SET NULL | NULL | Người tải lên (Admin hoặc Host) |
| `public_id` | `VARCHAR(255)` | NOT NULL, INDEX | - | Định danh asset trên Cloudinary |
| `name` | `VARCHAR(100)` | NOT NULL | - | Tên tài nguyên (VD: Mũ sinh nhật) |
| `type` | `VARCHAR(30)` | NOT NULL, CHECK in ('sticker', 'frame', 'filter', 'background') | - | Loại tài nguyên |
| `file_url` | `TEXT` | NOT NULL | - | URL file gốc trên Cloudinary CDN |
| `preview_url` | `TEXT` | NULL | NULL | URL ảnh xem trước kích thước nhỏ |
| `tags` | `JSONB` | NOT NULL, GIN INDEX | `'{}'::jsonb` | Siêu dữ liệu AI (`mood`, `occasion`, `style`) |
| `is_system` | `BOOLEAN` | NOT NULL | `TRUE` | Có phải tài nguyên mặc định hệ thống |
| `is_active` | `BOOLEAN` | NOT NULL | `TRUE` | Trạng thái hiển thị trong studio |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm tải lên |

---

### 2.6. Bảng `photo_reactions` (Thả Cảm Xúc)

| Cột | Kiểu dữ liệu | Ràng buộc | Giá trị mặc định | Mô tả |
|---|---|---|---|---|
| `id` | `UUID` | PK | `gen_random_uuid()` | Khóa chính reaction |
| `photo_id` | `UUID` | NOT NULL, FK -> `photos(id)` ON DELETE CASCADE | - | Ảnh được thả cảm xúc |
| `guest_session_id` | `UUID` | NOT NULL, FK -> `guest_sessions(id)` ON DELETE CASCADE | - | Khách thực hiện |
| `reaction_type` | `VARCHAR(20)` | NOT NULL, CHECK in ('heart', 'fire', 'cheer') | `'heart'` | Loại biểu tượng cảm xúc |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm tương tác |

---

### 2.7. Bảng `reports` (Báo Cáo Vi Phạm Nội Dung)

| Cột | Kiểu dữ liệu | Ràng buộc | Giá trị mặc định | Mô tả |
|---|---|---|---|---|
| `id` | `UUID` | PK | `gen_random_uuid()` | Khóa chính báo cáo |
| `photo_id` | `UUID` | NOT NULL, FK -> `photos(id)` ON DELETE CASCADE | - | Ảnh bị báo cáo |
| `reporter_name` | `VARCHAR(60)` | NOT NULL | - | Tên người báo cáo |
| `reason` | `TEXT` | NOT NULL | - | Lý do báo cáo vi phạm |
| `status` | `VARCHAR(20)` | NOT NULL, CHECK in ('pending', 'reviewed', 'dismissed') | `'pending'` | Trạng thái xử lý |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm gửi báo cáo |
| `resolved_at` | `TIMESTAMPTZ` | NULL | NULL | Thời điểm xử lý xong |

---

### 2.8. Bảng `audit_logs` (Nhật Ký Quản Trị Hệ Thống)

| Cột | Kiểu dữ liệu | Ràng buộc | Giá trị mặc định | Mô tả |
|---|---|---|---|---|
| `id` | `UUID` | PK | `gen_random_uuid()` | Khóa chính log |
| `user_id` | `UUID` | NULL, FK -> `users(id)` ON DELETE SET NULL | NULL | Quản trị viên thực hiện |
| `action` | `VARCHAR(100)` | NOT NULL | - | Hành động (VD: `user.lock`, `photo.delete`) |
| `target_type` | `VARCHAR(50)` | NOT NULL | - | Đối tượng tác động (`user`, `event`, `photo`) |
| `target_id` | `VARCHAR(64)` | NOT NULL | - | ID của đối tượng bị tác động |
| `details` | `JSONB` | NULL | NULL | Dữ liệu chi tiết trước và sau thay đổi |
| `ip_address` | `VARCHAR(45)` | NULL | NULL | Địa chỉ IP của client |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | `NOW()` | Thời điểm ghi log |

---

## 3. Danh Sách Các Chỉ Mục Cơ Sở Dữ Liệu (Indexes)

1. **`users`**:
   - `idx_users_email`: `CREATE UNIQUE INDEX idx_users_email ON users (email);`
   - `idx_users_deleted`: `CREATE INDEX idx_users_deleted ON users (deleted_at);`
2. **`events`**:
   - `idx_events_code`: `CREATE UNIQUE INDEX idx_events_code ON events (event_code);`
   - `idx_events_host`: `CREATE INDEX idx_events_host ON events (host_id);`
   - `idx_events_status`: `CREATE INDEX idx_events_status ON events (status, deleted_at);`
3. **`guest_sessions`**:
   - `idx_guest_sessions_event`: `CREATE INDEX idx_guest_sessions_event ON guest_sessions (event_id);`
   - `idx_guest_sessions_token`: `CREATE UNIQUE INDEX idx_guest_sessions_token ON guest_sessions (token_hash);`
4. **`photos`**:
   - `idx_photos_event_status_created`: `CREATE INDEX idx_photos_event_status_created ON photos (event_id, status, created_at DESC) WHERE deleted_at IS NULL;`
   - `idx_photos_public_id`: `CREATE INDEX idx_photos_public_id ON photos (public_id);`
5. **`assets`**:
   - `idx_assets_type_active`: `CREATE INDEX idx_assets_type_active ON assets (type, is_active);`
   - `idx_assets_public_id`: `CREATE INDEX idx_assets_public_id ON assets (public_id);`
   - `idx_assets_tags_gin`: `CREATE INDEX idx_assets_tags_gin ON assets USING gin (tags);`
6. **`photo_reactions`**:
   - `idx_reactions_photo`: `CREATE INDEX idx_reactions_photo ON photo_reactions (photo_id);`
7. **`audit_logs`**:
   - `idx_audit_logs_user`: `CREATE INDEX idx_audit_logs_user ON audit_logs (user_id);`
