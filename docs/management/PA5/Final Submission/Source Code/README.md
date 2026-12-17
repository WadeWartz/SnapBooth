# SnapBooth

SnapBooth là nền tảng Photobooth trực tuyến và album sự kiện số hoá: khách tham gia chỉ cần quét mã QR hoặc nhập mã sự kiện ngắn gọn trên trình duyệt di động mà không cần tải ứng dụng hay tạo tài khoản, tự chụp ảnh theo bố cục đa dạng (single, 1x4 strip, 2x2 grid, polaroid), trang trí ảnh với sticker, frame và gợi ý từ **AI Concept Advisor**, chỉnh sửa ảnh cuối trước khi lưu lên album chung.

---

## 🛠 Kiến Trúc Công Nghệ

- **Frontend**: React 19, Vite 6, TypeScript 5.8, Tailwind CSS 4, Fabric.js 6 (Canvas Photo Editor), Zustand 5, Axios, TanStack React Query, React Router 7.
- **Backend**: FastAPI (Python 3.10+), SQLAlchemy 2.0 (Async), PostgreSQL 16 (`asyncpg`), Alembic, Pydantic v2, Google OAuth 2.0.
- **Cơ sở dữ liệu & Lưu trữ**: PostgreSQL 16 qua Docker Compose; Cloudinary lưu trữ đám mây (Zero Local File Storage Policy).
- **AI & Real-time**: Groq API (`POST /api/v1/ai/recommend` single-shot extraction kèm fallback tự động), Live Photo Wall đồng bộ tự động & nền tảng Socket.IO.

---

## 📋 Yêu Cầu Môi Trường (Prerequisites)

Trước khi bắt đầu, hãy đảm bảo máy tính của bạn đã cài đặt:
1. **Git**
2. **Docker & Docker Compose** (dùng để chạy PostgreSQL cục bộ)
3. **Python**: >= 3.10 (khuyên dùng Python 3.11 – 3.13)
4. **Node.js**: >= 18.x (khuyên dùng Node 20 LTS) và **npm**

---

## 🚀 Hướng Dẫn Cài Đặt và Khởi Chạy Từng Bước

### Bước 1: Khởi động Cơ sở dữ liệu (PostgreSQL)

Tại thư mục gốc của dự án (`SnapBooth/`), mở terminal và chạy:

```bash
docker compose up -d postgres
```

Kiểm tra container cơ sở dữ liệu đang hoạt động:
```bash
docker compose ps
```
> Database PostgreSQL sẽ chạy ở cổng `5432` với user mặc định là `snapbooth_user`, mật khẩu `snapbooth_secret`, cơ sở dữ liệu `snapbooth_dev`.

---

### Bước 2: Thiết lập & Khởi chạy Backend Service (FastAPI)

1. **Di chuyển vào thư mục backend và tạo môi trường ảo Python:**

   - Trên **Windows (PowerShell)**:
     ```powershell
     cd src/backend
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - Trên **macOS / Linux**:
     ```bash
     cd src/backend
     python3 -m venv .venv
     source .venv/bin/activate
     ```

2. **Cài đặt các thư viện phụ thuộc:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Cấu hình tệp môi trường `.env`:**
   Tạo file `.env` từ file mẫu `.env.example`:
   - Trên **Windows (PowerShell)**:
     ```powershell
     Copy-Item .env.example .env
     ```
   - Trên **macOS / Linux**:
     ```bash
     cp .env.example .env
     ```
   *(Các tham số mặc định trong `.env.example` đã khớp với Docker PostgreSQL và frontend cổng 5173. Để dùng đầy đủ tính năng cloud/AI/OAuth, điền thêm `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`, `GROQ_API_KEY`, `GROQ_MODEL`, và `GOOGLE_CLIENT_ID` trong `src/backend/.env`.)*

4. **Chạy Migration Database (Alembic):**
   Cập nhật cấu trúc bảng dữ liệu lên phiên bản mới nhất:
   ```bash
   alembic upgrade head
   ```

5. **(Tùy chọn) Nạp dữ liệu mẫu khởi tạo (Seed Data):**
   ```bash
   python scripts/seed_data.py
   ```
   *Lệnh này sẽ tạo sẵn tài khoản Admin, Host, sự kiện mẫu `DEMO2026`, cùng danh mục sticker/frame ban đầu.*

6. **Khởi chạy máy chủ Backend Development:**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   - API Server sẽ hoạt động tại: **[http://localhost:8000](http://localhost:8000)**
   - Tài liệu tương tác Swagger UI: **[http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)**
   - Kiểm tra sức khỏe kết nối CSDL: **[http://localhost:8000/api/v1/health/db](http://localhost:8000/api/v1/health/db)**

---

### Bước 3: Thiết lập & Khởi chạy Frontend Web Client (React + Vite)

Mở **một cửa sổ terminal mới**, di chuyển vào thư mục frontend:

1. **Di chuyển vào thư mục frontend:**
   ```bash
   cd src/frontend
   ```

2. **Cài đặt các gói phụ thuộc (Dependencies):**
   ```bash
   npm install
   ```

3. **(Tùy chọn) Cấu hình biến môi trường Frontend (`src/frontend/.env`):**
   ```env
   # Để mặc định dùng proxy /api -> http://localhost:8000 khi dev local
   # VITE_API_URL=http://localhost:8000/api/v1
   # VITE_PUBLIC_APP_URL=https://your-public-domain.com
   VITE_GOOGLE_CLIENT_ID=<your-google-oauth-client-id>
   ```
   *(Cần đặt cùng Google OAuth Client ID với `GOOGLE_CLIENT_ID` ở backend để kích hoạt nút Đăng nhập bằng Google.)*

4. **Khởi chạy máy chủ Frontend Development:**
   ```bash
   npm run dev
   ```
   - Ứng dụng web sẽ mở tại: **[http://localhost:5173](http://localhost:5173)**

---

## 🌐 Các Đường Dẫn & Tài Khoản Trải Nghiệm Web

### Các trang chính trên Web:
- **Trang chủ (Landing Page)**: `http://localhost:5173/`
- **Khách tham gia sự kiện (Guest Join)**: `http://localhost:5173/join` (nhập mã `DEMO2026` hoặc quét QR `/join/:code`)
- **Phòng chụp & Photo Editor (Guest Studio)**: `http://localhost:5173/e/:code`
- **Album sự kiện công khai**: `http://localhost:5173/e/:code/album`
- **Màn hình trình chiếu trực tiếp (Live Photo Wall)**: `http://localhost:5173/wall/:code`
- **Đăng ký / Đăng nhập Host (Email hoặc Google OAuth)**: `http://localhost:5173/register`, `http://localhost:5173/login`
- **Hồ sơ cá nhân & đổi mật khẩu**: `http://localhost:5173/profile`
- **Bảng điều khiển quản lý sự kiện (Host Dashboard)**: `http://localhost:5173/dashboard`
- **Chi tiết sự kiện, QR, cài đặt & bàn duyệt ảnh Host**: `http://localhost:5173/dashboard/events/:eventId`
- **Kho Sticker & Frame (Asset Library)**: `http://localhost:5173/dashboard/assets`
- **Cổng quản trị hệ thống (Admin Portal)**: `http://localhost:5173/admin`

### Tài khoản mẫu có sẵn (sau khi chạy `seed_data.py`):
| Vai trò | Email đăng nhập | Mật khẩu | Mục đích |
|---|---|---|---|
| **Host** | `host@snapbooth.local` | `Host123!@#` | Tạo & quản lý sự kiện photobooth, duyệt ảnh, xuất album |
| **Admin** | `admin@snapbooth.local` | `Admin123!@#` | Quản trị hệ thống, duyệt tài nguyên sticker/frame |

---

## 🧪 Kiểm Thử Hệ Thống (Testing)

### Chạy kiểm thử tự động Backend:
Tại thư mục `src/backend/` (đã kích hoạt môi trường ảo):
```bash
pytest -v
```

### Kiểm tra build production Frontend:
Tại thư mục `src/frontend/`:
```bash
npm run build
```
