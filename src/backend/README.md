# SnapBooth Backend Service

Dịch vụ Backend cho ứng dụng SnapBooth, được xây dựng trên nền tảng **FastAPI**, **SQLAlchemy 2.0 (Asyncio)**, **PostgreSQL 16+** và driver **asyncpg**.

---

## 1. Yêu Cầu Môi Trường

- **Python**: >= 3.11 (khuyên dùng Python 3.12 hoặc 3.13)
- **Docker & Docker Compose**: Để chạy PostgreSQL cục bộ
- **Git**

---

## 2. Hướng Dẫn Cài Đặt

### Bước 1: Tạo môi trường ảo và cài đặt thư viện

```bash
cd src/backend

# Tạo virtual environment
python -m venv .venv

# Kích hoạt môi trường ảo:
# Trên Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Trên Linux/macOS:
source .venv/bin/activate

# Cài đặt dependencies
pip install -r requirements.txt
```

### Bước 2: Cấu hình biến môi trường

Sao chép tệp mẫu cấu hình sang `.env`:

```bash
cp .env.example .env
```

Các biến môi trường chính:
- `DATABASE_URL`: Đường dẫn kết nối CSDL PostgreSQL với tiền tố `postgresql+asyncpg://`
- `DB_POOL_SIZE`: Kích thước connection pool (mặc định: `10`)
- `DB_MAX_OVERFLOW`: Số kết nối vượt mức cho phép khi cao điểm (mặc định: `20`)
- `DB_PREPARED_STATEMENT_CACHE_SIZE`: Thiết lập bằng `0` khi kết nối PgBouncer / Neon / Supabase (Serverless mode)

---

## 3. Khởi Chạy Cơ Sở Dữ Liệu

Khởi động PostgreSQL 16 Alpine container:

```bash
# Từ thư mục gốc của repository
docker compose up -d postgres
```

Kiểm tra container đang chạy:
```bash
docker compose ps
```

---

## 4. Quản Lý Migration với Alembic

> **Lưu ý**: Tuyệt đối không chạy migration tự động khi ứng dụng khởi động. Sử dụng lệnh CLI của Alembic:

```bash
cd src/backend

# Áp dụng toàn bộ migration lên phiên bản mới nhất
alembic upgrade head

# Kiểm tra trạng thái hiện tại
alembic current

# Hạ cấp về phiên bản ban đầu (rollback test)
alembic downgrade base
```

---

## 5. Tiện Ích Kiểm Tra Kết Nối & Nạp Dữ Liệu Mẫu

### Kiểm tra kết nối CSDL độc lập:
```bash
python scripts/check_db.py
```

### Nạp dữ liệu mẫu môi trường phát triển (Idempotent):
```bash
python scripts/seed_data.py
```
Dữ liệu mẫu khởi tạo gồm có:
- **Admin**: `admin@snapbooth.local` / `Admin123!@#` (vai trò: `admin`)
- **Host**: `host@snapbooth.local` / `Host123!@#` (vai trò: `host`)
- **Demo Event**: `DEMO2026` (`Demo Event 2026`, status `active`)
- **Sample Assets**: 2 Stickers (`Party Hat`, `Sparkles`) và 2 Frames (`Vintage Polaroid`, `Cyberpunk Neon`) với nhãn JSONB tương thích AI Concept Advisor.

---

## 6. Chạy Máy Chủ API Phát Triển

```bash
cd src/backend
uvicorn app.main:asgi_app --reload --port 8000
```

Các đường dẫn API khả dụng:
- **Trang chủ & phiên bản API**: [http://localhost:8000/](http://localhost:8000/)
- **Tài liệu Swagger UI**: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)
- **Tài liệu ReDoc**: [http://localhost:8000/api/v1/redoc](http://localhost:8000/api/v1/redoc)
- **Kiểm tra sức khỏe CSDL**: [http://localhost:8000/api/v1/health/db](http://localhost:8000/api/v1/health/db)

---

## 7. Chạy Bộ Kiểm Thử (Test Suite)

```bash
cd src/backend
pytest
```
Bộ kiểm thử bao gồm kiểm tra dependency `get_db`, rollback khi lỗi, kiểm tra sức khỏe hệ thống qua HTTP endpoint và truy vấn chỉ mục GIN trên trường `assets.tags`.

---

## 8. Cấu Hình Cloud Storage (Cloudinary) — Sprint 003

Tính năng **Sticker & Asset Management** sử dụng Cloudinary để lưu trữ hình ảnh. Cần cấu hình 3 biến môi trường sau vào file `src/backend/.env`:

```env
# Cloudinary — Lấy từ https://console.cloudinary.com
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
```

> **Lưu ý**: Không commit file `.env` chứa credentials thật. File này đã được thêm vào `.gitignore`.

### Kiểm thử không cần Cloudinary
Bộ kiểm thử (`pytest`) sử dụng mock cho Cloudinary SDK — không cần credentials thật để chạy test.

## 10. API — Layout, Frame & Photo Editor

Guest studio đọc danh mục frame từ bảng PostgreSQL `assets` (chỉ các frame đang hoạt động) và metadata bố cục từ API:

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/api/v1/layouts` | Các bố cục `single`, `2x2`, `1x4`, `polaroid` và số ảnh cần chụp |
| `GET` | `/api/v1/frames` | Frame đang hoạt động, bao gồm URL ảnh, URL preview và theme |
| `GET` | `/api/layouts`, `/api/frames` | Alias tương thích không có version |
| `POST` | `/api/v1/photos` | Validate ảnh JPEG/PNG/WebP, tải ảnh cuối lên Cloudinary và lưu metadata vào PostgreSQL |
| `GET` | `/api/v1/photos/event/{event_id_or_code}` | Tải album của một sự kiện |

Photo editor lưu byte ảnh trên Cloudinary; PostgreSQL chỉ nhận URL Cloudinary, mã bố cục và lựa chọn editor (`frame_id`, filter) trong `photos.canvas_metadata`. Endpoint lưu ảnh yêu cầu cấu hình đầy đủ `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` và `CLOUDINARY_API_SECRET`; nếu thiếu cấu hình, API trả lỗi 503 thay vì tạo URL giả.

---

## 9. API Endpoints — Sticker & Asset Management

Tất cả endpoints dùng response format chuẩn:
```json
{"success": true, "data": {...}, "message": "..."}
```

| Method | Endpoint | Auth | Mô tả |
|--------|----------|------|-------|
| `GET` | `/api/v1/assets` | Không bắt buộc | Duyệt & lọc tài nguyên theo type, theme, mood, color |
| `POST` | `/api/v1/assets/upload` | Host/Admin | Tải lên sticker/frame lên Cloudinary |
| `GET` | `/api/v1/assets/ai-recommendations` | Không bắt buộc | Gợi ý tài nguyên cho AI Advisor (loại trừ "Others") |
| `GET` | `/api/v1/assets/{id}` | Host/Admin | Lấy chi tiết tài nguyên |
| `DELETE` | `/api/v1/assets/{id}` | Host/Admin | Xóa mềm (soft delete) tài nguyên |

### Query Parameters — `GET /api/v1/assets`
| Tham số | Mặc định | Mô tả |
|---------|----------|-------|
| `type` | — | Lọc theo loại: `sticker`, `frame`, `filter`, `background` |
| `theme` | — | Lọc theo theme: `birthday`, `wedding`, ... |
| `mood` | — | Lọc theo mood: `happy`, `romantic`, ... |
| `color` | — | Lọc theo màu sắc |
| `page` | `1` | Trang hiện tại |
| `limit` | `50` | Số bản ghi mỗi trang (tối đa 200) |

### Upload Asset — `POST /api/v1/assets/upload`
Request dạng `multipart/form-data`:
- `file`: Tệp ảnh (PNG, SVG, WebP, JPEG — tối đa **5 MB**)
- `name`: Tên tài nguyên (1–100 ký tự)
- `type`: Loại tài nguyên (`sticker` | `frame` | `filter` | `background`)
- `tags` *(tuỳ chọn)*: JSON string — `{"theme": ["birthday"], "mood": ["happy"], "color": ["red"]}`
  - Nếu bỏ trống → tự động gán `theme: ["Others"]`
- `is_system` *(tuỳ chọn)*: `true` chỉ dành cho Admin
