# Hướng Dẫn Kiểm Thử Nhanh (Quickstart Guide): Khởi Tạo Cơ Sở Dữ Liệu

**Tính năng**: `001-setup-database`  
**Nhánh**: `001-setup-database`  
**Ngày**: 2026-11-06  

Tài liệu này cung cấp các kịch bản kiểm thử chạy thực tế (runnable validation scenarios) từng bước để xác thực tính năng nền tảng cơ sở dữ liệu đã hoạt động hoàn chỉnh và sẵn sàng cho các sprint tiếp theo.

---

## 1. Điều Kiện Tiên Quyết (Prerequisites)

- **Python**: Phiên bản 3.10 trở lên.
- **Docker & Docker Compose**: Để chạy PostgreSQL 16 cục bộ (hoặc có chuỗi kết nối từ dịch vụ Neon/Supabase).
- **Git**: Đang ở nhánh làm việc `001-setup-database`.

---

## 2. Thiết Lập Môi Trường (Setup Commands)

### Bước 1: Khởi động CSDL PostgreSQL qua Docker

Tại thư mục gốc dự án, khởi chạy service `postgres`:

```bash
docker compose up -d postgres
```

Kiểm tra container đang chạy và ở trạng thái healthy:

```bash
docker ps --filter "name=snapbooth_postgres"
```

### Bước 2: Thiết lập môi trường ảo Python & Cài đặt thư viện

Di chuyển vào thư mục backend và cài đặt dependencies:

```bash
cd src/backend

# Tạo môi trường ảo (nếu chưa có)
python -m venv .venv

# Kích hoạt môi trường ảo
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

# Cài đặt thư viện backend
pip install -r requirements.txt
```

### Bước 3: Cấu hình biến môi trường `.env`

Tạo tệp `.env` từ `.env.example`:

```bash
cp .env.example .env
```

Đảm bảo biến `DATABASE_URL` trỏ đúng tới CSDL cục bộ:
```env
DATABASE_URL=postgresql+asyncpg://snapbooth_user:snapbooth_secret@localhost:5432/snapbooth_dev
DB_PREPARED_STATEMENT_CACHE_SIZE=0
```

---

## 3. Các Kịch Bản Kiểm Thử Xác Thực (Validation Scenarios)

### Kịch Bản 1: Kiểm tra kết nối CSDL độc lập (Health Check Script)

Chạy script kiểm tra kết nối để xác thực cấu hình `pydantic-settings` và driver `asyncpg`:

```bash
python scripts/check_db.py
```

- **Kết quả mong đợi**:
  - Script in ra: `[SUCCESS] Connected to PostgreSQL 16.x successfully!`
  - Hiển thị độ trễ truy vấn `SELECT 1` dưới 50ms.
  - Thoát với exit code `0`.

---

### Kịch Bản 2: Thực thi Migration ban đầu của Alembic

Thực hiện tạo lập toàn bộ 8 bảng, khóa ngoại, ràng buộc và chỉ mục theo đúng [data-model.md](file:///d:/Tai_lieu/mon_hoc/NM_CNPM/Snapbook/SnapBooth/specs/001-setup-database/data-model.md):

```bash
alembic upgrade head
```

- **Kết quả mong đợi**:
  - Alembic thông báo áp dụng thành công revision `001_initial_schema`.
  - Không có lỗi cú pháp hoặc xung đột khóa ngoại.
  - Thời gian thực thi dưới 5 giây (đạt tiêu chí **SC-001**).

Kiểm tra đối soát các bảng trong PostgreSQL:
```bash
docker exec -it snapbooth_postgres psql -U snapbooth_user -d snapbooth_dev -c "\dt"
```
Danh sách gồm đủ 8 bảng: `users`, `events`, `guest_sessions`, `photos`, `assets`, `photo_reactions`, `reports`, `audit_logs` cùng bảng `alembic_version`.

---

### Kịch Bản 3: Nạp dữ liệu mẫu môi trường phát triển (Seed Data)

Nạp dữ liệu mẫu ban đầu để kiểm tra tính toàn vẹn của các ràng buộc:

```bash
python scripts/seed_data.py
```

- **Kết quả mong đợi**:
  - Thêm tài khoản quản trị: `admin@snapbooth.local` (role: `admin`).
  - Thêm tài khoản host: `host@snapbooth.local` (role: `host`).
  - Tạo 1 sự kiện mẫu và 4 tài nguyên trang trí (sticker, frame) có trường `public_id` và nhãn `tags` JSONB.
  - Chạy lại lần 2 không bị lỗi trùng lặp khóa chính (idempotent).

---

### Kịch Bản 4: Kiểm tra hạ cấp và nâng cấp lại Migration (Rollback Test)

Đảm bảo script migration của Alembic có thể rollback sạch sẽ khi cần:

```bash
# Hạ cấp về trạng thái ban đầu
alembic downgrade base

# Xác nhận tất cả các bảng đã được xóa sạch
docker exec -it snapbooth_postgres psql -U snapbooth_user -d snapbooth_dev -c "\dt"

# Nâng cấp lại lên phiên bản mới nhất
alembic upgrade head
```

- **Kết quả mong đợi**:
  - Lệnh `downgrade base` hoàn tất không có lỗi foreign key dependency lock.
  - Lệnh `upgrade head` phục hồi đầy đủ toàn bộ bảng và chỉ mục.

---

### Kịch Bản 5: Kiểm tra Dependency `get_db` qua FastAPI Health Endpoint

Khởi động server phát triển FastAPI:

```bash
uvicorn app.main:app --reload --port 8000
```

Gửi yêu cầu GET đến endpoint kiểm tra sức khỏe CSDL:

```bash
curl http://localhost:8000/api/v1/health/db
```

- **Kết quả mong đợi**:
  - Trả về mã HTTP `200 OK`.
  - JSON phản hồi tuân thủ đúng hợp đồng [contracts/db-dependency.py](file:///d:/Tai_lieu/mon_hoc/NM_CNPM/Snapbook/SnapBooth/specs/001-setup-database/contracts/db-dependency.py):
    ```json
    {
      "success": true,
      "data": {
        "database_version": "PostgreSQL 16.x...",
        "latency_ms": 3.8,
        "pool_size": 10,
        "checked_at": "..."
      },
      "message": "Database connection is healthy"
    }
    ```
