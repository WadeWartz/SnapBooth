# Nghiên Cứu Kỹ Thuật (Technical Research): Khởi Tạo Cơ Sở Dữ Liệu

**Tính năng**: `001-setup-database`  
**Ngày**: 2026-11-06  
**Trạng thái**: Hoàn thành (Complete)

---

## 1. Mục Tiêu Nghiên Cứu

Tài liệu này tổng hợp các quyết định kỹ thuật, chuẩn thực hành tốt nhất (best practices), căn cứ lựa chọn và các giải pháp thay thế cho việc thiết lập nền tảng cơ sở dữ liệu PostgreSQL 16+ bất đồng bộ sử dụng **SQLAlchemy 2.0**, driver **asyncpg** và công cụ migration **Alembic** theo đúng Project Constitution của SnapBooth.

---

## 2. Các Quyết Định Kỹ Thuật Cốt Lõi

### 2.1. Lựa chọn Driver và Kiến Trúc Async ORM (SQLAlchemy 2.0 + asyncpg)

- **Quyết định**: Sử dụng `SQLAlchemy 2.0` với phong cách Declarative mới (`Mapped[...]`, `mapped_column(...)`) kết hợp driver bất đồng bộ `asyncpg` (`postgresql+asyncpg://`). Quản lý phiên làm việc bằng `async_sessionmaker[AsyncSession]` với `expire_on_commit=False`.
- **Lý do**:
  - `asyncpg` là driver PostgreSQL nhanh nhất trong hệ sinh thái Python, vận hành hoàn toàn không làm nghẽn (non-blocking) Event Loop của ASGI server (Uvicorn).
  - Cú pháp SQLAlchemy 2.0 cung cấp Type Hints hoàn chỉnh, tương thích 100% với Pydantic v2 và hệ thống static typing của Python (Mypy).
  - Thiết lập `expire_on_commit=False` ngăn chặn việc SQLAlchemy tự động reload thuộc tính sau khi commit (thao tác gây lỗi `MissingGreenlet` trong môi trường async).
- **Các giải pháp thay thế đã đánh giá**:
  - *Psycopg 3 (psycopg[binary])*: Hỗ trợ async tốt nhưng hiệu năng thô trên các benchmark truy vấn đồng thời kém `asyncpg` khoảng 15-25%.
  - *Tortoise ORM / Gino*: Hệ sinh thái nhỏ hơn, thiếu các tính năng migration mạnh mẽ và khó tích hợp với các công cụ kiểm soát schema nâng cao.

---

### 2.2. Chiến Lược Connection Pooling & Tương Thích PgBouncer (Neon / Supabase)

- **Quyết định**:
  - Cấu hình SQLAlchemy `AsyncEngine` với `pool_size=10`, `max_overflow=20`, `pool_timeout=30`, `pool_recycle=1800`, `pool_pre_ping=True`.
  - Cung cấp biến cấu hình `DB_PREPARED_STATEMENT_CACHE_SIZE: int = 0` qua `pydantic-settings` và nạp vào `connect_args={"prepared_statement_cache_size": ...}` của engine.
- **Lý do**:
  - Các nhà cung cấp PostgreSQL đám mây (Neon, Supabase) thường sử dụng PgBouncer ở chế độ Transaction Pooling. Nếu `asyncpg` lưu cache các Prepared Statement, kết nối tiếp theo được giao cho một server connection khác sẽ quăng ngoại lệ `DuplicatePreparedStatementError`.
  - Đặt mặc định `prepared_statement_cache_size=0` giúp ứng dụng deploy an toàn tuyệt đối lên môi trường cloud mà không bị sập kết nối.
  - Tham số `pool_pre_ping=True` (kiểm tra `SELECT 1` trước khi cấp kết nối) tự động loại bỏ các kết nối chết do timeout của dịch vụ đám mây.
- **Các giải pháp thay thế đã đánh giá**:
  - *NullPool (Không duy trì pool)*: An toàn trên serverless nhưng làm tăng độ trễ kết nối cho mỗi request vì phải bắt tay TCP/TLS liên tục.
  - *Hardcode tắt cache trong code*: Kém linh hoạt khi chạy môi trường benchmark hoặc Docker nội bộ cần tối ưu tốc độ tối đa.

---

### 2.3. Cơ Chế Xóa Mềm Kết Hợp (Hybrid Soft Delete Pattern)

- **Quyết định**:
  - Triển khai một abstract base mixin `SoftDeleteMixin` cung cấp trường `deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, default=None)` cho 3 thực thể cốt lõi: `User`, `Event`, `Photo`.
  - Các thực thể phụ thuộc mang tính tạm thời trong sự kiện (`guest_sessions`, `photo_reactions`) tiếp tục dùng xóa cứng lan truyền (`ON DELETE CASCADE`) ở mức database constraint.
- **Lý do**:
  - Bảo vệ dữ liệu nhạy cảm của khách hàng (sự kiện, dải ảnh kỷ niệm) khỏi việc bị xóa nhầm bởi Host hoặc Admin.
  - Giữ lại mốc thời gian xóa (`deleted_at`) để phục vụ kiểm toán hoặc cho phép khôi phục trong vòng 30 ngày.
  - Không áp dụng xóa mềm tràn lan cho `guest_sessions` và `reactions` để tránh phình to CSDL trong các sự kiện có hàng trăm lượt tương tác.
- **Các giải pháp thay thế đã đánh giá**:
  - *Hard Delete toàn bộ*: Nguy cơ mất vĩnh viễn dữ liệu ảnh sự kiện không thể phục hồi.
  - *Cờ `is_deleted` boolean*: Thiếu thông tin thời điểm xóa, không hỗ trợ tốt việc lập lịch dọn dẹp dữ liệu cũ (data retention policy).

---

### 2.4. Lưu Trữ Khóa Định Danh Đám Mây (Cloudinary `public_id`) & Zero-Binary Policy

- **Quyết định**: Bổ sung cột `public_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)` trên cả 2 bảng `Photo` và `Asset`, song song với `image_url` và `thumbnail_url`.
- **Lý do**:
  - Tuân thủ tuyệt đối nguyên tắc số 2 trong Constitution: *Zero Local File Storage Policy*.
  - Khi cần gỡ bỏ ảnh phản cảm hoặc xóa asset, backend chỉ cần gọi `cloudinary.uploader.destroy(photo.public_id)` một cách xác thực và nhanh chóng.
  - Tránh việc phải dùng regex hoặc split chuỗi URL vốn dễ bị lỗi khi Cloudinary đổi domain hoặc thêm tham số CDN caching.
- **Các giải pháp thay thế đã đánh giá**:
  - *Chỉ lưu URL*: Phải parse URL để lấy public_id khi xóa, dễ lỗi nếu URL chứa transformation flags.
  - *Lưu trong JSON metadata*: Khó đánh chỉ mục và không bắt buộc được tính toàn vẹn (NOT NULL constraint).

---

### 2.5. Chỉ Mục GIN Trên Trường JSONB Cho AI Concept Advisor

- **Quyết định**: Bảng `assets` lưu trữ các nhãn phân loại trong trường `tags: Mapped[dict] = mapped_column(JSONB, default=dict)` kết hợp chỉ mục GIN: `CREATE INDEX idx_assets_tags_gin ON assets USING gin (tags);`.
- **Lý do**:
  - AI Concept Advisor hoạt động theo cơ chế Single-shot Extraction: Prompt của người dùng được Groq API trích xuất thành JSON (ví dụ: `{"mood": "romantic", "occasion": "wedding", "color": "pastel"}`).
  - Backend sử dụng toán tử chứa của PostgreSQL (`tags @> '{"mood": "romantic"}'`) để truy vấn tài nguyên phù hợp.
  - Chỉ mục GIN (Generalized Inverted Index) cho phép quét và khớp các nhãn con bên trong JSONB chỉ trong dưới 10ms kể cả với hàng chục nghìn assets.
- **Các giải pháp thay thế đã đánh giá**:
  - *Bảng quan hệ Many-to-Many (`AssetTags`)*: Cồng kềnh, đòi hỏi nhiều phép JOIN phức tạp làm tăng độ trễ API.
  - *Full-text search (tsvector)*: Thích hợp tìm kiếm văn bản tự do hơn là tìm kiếm metadata có cấu trúc theo key-value.

---

### 2.6. Quy Trình Chạy Migration Độc Lập Với Alembic (CLI / Entrypoint Only)

- **Quyết định**:
  - Cấu hình `alembic/env.py` hỗ trợ async execution thông qua `async_engine.connect()` và `connection.run_sync(do_run_migrations)`.
  - Nghiêm cấm chạy migration tự động trong `lifespan` của FastAPI. Migration chỉ được kích hoạt độc lập qua lệnh CLI: `alembic upgrade head` hoặc trong file script entrypoint của Docker trước khi lệnh `uvicorn` được gọi.
- **Lý do**:
  - Khi chạy Uvicorn với nhiều workers (`--workers 4`) hoặc scale ngang nhiều container trên Cloud, nếu FastAPI tự động chạy migration lúc startup sẽ dẫn đến tình trạng các tiến trình tranh giành lock DDL của PostgreSQL (deadlock / race condition).
  - Tuân thủ nguyên tắc Twelve-Factor App: "Admin processes / Migration runs as a one-off process".
- **Các giải pháp thay thế đã đánh giá**:
  - *FastAPI startup lifespan auto-migrate*: Tiện cho dev cá nhân nhưng là anti-pattern nguy hiểm khi đưa lên production.

---

## 3. Ma Trận Quyết Định Kỹ Thuật

| Hạng mục | Giải pháp chọn | Tiêu chí then chốt | Rủi ro & Cách khắc phục |
|---|---|---|---|
| **Database Driver** | `asyncpg` | Tốc độ tối đa, Native Async | Không hỗ trợ sync; đã có Alembic `run_sync` giải quyết |
| **ORM & Session** | `SQLAlchemy 2.0` Declarative | Chuẩn type-hinting, `expire_on_commit=False` | Cần chú ý lazy-loading trong async (dùng `selectinload`) |
| **Serverless Pooling** | `prepared_statement_cache_size=0` | Tránh sập PgBouncer trên Neon/Supabase | Giảm nhẹ tốc độ lặp query; cấu hình linh hoạt qua `.env` |
| **Data Retention** | Hybrid Soft Delete | Chống mất dữ liệu người dùng | Truy vấn phải luôn có `WHERE deleted_at IS NULL` |
| **Media Identity** | Cột riêng `public_id` | Xóa sạch file trên Cloudinary | Đảm bảo logic upload trả về và lưu đồng thời `public_id` |
| **AI Matching** | PostgreSQL GIN index on JSONB | Truy vấn sub-10ms cho AI Advisor | Giới hạn độ sâu của JSONB tags để tối ưu dung lượng index |
