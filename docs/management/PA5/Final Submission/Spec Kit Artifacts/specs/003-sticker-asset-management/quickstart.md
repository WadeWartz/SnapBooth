# Hướng Dẫn Kiểm Thử Nhanh (Quickstart Guide): Quản Lý Nhãn Dán & Tài Nguyên (Sticker & Asset Management)

**Tính năng**: `003-sticker-asset-management`  
**Ngày**: 2026-11-10  
**Trạng thái**: Hoàn thành (Approved)

Tài liệu này cung cấp các kịch bản kiểm thử chạy thực tế (runnable validation scenarios) từng bước để xác minh tính năng quản lý tài nguyên đồ họa hoạt động hoàn chỉnh từ tầng API, lưu trữ đám mây Cloudinary tới truy vấn CSDL.

---

## 1. Điều Kiện Tiên Quyết (Prerequisites)

1. **Docker & PostgreSQL**: Đang chạy container `snapbooth_postgres` trên cổng 5432 (`docker compose up -d postgres`).
2. **Cơ sở dữ liệu**: Đã áp dụng migration ban đầu (`alembic upgrade head`) và nạp dữ liệu mồi (`python scripts/seed_data.py`).
3. **Cấu hình Cloudinary**: Tệp `.env` trong `src/backend` đã khai báo đầy đủ `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`.
4. **Môi trường Python**: Đã kích hoạt môi trường ảo `.venv` và cài đặt các thư viện mới (`cloudinary`, `python-multipart`).
5. **Token xác thực**: Có sẵn Access Token của tài khoản Admin (`admin@snapbooth.local`) hoặc Host (`host@snapbooth.local`).

---

## 2. Các Kịch Bản Kiểm Thử Nghiệm Thu (Validation Scenarios)

### Kịch Bản 1: Tải lên Sticker Mới Kèm Thẻ Siêu Dữ Liệu (Admin/Host Upload)

Gửi yêu cầu tải lên tệp PNG trong suốt kèm thông tin metadata đầy đủ:

```bash
curl -X POST "http://localhost:8000/api/v1/assets/upload" \
  -H "Authorization: Bearer <ADMIN_OR_HOST_TOKEN>" \
  -F "file=@tests/fixtures/sample_sticker.png" \
  -F "name=Nón Tiệc Sinh Nhật" \
  -F "type=sticker" \
  -F 'tags={"theme": ["birthday", "party"], "mood": ["fun", "vibrant"], "color": ["pastel"]}' \
  -F "is_system=true"
```

- **Kết quả mong đợi**:
  - Trả về mã HTTP `201 Created`.
  - JSON phản hồi chứa `file_url` trên Cloudinary và `preview_url` (có tham số `w_160,h_160`).
  - Trường `tags` chứa đúng cấu trúc JSON đã gửi.
  - Thời gian xử lý hoàn tất trong dưới **3 giây**.

---

### Kịch Bản 2: Tải lên Không Chọn Thẻ -> Tự động Fallback về "Others"

Tải lên một sticker nhưng để trống trường `tags`:

```bash
curl -X POST "http://localhost:8000/api/v1/assets/upload" \
  -H "Authorization: Bearer <HOST_TOKEN>" \
  -F "file=@tests/fixtures/sample_sticker.png" \
  -F "name=Nhãn Dán Ngẫu Nhiên" \
  -F "type=sticker"
```

- **Kết quả mong đợi**:
  - Trả về mã HTTP `201 Created`.
  - Trường `tags` tự động được gán giá trị mặc định: `{"theme": ["Others"], "mood": [], "color": []}`.

---

### Kịch Bản 3: Duyệt Danh Mục Nhãn Dán Trong Photo Editor Theo Chủ Đề

Mô phỏng thao tác của Photo Editor tải danh sách nhãn dán theo chủ đề `birthday`:

```bash
curl -X GET "http://localhost:8000/api/v1/assets?type=sticker&theme=birthday"
```

- **Kết quả mong đợi**:
  - Trả về mã HTTP `200 OK`.
  - Danh sách chỉ chứa các sticker có thẻ `theme` chứa `"birthday"`.
  - Mỗi mục đều có `preview_url` dung lượng nhẹ để hiển thị tức thì trên thanh công cụ di động.

---

### Kịch Bản 4: Khách Duyệt Nhóm Nhãn Dán "Khác" (Others Tab)

Người dùng bấm vào tab "Khác" trên thanh công cụ nhãn dán:

```bash
curl -X GET "http://localhost:8000/api/v1/assets?type=sticker&theme=Others"
```

- **Kết quả mong đợi**:
  - Trả về danh sách các sticker mang nhãn `"Others"` (bao gồm cả sticker ở Kịch Bản 2).
  - Khách có thể chọn và dán bình thường lên canvas.

---

### Kịch Bản 5: Truy Vấn Dữ Liệu Nền Tảng Cho AI Advisor (Kiểm Tra Loại Trừ "Others")

Gọi endpoint chuyên dụng của AI Concept Advisor để lấy danh mục gợi ý theo chủ đề:

```bash
curl -X GET "http://localhost:8000/api/v1/assets/ai-recommendations?theme=birthday"
```

- **Kết quả mong đợi**:
  - Trả về mã HTTP `200 OK`.
  - Danh sách trả về chỉ chứa các sticker thuộc chủ đề `"birthday"`.
  - **Tiêu chí nghiệm thu cốt lõi (SC-003)**: Tuyệt đối **KHÔNG** chứa bất kỳ asset nào mang nhãn `"Others"` trong toàn bộ danh sách kết quả.

---

### Kịch Bản 6: Kiểm Tra Từ Chối Tệp Quá Cỡ Hoặc Sai Định Dạng

Thử tải lên một tệp văn bản hoặc tệp ảnh vượt quá 5MB:

```bash
curl -X POST "http://localhost:8000/api/v1/assets/upload" \
  -H "Authorization: Bearer <TOKEN>" \
  -F "file=@tests/fixtures/invalid_document.pdf" \
  -F "name=Invalid File" \
  -F "type=sticker"
```

- **Kết quả mong đợi**:
  - Trả về mã HTTP `400 Bad Request`.
  - Thông báo lỗi nêu rõ định dạng tệp không được hỗ trợ.
  - Không có tệp rác nào được đẩy lên Cloudinary và không có bản ghi nào lưu vào CSDL.

---

### Kịch Bản 7: Xóa Mềm Tài Nguyên (Soft Deletion)

Gửi yêu cầu xóa một tài nguyên:

```bash
curl -X DELETE "http://localhost:8000/api/v1/assets/<ASSET_ID>" \
  -H "Authorization: Bearer <TOKEN>"
```

- **Kết quả mong đợi**:
  - Trả về mã HTTP `200 OK`.
  - Gọi lại `GET /api/v1/assets` không còn thấy asset này hiển thị.
  - Tệp ảnh trên Cloudinary vẫn được bảo toàn để các ảnh cũ trong album không bị mất hiển thị.
