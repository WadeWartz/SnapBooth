# Kế Hoạch Triển Khai (Implementation Plan): Khởi Tạo Cơ Sở Dữ Liệu

**Nhánh**: `001-setup-database` | **Ngày**: 2026-11-06 | **Đặc tả**: [specs/001-setup-database/spec.md](file:///d:/Tai_lieu/mon_hoc/NM_CNPM/Snapbook/SnapBooth/specs/001-setup-database/spec.md)

**Đầu vào**: Đặc tả tính năng từ `specs/001-setup-database/spec.md`

---

## Tóm Tắt (Summary)

Tính năng **Khởi Tạo Cơ Sở Dữ Liệu** thiết lập nền tảng lưu trữ quan hệ vững chắc cho toàn bộ backend của SnapBooth dựa trên **PostgreSQL 16+**, **SQLAlchemy 2.0 Declarative Async**, driver **asyncpg** và hệ thống migration tự động **Alembic**.

Giải pháp kỹ thuật bao gồm:
1. Định nghĩa 8 thực thể dữ liệu cốt lõi (`users`, `events`, `guest_sessions`, `photos`, `assets`, `photo_reactions`, `reports`, `audit_logs`) với khóa chính UUIDv4 ngẫu nhiên, chỉ mục GIN trên các trường nhãn JSONB và cơ chế xóa mềm kết hợp (Hybrid Soft Delete với cột `deleted_at`).
2. Quản lý cấu hình môi trường bảo mật qua `pydantic-settings` với tham số tối ưu hóa cho cloud serverless (tắt cache prepared statement để tương thích với PgBouncer trên Neon/Supabase).
3. Dependency `get_db` cho FastAPI với cơ chế quản lý vòng đời transaction tự động (commit/rollback) và không gây rò rỉ kết nối.
4. Môi trường Alembic migration bất đồng bộ và script nạp dữ liệu mẫu ban đầu (`seed_data.py`) phục vụ phát triển nhanh.

---

## Ngữ Cảnh Kỹ Thuật (Technical Context)

- **Ngôn ngữ & Phiên bản**: Python 3.10+
- **Thư viện chính**:
  - `fastapi` (0.110+)
  - `sqlalchemy` (2.0+)
  - `asyncpg` (0.29+)
  - `alembic` (1.13+)
  - `pydantic-settings` (2.2+)
  - `passlib[bcrypt]` (1.7.4)
  - `python-jose[cryptography]` (3.3.0)
- **Hệ thống lưu trữ**:
  - PostgreSQL 16+ (Docker container cục bộ: `postgres:16-alpine`, hỗ trợ sẵn sàng cho Neon/Supabase).
  - Không lưu trữ file nhị phân (Zero Local File Storage) — chỉ lưu trữ Cloudinary URL và `public_id`.
- **Kiểm thử & Tiện ích**: `pytest`, `pytest-asyncio`, `check_db.py`, `seed_data.py`.
- **Nền tảng mục tiêu**: Linux ASGI Container (Docker / Uvicorn), Windows / macOS môi trường phát triển cục bộ.
- **Loại dự án**: Web Service Backend (FastAPI Asynchronous Microservice).
- **Mục tiêu hiệu năng**:
  - Xử lý đồng thời 100+ truy vấn qua `get_db` mà không bị timeout.
  - Tốc độ truy vấn nhãn JSONB của AI Concept Advisor dưới 10ms thông qua chỉ mục GIN.
  - Độ trễ ping CSDL round-trip dưới 50ms trên Docker local.
- **Ràng buộc kiến trúc**:
  - Tuyệt đối không commit bí mật/mật khẩu vào kho mã nguồn (quản lý qua `.env`).
  - Toàn bộ kết nối I/O cơ sở dữ liệu phải sử dụng `async def` và `await`.
  - Tách biệt migration thành quy trình CLI độc lập, không chạy auto-migrate trong startup lifespan của API.

---

## Kiểm Tra Tính Tuân Thủ Constitution (Constitution Check)

*GATE: Toàn bộ 7 nguyên tắc cốt lõi của Project Constitution đều được đối soát và ĐẠT (PASS).*

1. **Nguyên tắc 1 (Bảo mật & Secrets Governance)**: **PASS**. Toàn bộ chuỗi kết nối và thông số pool được nạp qua `pydantic-settings` từ `.env`. Tệp `.env` đã được đưa vào `.gitignore`. Mật khẩu người dùng được băm an toàn bằng `bcrypt`.
2. **Nguyên tắc 2 (Chính sách Zero Local File Storage)**: **PASS**. Bảng `photos` và `assets` chỉ lưu `public_id`, `image_url` và `thumbnail_url` từ Cloudinary CDN. Tuyệt đối không có trường BLOB hoặc thư mục lưu file tạm thời trên đĩa cứng.
3. **Nguyên tắc 3 (Trải nghiệm khách không rào cản - Frictionless Guest)**: **PASS**. Bảng `guest_sessions` cho phép khách tham gia tức thì qua QR/event_code mà không bắt buộc tạo tài khoản `users`. Vòng đời phiên khách gắn chặt theo trạng thái sự kiện.
4. **Nguyên tắc 4 (Photobooth mượt mà trên trình duyệt)**: **PASS**. Bảng `events` lưu cấu hình layout cho phép (`allowed_layouts`), đếm ngược (`countdown_sec`) phục vụ rendering canvas phía client.
5. **Nguyên tắc 5 (Tương tác trực tiếp thời gian thực - Live Interaction)**: **PASS**. Driver `asyncpg` non-blocking ngăn chặn nghẽn Event Loop, đảm bảo WebSocket / Socket.io phát sóng ảnh tức thời lên Live Wall với độ trễ thấp.
6. **Nguyên tắc 6 (AI Concept Advisor có mục đích & tiết kiệm)**: **PASS**. Bảng `assets` có trường `tags: JSONB` được đánh chỉ mục GIN, giúp backend thực hiện việc so khớp và tính điểm ranking nội bộ dưới 10ms theo đúng JSON kết quả từ Groq.
7. **Nguyên tắc 7 (Quy chuẩn Specification-Driven)**: **PASS**. Quy trình tuân thủ tuần tự các bước của Spec Kit từ `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`, `plan.md` cho đến `tasks.md`.

---

## Cấu Trúc Dự Án (Project Structure)

### Tài liệu Thiết kế (`specs/001-setup-database/`)

```text
specs/001-setup-database/
├── spec.md              # Tài liệu đặc tả tính năng đã hoàn thiện và làm rõ
├── plan.md              # Kế hoạch triển khai kiến trúc (Tệp này)
├── research.md          # Kết quả nghiên cứu kỹ thuật Phase 0
├── data-model.md        # Lược đồ thực thể ERD và định nghĩa chi tiết thuộc tính Phase 1
├── quickstart.md        # Kịch bản kiểm thử nhanh từng bước Phase 1
├── contracts/           # Hợp đồng giao tiếp và DDL Phase 1
│   ├── database-schema.sql    # Kịch bản DDL chuẩn PostgreSQL 16+
│   ├── database-config.json   # Schema cấu hình môi trường pydantic-settings
│   └── db-dependency.py       # Interface contract của get_db và health check
└── tasks.md             # Danh sách tác vụ triển khai (Phase 2 - sinh bởi /speckit-tasks)
```

### Mã Nguồn Thực Tế (`src/backend/` & Thư Mục Gốc)

```text
SnapBooth/
├── docker-compose.yml              # Dịch vụ PostgreSQL 16 Alpine cục bộ
├── specs/001-setup-database/        # Tài liệu Spec Kit
└── src/
    └── backend/
        ├── .env.example            # Mẫu biến môi trường (DATABASE_URL, JWT, Cloudinary)
        ├── alembic.ini             # Cấu hình công cụ migration Alembic
        ├── requirements.txt        # Danh mục thư viện Python (FastAPI, SQLAlchemy, asyncpg, v.v.)
        ├── main.py                 # Điểm khởi chạy ứng dụng ASGI
        ├── migrations/             # Thư mục mã nguồn migration của Alembic
        │   ├── env.py              # Cấu hình async execution và nạp model metadata
        │   ├── script.py.mako      # Template sinh script migration
        │   └── versions/           # Các phiên bản migration versioned
        │       └── 001_initial_schema.py  # Script migration ban đầu khởi tạo 8 bảng
        ├── app/
        │   ├── core/
        │   │   ├── config.py       # Lớp Settings (pydantic-settings) nạp biến .env
        │   │   ├── database.py     # Khởi tạo AsyncEngine, async_sessionmaker và get_db
        │   │   └── security.py     # Tiện ích băm mật khẩu bcrypt (passlib)
        │   ├── models/             # Định nghĩa SQLAlchemy 2.0 Declarative Models
        │   │   ├── __init__.py     # Export toàn bộ models phục vụ Alembic autogenerate
        │   │   ├── base.py         # Base declarative class và SoftDeleteMixin
        │   │   ├── user.py         # Model User (Host, Admin)
        │   │   ├── event.py        # Model Event
        │   │   ├── guest_session.py# Model GuestSession
        │   │   ├── photo.py        # Model Photo (kèm public_id và canvas_metadata)
        │   │   ├── asset.py        # Model Asset (kèm GIN indexed tags và public_id)
        │   │   ├── photo_reaction.py # Model PhotoReaction
        │   │   └── moderation.py   # Model Report và AuditLog
        │   ├── api/
        │   │   └── v1/
        │   │       ├── __init__.py
        │   │       └── health.py   # Endpoint GET /api/v1/health/db kiểm tra kết nối
        │   └── schemas/            # Schemas Pydantic v2 (Request / Response validation)
        └── scripts/
            ├── check_db.py         # Script kiểm tra kết nối CSDL độc lập
            └── seed_data.py        # Script nạp dữ liệu mẫu ban đầu
```

---

## Theo Dõi Độ Phức Tạp (Complexity Tracking)

*Không có vi phạm hay ngoại lệ nào so với Project Constitution.* Toàn bộ giải pháp bám sát mô hình kiến trúc sạch, chuẩn Twelve-Factor App và phân tách rõ ràng giữa cấu hình, lược đồ dữ liệu và dịch vụ API.
