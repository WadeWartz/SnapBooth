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
uvicorn app.main:app --reload --port 8000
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
