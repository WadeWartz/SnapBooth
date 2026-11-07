# Danh Sách Tác Vụ Triển Khai (Tasks): Khởi Tạo Cơ Sở Dữ Liệu

**Đầu vào**: Các tài liệu thiết kế từ `/specs/001-setup-database/` (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`)  
**Nhánh**: `001-setup-database`  
**Ngày tạo**: 2026-11-06  

---

## Định Dạng: `- [ ] [TaskID] [P?] [Story?] Mô tả chi tiết kèm đường dẫn tệp`

- **[P]**: Có thể thực hiện song song (khác tệp, không phụ thuộc tác vụ chưa hoàn thành).
- **[Story]**: Nhãn User Story tương ứng (`[US1]`, `[US2]`, `[US3]`, `[US4]`).
- Mọi tác vụ đều có đường dẫn tệp chính xác và các ràng buộc dữ liệu được trích dẫn cụ thể.

---

## Phase 1: Thiết Lập Cơ Cấu (Setup & Shared Infrastructure)

**Mục đích**: Khởi tạo cấu trúc thư mục, môi trường container CSDL và cấu hình thư viện dự án.

- [X] T001 Khởi tạo cấu trúc thư mục dự án Backend theo kế hoạch triển khai tại `src/backend/app/core/`, `src/backend/app/models/`, `src/backend/app/api/v1/`, `src/backend/migrations/versions/`, `src/backend/scripts/`
- [X] T002 [P] Tạo tệp cấu hình `docker-compose.yml` tại thư mục gốc định nghĩa dịch vụ `postgres` sử dụng image `postgres:16-alpine`, port `5432:5432`, volume `postgres_data`, biến môi trường `POSTGRES_DB=snapbooth_dev`, `POSTGRES_USER=snapbooth_user`, `POSTGRES_PASSWORD=snapbooth_secret` và healthcheck `pg_isready`
- [X] T003 [P] Tạo tệp `src/backend/requirements.txt` khai báo đầy đủ các thư viện backend: `fastapi>=0.110.0`, `uvicorn[standard]>=0.28.0`, `sqlalchemy>=2.0.28`, `asyncpg>=0.29.0`, `alembic>=1.13.1`, `pydantic-settings>=2.2.1`, `passlib[bcrypt]>=1.7.4`, `python-jose[cryptography]>=3.3.0`
- [X] T004 [P] Tạo tệp mẫu biến môi trường `src/backend/.env.example` với đầy đủ các cấu hình `DATABASE_URL=postgresql+asyncpg://snapbooth_user:snapbooth_secret@localhost:5432/snapbooth_dev`, `DB_POOL_SIZE=10`, `DB_MAX_OVERFLOW=20`, `DB_POOL_TIMEOUT=30`, `DB_POOL_RECYCLE=1800`, `DB_PREPARED_STATEMENT_CACHE_SIZE=0`, `SECRET_KEY`, `ALGORITHM=HS256`

---

## Phase 2: Nền Tảng Chặn (Foundational Prerequisites)

**Mục đích**: Các thành phần cốt lõi BẮT BUỘC phải hoàn thành trước khi triển khai bất kỳ User Story nào.

**⚠️ QUAN TRỌNG**: Không thể bắt đầu các User Story nếu chưa hoàn thành các tác vụ nền tảng này.

- [X] T005 Triển khai lớp cấu hình môi trường tập trung trong `src/backend/app/core/config.py` sử dụng `pydantic-settings` (`SettingsConfigDict`, nạp biến từ `.env`, tự động chuẩn hóa tiền tố URL sang `postgresql+asyncpg://`, cấu hình pool và `DB_PREPARED_STATEMENT_CACHE_SIZE: int = 0`)
- [X] T006 [P] Triển khai tiện ích băm và kiểm tra mật khẩu trong `src/backend/app/core/security.py` sử dụng `passlib.context.CryptContext(schemes=["bcrypt"])` cho hàm `get_password_hash(password)` và `verify_password(plain, hashed)`
- [X] T007 [P] Tạo lớp Declarative Base và Mixin dùng chung trong `src/backend/app/models/base.py` định nghĩa `Base = declarative_base()` và `SoftDeleteMixin` cung cấp trường `deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, default=None, index=True)`

**Điểm kiểm soát**: Nền tảng cốt lõi đã sẵn sàng — các User Story có thể bắt đầu triển khai độc lập.

---

## Phase 3: User Story 1 - Nền tảng Schema CSDL & Migration với Alembic (Độ ưu tiên: P1) 🎯 MVP

**Mục tiêu**: Xây dựng toàn bộ 8 Declarative Models của SQLAlchemy 2.0 theo chuẩn thiết kế và sinh script migration ban đầu của Alembic để tạo lập CSDL.

**Kiểm thử độc lập**: Thực thi `alembic upgrade head` trên CSDL PostgreSQL sạch để tạo đủ 8 bảng, khóa ngoại, chỉ mục GIN, UUID defaults; sau đó thực thi `alembic downgrade base` và `alembic upgrade head` để kiểm tra rollback.

- [X] T008 [P] [US1] Xây dựng model User trong `src/backend/app/models/user.py` kế thừa `Base` và `SoftDeleteMixin` với các ràng buộc: `id UUID PK default gen_random_uuid()`, `email VARCHAR(255) UNIQUE NOT NULL INDEX`, `hashed_password VARCHAR(255) NOT NULL`, `full_name VARCHAR(100) NOT NULL`, `role VARCHAR(20) NOT NULL DEFAULT 'host' CHECK (role IN ('admin', 'host'))`, `avatar_url TEXT NULL`, `is_active BOOLEAN DEFAULT TRUE`, `created_at TIMESTAMPTZ DEFAULT NOW()`, `updated_at TIMESTAMPTZ DEFAULT NOW()`
- [X] T009 [P] [US1] Xây dựng model Event trong `src/backend/app/models/event.py` kế thừa `Base` và `SoftDeleteMixin` với các ràng buộc: `id UUID PK`, `host_id UUID NOT NULL FK -> users(id) ON DELETE CASCADE`, `title VARCHAR(150) NOT NULL`, `description TEXT NULL`, `event_code VARCHAR(8) UNIQUE NOT NULL INDEX`, `qr_code_url TEXT NOT NULL`, `status VARCHAR(20) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'active', 'locked', 'archived'))`, `is_moderated BOOLEAN DEFAULT FALSE`, `countdown_sec INTEGER DEFAULT 5 CHECK (countdown_sec IN (3, 5, 10))`, `allowed_layouts JSONB NOT NULL DEFAULT '["1x4", "2x2"]'`, `start_time TIMESTAMPTZ NULL`, `end_time TIMESTAMPTZ NULL`
- [X] T010 [P] [US1] Xây dựng model GuestSession trong `src/backend/app/models/guest_session.py` kế thừa `Base` với các ràng buộc: `id UUID PK`, `event_id UUID NOT NULL FK -> events(id) ON DELETE CASCADE`, `display_name VARCHAR(60) NOT NULL DEFAULT 'Khách tham gia'`, `device_fingerprint TEXT NULL`, `token_hash VARCHAR(255) UNIQUE NOT NULL`, `joined_at TIMESTAMPTZ DEFAULT NOW()`, `last_active_at TIMESTAMPTZ DEFAULT NOW()`
- [X] T011 [P] [US1] Xây dựng model Photo trong `src/backend/app/models/photo.py` kế thừa `Base` và `SoftDeleteMixin` với các ràng buộc: `id UUID PK`, `event_id UUID NOT NULL FK -> events(id) ON DELETE CASCADE`, `guest_session_id UUID NULL FK -> guest_sessions(id) ON DELETE SET NULL`, `public_id VARCHAR(255) NOT NULL INDEX`, `uploader_name VARCHAR(60) NOT NULL`, `image_url TEXT NOT NULL`, `thumbnail_url TEXT NOT NULL`, `layout_type VARCHAR(20) DEFAULT '1x4' CHECK (layout_type IN ('1x4', '2x2', 'polaroid', 'single'))`, `status VARCHAR(20) DEFAULT 'approved' CHECK (status IN ('pending', 'approved', 'rejected'))`, `is_favorite BOOLEAN DEFAULT FALSE`, `canvas_metadata JSONB NULL`, và chỉ mục kết hợp `idx_photos_event_status_created ON (event_id, status, created_at DESC) WHERE deleted_at IS NULL`
- [X] T012 [P] [US1] Xây dựng model Asset trong `src/backend/app/models/asset.py` kế thừa `Base` với các ràng buộc: `id UUID PK`, `created_by UUID NULL FK -> users(id) ON DELETE SET NULL`, `public_id VARCHAR(255) NOT NULL INDEX`, `name VARCHAR(100) NOT NULL`, `type VARCHAR(30) NOT NULL CHECK (type IN ('sticker', 'frame', 'filter', 'background')) INDEX`, `file_url TEXT NOT NULL`, `preview_url TEXT NULL`, `tags JSONB NOT NULL DEFAULT '{}'` kèm chỉ mục GIN `idx_assets_tags_gin`, `is_system BOOLEAN DEFAULT TRUE`, `is_active BOOLEAN DEFAULT TRUE INDEX`
- [X] T013 [P] [US1] Xây dựng các model PhotoReaction, Report và AuditLog trong `src/backend/app/models/photo_reaction.py` và `src/backend/app/models/moderation.py` với khóa chính UUID, các khóa ngoại ON DELETE CASCADE / SET NULL và chỉ mục tra cứu tương ứng
- [X] T014 [US1] Export toàn bộ 8 models trong `src/backend/app/models/__init__.py` để đảm bảo `Base.metadata` thu thập đủ các bảng phục vụ Alembic autogenerate
- [X] T015 [US1] Cấu hình môi trường migration trong `src/backend/alembic.ini` và `src/backend/migrations/env.py` hỗ trợ thực thi async thông qua `async_engine_from_config` và `connection.run_sync(do_run_migrations)`, nạp URL từ `app.core.config.settings`
- [X] T016 [US1] Tạo tệp script migration ban đầu `src/backend/migrations/versions/001_initial_schema.py` tạo phần mở rộng `pgcrypto`, toàn bộ 8 bảng, các khóa chính, khóa ngoại, ràng buộc check và danh sách 10 chỉ mục theo đúng `data-model.md`

**Điểm kiểm soát**: User Story 1 hoàn thành độc lập — CSDL có thể khởi tạo và hạ cấp hoàn toàn qua lệnh `alembic upgrade head` và `alembic downgrade base`.

---

## Phase 4: User Story 2 - Quản Lý Engine Bất Đồng Bộ & Vòng Đời Phiên Kết Nối (Độ ưu tiên: P1)

**Mục tiêu**: Xây dựng Engine bất đồng bộ với Connection Pooling tối ưu cho cloud serverless và cung cấp dependency `get_db` cho FastAPI với cơ chế commit/rollback tự động.

**Kiểm thử độc lập**: Gửi đồng thời nhiều truy vấn bất đồng bộ tới dependency `get_db` trong test suite để xác minh không rò rỉ kết nối và tự động rollback khi có ngoại lệ.

- [X] T017 [US2] Khởi tạo `create_async_engine` và `async_sessionmaker[AsyncSession]` trong `src/backend/app/core/database.py` với các tham số pooling: `pool_size=settings.DB_POOL_SIZE`, `max_overflow=settings.DB_MAX_OVERFLOW`, `pool_timeout=settings.DB_POOL_TIMEOUT`, `pool_recycle=settings.DB_POOL_RECYCLE`, `pool_pre_ping=True`, `echo=settings.DB_ECHO`, và `connect_args={"prepared_statement_cache_size": settings.DB_PREPARED_STATEMENT_CACHE_SIZE}`
- [X] T018 [US2] Triển khai async generator dependency `get_db` trong `src/backend/app/core/database.py` cung cấp `AsyncSession` theo mẫu context-managed: `yield session`, tự động `await session.commit()` khi thành công, `await session.rollback()` khi phát sinh lỗi và luôn `await session.close()` trong khối `finally`

**Điểm kiểm soát**: User Story 2 hoàn thành độc lập — mọi API route FastAPI có thể inject `Depends(get_db)` an toàn tuyệt đối.

---

## Phase 5: User Story 3 - Cấu Hình Môi Trường & Tiện Ích Kiểm Tra Kết Nối (Độ ưu tiên: P2)

**Mục tiêu**: Cung cấp script kiểm tra kết nối độc lập `check_db.py` và endpoint REST API `/api/v1/health/db` trả về độ trễ và phiên bản PostgreSQL.

**Kiểm thử độc lập**: Chạy lệnh `python scripts/check_db.py` kiểm tra kết nối thành công với exit code 0; gọi `curl http://localhost:8000/api/v1/health/db` nhận phản hồi HTTP 200 OK với đúng schema `contracts/db-dependency.py`.

- [X] T019 [P] [US3] Xây dựng script kiểm tra kết nối CSDL độc lập `src/backend/scripts/check_db.py` sử dụng `app.core.database.async_engine` để thực thi câu lệnh `SELECT 1`, đo độ trễ round-trip tính bằng ms, in phiên bản PostgreSQL ra màn hình và thoát với mã 0 khi thành công hoặc 1 khi thất bại
- [X] T020 [P] [US3] Xây dựng router kiểm tra sức khỏe trong `src/backend/app/api/v1/health.py` với endpoint `GET /api/v1/health/db` sử dụng `Depends(get_db)` thực thi `SELECT version()` và trả về schema chuẩn `DatabaseHealthResponse` (`database_version`, `latency_ms`, `pool_size`, `checked_at`)
- [X] T021 [US3] Khởi tạo ứng dụng FastAPI và đăng ký router trong `src/backend/app/main.py`, thiết lập CORS middleware, gắn router `/api/v1/health` và xử lý ngoại lệ đồng nhất

**Điểm kiểm soát**: User Story 3 hoàn thành độc lập — DevOps và Developers có thể giám sát trạng thái CSDL trong vài giây.

---

## Phase 6: User Story 4 - Dữ Liệu Mẫu Khởi Tạo Môi Trường Phát Triển (Độ ưu tiên: P3)

**Mục tiêu**: Cung cấp script nạp dữ liệu mẫu ban đầu (`seed_data.py`) tạo tài khoản Admin, Host, sự kiện demo và các tài nguyên dán nhãn AI.

**Kiểm thử độc lập**: Chạy `python scripts/seed_data.py` trên CSDL sạch, xác minh tài khoản `admin@snapbooth.local` và `host@snapbooth.local` đăng nhập được, tài nguyên có nhãn JSONB truy vấn được qua toán tử GIN `@>`.

- [X] T022 [US4] Xây dựng script nạp dữ liệu mẫu idempotent `src/backend/scripts/seed_data.py` kết nối qua `async_sessionmaker` để kiểm tra và chèn: tài khoản `admin@snapbooth.local` (role `admin`), tài khoản `host@snapbooth.local` (role `host`), 1 sự kiện demo `DEMO2026` và 4 tài nguyên trang trí mẫu (2 stickers, 2 frames) có trường `public_id` và nhãn `tags` JSONB chuẩn AI Concept Advisor (`{"mood": ["fun", "vibrant"], "occasion": ["party"]}`)

**Điểm kiểm soát**: User Story 4 hoàn thành độc lập — toàn bộ đội ngũ Frontend có thể sử dụng dữ liệu mẫu để thử nghiệm tính năng ngay.

---

## Phase 7: Hoàn Thiện & Kiểm Tra Toàn Diện (Polish & Cross-Cutting Concerns)

**Mục đích**: Hoàn thiện tài liệu hướng dẫn và thực thi kịch bản kiểm thử toàn trình.

- [X] T023 [P] Tạo tệp hướng dẫn sử dụng backend `src/backend/README.md` ghi nhận hướng dẫn khởi động Docker, chạy migration Alembic, nạp seed data và các biến môi trường
- [X] T024 Thực thi toàn bộ 5 kịch bản kiểm thử nghiệm thu theo tài liệu `specs/001-setup-database/quickstart.md` (chạy Docker CSDL, áp dụng migration, nạp seed data, rollback test và gọi endpoint health check) để xác nhận hệ thống sẵn sàng 100%

---

## Phụ Thuộc & Thứ Tự Thực Thi (Dependencies & Execution Order)

### Phụ thuộc giữa các Phase

```mermaid
flowchart TD
    P1[Phase 1: Setup] --> P2[Phase 2: Foundational]
    P2 --> US1[Phase 3: US1 - Schema & Migration P1 🎯 MVP]
    P2 --> US2[Phase 4: US2 - Engine & Session P1]
    US1 --> US3[Phase 5: US3 - Health Check P2]
    US2 --> US3
    US1 --> US4[Phase 6: US4 - Seed Data P3]
    US2 --> US4
    US3 --> P7[Phase 7: Polish & Validation]
    US4 --> P7
```

### Phụ thuộc giữa các User Story

1. **User Story 1 (P1 - Schema & Migration)**: Phụ thuộc vào Phase 2 (Foundational: `config.py`, `models/base.py`). Không phụ thuộc vào các story khác.
2. **User Story 2 (P1 - Engine & Session)**: Phụ thuộc vào Phase 2 (`config.py`). Có thể triển khai song song với US1 sau khi Phase 2 hoàn thành.
3. **User Story 3 (P2 - Health Check & Config)**: Phụ thuộc vào US2 (`get_db`) để truy vấn kiểm tra kết nối CSDL.
4. **User Story 4 (P3 - Seed Data)**: Phụ thuộc vào US1 (để có các bảng CSDL) và US2 (để có session maker kết nối CSDL).

---

## Khả Năng Thực Hiện Song Song (Parallel Opportunities)

### Trong Phase 1 & 2:
- `T002` (docker-compose), `T003` (requirements.txt), `T004` (.env.example) có thể tạo song song.
- `T006` (security.py) và `T007` (models/base.py) có thể tạo song song sau khi `T005` (config.py) hoàn thành.

### Trong Phase 3 (User Story 1):
- `T008` (user.py), `T009` (event.py), `T010` (guest_session.py), `T011` (photo.py), `T012` (asset.py), `T013` (photo_reaction.py, moderation.py) có thể triển khai hoàn toàn song song vì nằm ở các tệp độc lập kế thừa từ `Base`.

---

## Chiến Lược Triển Khai (Implementation Strategy)

### Phạm vi MVP Khuyến Nghị (User Story 1 & 2)

1. Hoàn thành **Phase 1** (Setup) và **Phase 2** (Foundational).
2. Hoàn thành **Phase 3** (User Story 1) và **Phase 4** (User Story 2).
3. **DỪNG LẠI & KIỂM THỬ**: Chạy `alembic upgrade head` và kiểm tra kết nối với Docker PostgreSQL. Đây là nền tảng cốt lõi (MVP) cần thiết để mở khóa cho tất cả các tính năng backend sau này.
4. Tiếp tục triển khai **User Story 3** (Health Check) và **User Story 4** (Seed Data) để hỗ trợ tích hợp CI/CD và Frontend.
