# Kế Hoạch Triển Khai (Implementation Plan): Quản Lý Nhãn Dán & Tài Nguyên (Sticker & Asset Management)

**Nhánh tính năng**: `003-sticker-asset-management` | **Ngày**: 2026-11-10 | **Tài liệu đặc tả**: [spec.md](spec.md)

**Đầu vào**: Đặc tả kỹ thuật từ `/specs/003-sticker-asset-management/spec.md`

---

## Tóm Tắt (Summary)

Phân hệ Quản lý Nhãn dán & Tài nguyên Đồ họa (Sticker & Asset Management) cung cấp thư viện đồ họa (stickers, frames, filters, backgrounds) phục vụ trực tiếp cho trình biên tập ảnh Photo Editor của SnapBooth. Hệ thống cho phép Quản trị viên (Admin) và Chủ sự kiện (Host) tải lên các tệp đồ họa cá nhân hóa, tự động đẩy lên dịch vụ lưu trữ đám mây Cloudinary theo Chính sách Không Lưu Trữ File Cục Bộ (Zero Local Storage), đồng thời lưu trữ siêu dữ liệu phân loại (`tags`: `theme`, `mood`, `color`) dưới định dạng JSONB trên PostgreSQL 16. Khi người dùng không chọn thẻ, hệ thống tự động gán nhãn `"Others"`. Điểm mấu chốt: Cung cấp endpoint chuyên dụng cho AI Concept Advisor với bộ lọc loại trừ 100% các tài nguyên nhóm `"Others"` nhờ tối ưu hóa qua chỉ mục GIN (`idx_assets_tags_gin`).

---

## Bối Cảnh Kỹ Thuật (Technical Context)

**Ngôn ngữ/Phiên bản**: Python 3.11+ (Hỗ trợ Python 3.13)  
**Thư viện chính**:
- `fastapi>=0.110.0` (Web API framework)
- `sqlalchemy>=2.0.28` (Async ORM & query builder)
- `asyncpg>=0.29.0` (PostgreSQL async driver)
- `cloudinary>=1.39.0` (SDK đám mây lưu trữ ảnh & sinh transformation thumbnail)
- `python-multipart>=0.0.9` (Xử lý upload stream `multipart/form-data`)
- `pydantic>=2.6.4` & `pydantic-settings>=2.2.1` (Validation & cấu hình môi trường)

**Lưu trữ**:
- Cơ sở dữ liệu: PostgreSQL 16 (Bảng `assets` kèm chỉ mục GIN `idx_assets_tags_gin`)
- Đám mây: Cloudinary Media Storage (CDN)

**Kiểm thử**: `pytest`, `pytest-asyncio`, `httpx` (ASGITransport mô phỏng API calls)  
**Nền tảng mục tiêu**: Docker Container (`postgres:16-alpine`), Cloud deployment (Neon/Supabase/Render)  
**Loại dự án**: Dịch vụ Web API RESTful  
**Mục tiêu hiệu năng**:
- Tải lên hoàn tất trong thời gian $< 3\text{s}$ đối với tệp dung lượng $\le 5\text{MB}$.
- Tải danh mục 50 nhãn dán đầu tiên cho mobile client trong thời gian $< 800\text{ms}$.
- Truy vấn gợi ý CSDL cho AI Advisor $< 20\text{ms}$ trên tập dữ liệu $5.000+$ assets.

**Ràng buộc cốt lõi**:
- Tuân thủ tuyệt đối quy tắc Zero Local File Storage (không lưu nhị phân lên server disk hoặc DB).
- Loại trừ 100% nhãn "Others" khỏi nguồn cấp dữ liệu cho AI Concept Advisor.
- Xử lý bất đồng bộ không chặn Event Loop qua `asyncio.to_thread` khi gọi Cloudinary SDK.

---

## Thẩm Định Hiến Chương (Constitution Check)

*Kiểm tra tính tuân thủ các nguyên tắc cốt lõi của SnapBooth Project Constitution:*

| Nguyên Tắc Hiến Chương | Hiện Trạng Đáp Ứng | Đánh Giá |
| :--- | :--- | :---: |
| **1. Quản trị Bí mật & Cấu hình** | Toàn bộ thông tin kết nối Cloudinary được nạp từ `.env` qua `Settings` (pydantic-settings), không hardcode secret. | **PASS** |
| **2. Zero Local File Storage** | Ảnh được stream trực tiếp lên Cloudinary; PostgreSQL chỉ lưu `file_url`, `preview_url`, `public_id`. | **PASS** |
| **3. Trải nghiệm Khách mượt mà** | Khách chụp ảnh không cần đăng ký tài khoản vẫn xem và dán được sticker; thumbnail nhẹ (160x160) giúp mobile load tức thì. | **PASS** |
| **4. AI Tiết Kiệm & Có Mục Đích** | Tầng CSDL tự động lọc và loại trừ "Others" qua chỉ mục GIN trước khi AI chấm điểm, tiết kiệm token tối đa. | **PASS** |
| **5. Chuẩn Hóa Phản Hồi API** | Toàn bộ endpoints trả về định dạng chuẩn: `{"success": true, "data": ..., "message": ...}`. | **PASS** |
| **6. Nghiêm ngặt về Type Hints** | 100% Request/Response được định nghĩa bằng Pydantic Schemas có type hints đầy đủ. | **PASS** |

---

## Cấu Trúc Mã Nguồn (Project Structure)

```text
src/backend/
├── app/
│   ├── api/
│   │   ├── deps.py                     # Dependency xác thực người dùng (get_current_user, get_current_admin)
│   │   └── v1/
│   │       ├── assets.py               # [MỚI] Routers API: Upload, Browse, Detail, Delete, AI-Recommendations
│   │       └── health.py               # Health check route
│   ├── core/
│   │   ├── config.py                   # Cấu hình môi trường (Cloudinary credentials)
│   │   └── database.py                 # Async engine & session pooling
│   ├── models/
│   │   └── asset.py                    # Model Asset SQLAlchemy 2.0 (Đã có sẵn từ Sprint 001)
│   ├── schemas/
│   │   └── asset.py                    # [MỚI] Pydantic schemas: AssetTags, AssetUploadForm, AssetResponse
│   └── services/
│       └── cloudinary_service.py       # [MỚI] Service upload, delete và transform ảnh trên Cloudinary
├── tests/
│   ├── fixtures/
│   │   └── sample_sticker.png          # [MỚI] Ảnh mẫu PNG trong suốt phục vụ test tự động
│   └── test_assets.py                  # [MỚI] Suite kiểm thử tự động toàn diện cho Asset Management
└── requirements.txt                    # Bổ sung cloudinary và python-multipart
```

---

## Kế Hoạch Thực Hiện Theo Từng Giai Đoạn

### Giai đoạn 0: Nghiên cứu Kỹ thuật (Research & Decision)
- Hoàn tất tài liệu `research.md` giải quyết 6 quyết định kỹ thuật: xử lý bất đồng bộ Cloudinary, cơ chế sinh thumbnail động, truy vấn nhãn JSONB GIN, loại trừ nhãn "Others" cho AI, kiểm thực tệp và cơ chế xóa mềm an toàn.

### Giai đoạn 1: Thiết kế & Hợp đồng Giao diện (Design & Contracts)
- Hoàn tất `data-model.md` chi tiết thực thể `assets` và cấu trúc JSONB `tags`.
- Hoàn tất hợp đồng OpenAPI `contracts/asset-api.yaml` và Pydantic DTO `contracts/asset-schemas.json`.
- Hoàn tất tài liệu kiểm thử thực tế `quickstart.md` với 7 kịch bản kiểm thử nghiệm thu.

### Giai đoạn 2: Lập Danh Sách Tác Vụ Chi Tiết (Tasks)
- Sẵn sàng chuyển giao cho lệnh `/speckit-tasks` để bóc tách thành các công việc triển khai mã nguồn và viết bài test tự động.

---

## Theo Dõi Độ Phức Tạp (Complexity Tracking)

*Không có vi phạm hay ngoại lệ nào so với Hiến chương dự án.*

