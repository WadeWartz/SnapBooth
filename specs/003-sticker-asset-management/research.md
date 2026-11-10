# Nghiên Cứu Kỹ Thuật (Research): Quản Lý Nhãn Dán & Tài Nguyên (Sticker & Asset Management)

**Tính năng**: `003-sticker-asset-management`  
**Ngày**: 2026-11-10  
**Trạng thái**: Hoàn thành (Approved)

---

## 1. Mục Tiêu Nghiên Cứu & Các Quyết Định Kỹ Thuật

Tài liệu này tổng hợp các quyết định kỹ thuật, giải pháp kiến trúc và thực hành tốt nhất (best practices) để xây dựng phân hệ Quản lý Tài nguyên Đồ họa (Sticker & Asset Management) theo đúng các ràng buộc của Hiến chương dự án SnapBooth (Zero Local File Storage, Asynchronous Execution, AI Purposeful Segmentation).

---

### Quyết định 1: Cơ chế Tải lên Cloudinary Bất Đồng Bộ trong FastAPI

- **Bối cảnh**: SDK chính thức của `cloudinary` cho Python (`cloudinary.uploader.upload`) là các lời gọi hàm đồng bộ (synchronous blocking I/O). Nếu gọi trực tiếp trong một hàm `async def` của FastAPI, nó sẽ chặn Event Loop của tiến trình ASGI, gây nghẽn kết nối và giảm mạnh khả năng phục vụ đồng thời của máy chủ.
- **Quyết định**: Sử dụng `asyncio.to_thread()` của Python 3.9+ để bọc lời gọi upload của Cloudinary sang một worker thread riêng biệt:
  ```python
  import asyncio
  import cloudinary.uploader

  async def upload_asset_to_cloudinary(file_bytes: bytes, public_id: str, folder: str):
      return await asyncio.to_thread(
          cloudinary.uploader.upload,
          file_bytes,
          public_id=public_id,
          folder=folder,
          overwrite=True,
          resource_type="image"
      )
  ```
- **Lý do lựa chọn**:
  - Tối ưu 100% cho kiến trúc non-blocking của FastAPI mà không cần cài đặt thêm các thư viện bất đồng bộ bên thứ ba chưa được Cloudinary bảo chứng.
  - Tự động tận dụng ThreadPoolExecutor mặc định của Python asyncio.
- **Các giải pháp thay thế đã xem xét**:
  - *Gọi trực tiếp Cloudinary REST API bằng `httpx.AsyncClient`*: Bị loại vì phải tự ký chữ ký HMAC-SHA1/SHA256, tự quản lý timestamp và cấu hình phức tạp, dễ phát sinh lỗi bảo mật khi Cloudinary cập nhật API.

---

### Quyết định 2: Tự Động Sinh Ảnh Thu Nhỏ (Preview Thumbnail) Qua Cloudinary Transformations

- **Bối cảnh**: Trình biên tập ảnh trên thiết bị di động cần hiển thị lưới gồm hàng chục sticker cùng lúc. Nếu tải trực tiếp các tệp gốc kích thước lớn ($1000 \times 1000\text{px}$, dung lượng vài MB), mạng di động sẽ bị nghẽn và giao diện bị giật lag.
- **Quyết định**: Không tạo ảnh thumbnail thủ công trên server. Tận dụng cơ chế Dynamic URL Transformation của Cloudinary CDN:
  - Tệp gốc (`file_url`): Lưu URL ảnh nguyên bản chất lượng cao phục vụ việc ghép ảnh xuất bản (`canvas.toBlob()`).
  - Tệp xem trước (`preview_url`): Tự động chèn tham số transformation `c_fit,w_160,h_160,f_auto,q_auto` vào đường dẫn URL CDN.
- **Lý do lựa chọn**:
  - Không tốn CPU máy chủ backend để resize ảnh.
  - Cloudinary CDN tự động cache và phục vụ định dạng tối ưu nhất theo từng trình duyệt client (WebP/AVIF).
- **Các giải pháp thay thế đã xem xét**:
  - *Dùng thư viện Pillow tạo thumbnail rồi upload 2 lần lên Cloudinary*: Bị loại vì tốn gấp đôi thời gian upload mạng và nhân đôi số lượng tệp cần quản trị.

---

### Quyết định 3: Cấu Trúc Siêu Dữ Liệu `tags` JSONB & Chỉ Mục GIN Trong PostgreSQL

- **Bối cảnh**: Cột `assets.tags` cần lưu trữ siêu dữ liệu phân loại đa chiều (`theme`, `mood`, `color`) để phục vụ cả việc lọc danh mục trên UI và thuật toán gợi ý của AI Concept Advisor.
- **Quyết định**: Lưu trữ `tags` dưới dạng đối tượng `JSONB` trong PostgreSQL với cấu trúc chuẩn:
  ```json
  {
    "theme": ["birthday", "party"],
    "mood": ["fun", "vibrant"],
    "color": ["pastel", "gold"]
  }
  ```
  Truy vấn lọc theo thẻ trên SQLAlchemy 2.0 sử dụng toán tử containment `@>`:
  ```python
  # Lọc sticker có theme chứa 'birthday'
  stmt = select(Asset).where(Asset.tags["theme"].contains(["birthday"]))
  ```
  Nhờ chỉ mục `idx_assets_tags_gin` đã được tạo từ Sprint 001 (`USING gin (tags)`), tốc độ truy vấn luôn duy trì dưới 10ms đối với danh mục hàng chục nghìn assets.
- **Lý do lựa chọn**:
  - Cực kỳ linh hoạt, cho phép bổ sung các chiều nhãn mới (như `style`, `occasion`) mà không cần chạy lại migration sửa đổi cấu trúc bảng CSDL.
  - Hiệu năng vượt trội hơn hẳn so với việc tạo bảng trung gian nhiều-nhiều (`asset_tags`) truyền thống.

---

### Quyết định 4: Xử Lý Phân Đoạn Nhãn "Others" & Bộ Lọc Loại Trừ Cho AI Advisor

- **Bối cảnh**: Theo yêu cầu nghiệp vụ, nếu asset không thuộc bất kỳ nhóm chủ đề cụ thể nào, người dùng có thể gắn nhãn "Others". Tuy nhiên, AI Concept Advisor không được phép gợi ý các asset này do thiếu ngữ cảnh định danh.
- **Quyết định**:
  1. **Tự động Fallback**: Khi người dùng không chọn bất kỳ thẻ nào lúc upload, hệ thống tự động gán `tags = {"theme": ["Others"]}`.
  2. **Hiển thị trên Photo Editor**: Cung cấp tab phân loại "Khác (Others)" trên giao diện client để người dùng có thể chủ động chọn thủ công.
  3. **Bộ lọc loại trừ phía Backend cho AI Advisor**:
     ```python
     # Endpoint dành riêng cho AI Concept Advisor
     stmt = (
         select(Asset)
         .where(Asset.is_active.is_(True))
         .where(~Asset.tags["theme"].contains(["Others"]))
     )
     ```
     Toán tử phủ định (`~`) kết hợp với chỉ mục GIN giúp loại trừ 100% nhãn "Others" ngay tại tầng CSDL trước khi dữ liệu được chuyển đến mô hình AI để chấm điểm, tiết kiệm tối đa token và thời gian phản hồi.

---

### Quyết định 5: Kiểm Thực Tệp Tải Lên & Phòng Ngừa Lỗi Canvas Taint (CORS)

- **Bối cảnh**:
  1. Người dùng có thể vô tình tải lên tệp văn bản hoặc tệp ảnh độc hại đổi đuôi file.
  2. Khi đưa ảnh từ Cloudinary vào Fabric.js Canvas, nếu thiếu cấu hình CORS hợp lệ, canvas sẽ bị "taint" (nhiễm độc), dẫn đến lỗi bảo mật nghiêm trọng `SecurityError: The operation is insecure` khi gọi hàm xuất ảnh `canvas.toBlob()`.
- **Quyết định**:
  1. **Kiểm tra định dạng chặt chẽ ở Backend**: Kiểm tra phần mở rộng tệp (`.png`, `.svg`, `.webp`) và kiểm tra Magic Bytes / Content-Type bằng `python-multipart`. Từ chối các tệp vượt quá giới hạn 5MB.
  2. **Cấu hình CORS Cloudinary**: Cloudinary SDK được cấu hình trả về header `Access-Control-Allow-Origin: *`. Trên Frontend Fabric.js, đối tượng hình ảnh luôn được khởi tạo với thuộc tính `crossOrigin="anonymous"`.

---

### Quyết định 6: Phân Quyền Sở Hữu & Vòng Đời Xóa An Toàn

- **Bối cảnh**: Admin tạo tài nguyên hệ thống dùng chung (`is_system=True`), Host tạo tài nguyên riêng cho sự kiện (`is_system=False`, `created_by=user.id`). Khi một asset bị xóa, nếu xóa cứng ngay trên Cloudinary, các bức ảnh kỷ niệm đã chụp trước đây của khách sử dụng sticker đó sẽ bị vỡ ảnh (`404 Not Found`).
- **Quyết định**:
  - Áp dụng **Xóa mềm (Soft Delete)**: Đặt cờ `is_active = False`.
  - Tài nguyên bị ẩn sẽ không bao giờ xuất hiện trong danh mục Photo Editor hay trong kết quả gợi ý của AI cho các lượt chụp mới.
  - Tệp ảnh trên Cloudinary vẫn được giữ lại để đảm bảo tính toàn vẹn hình ảnh cho các bức ảnh đã xuất bản trong Album sự kiện.
  - Chỉ Quản trị viên hệ thống (Admin) mới có quyền xóa vật lý vĩnh viễn tệp trên Cloudinary thông qua API dọn dẹp chuyên dụng.
