# Danh Sách Tác Vụ Triển Khai (Tasks): Quản Lý Nhãn Dán & Tài Nguyên (Sticker & Asset Management)

**Đầu vào**: Các tài liệu thiết kế từ `/specs/003-sticker-asset-management/` (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`)  
**Nhánh tính năng**: `003-sticker-asset-management`  
**Ngày tạo**: 2026-11-10  

---

## Định Dạng: `- [ ] [TaskID] [P?] [Story?] Mô tả chi tiết kèm đường dẫn tệp`

- **[P]**: Có thể thực hiện song song (khác tệp, không phụ thuộc tác vụ chưa hoàn thành).
- **[Story]**: Nhãn User Story tương ứng (`[US1]`, `[US2]`, `[US3]`, `[US4]`).
- Mọi tác vụ đều có đường dẫn tệp chính xác và các ràng buộc dữ liệu được trích dẫn cụ thể.

---

## Phase 1: Thiết Lập Cơ Cấu (Setup & Shared Infrastructure)

**Mục đích**: Cài đặt thư viện mới cho việc tải lên đám mây, xử lý form multipart và chuẩn bị dữ liệu mẫu phục vụ kiểm thử.

- [X] T001 Khai báo và cài đặt các thư viện mới vào `src/backend/requirements.txt`: `cloudinary>=1.39.0`, `python-multipart>=0.0.9`, `Pillow>=10.2.0` và cài đặt vào môi trường ảo `.venv`
- [X] T002 [P] Tạo tệp ảnh mẫu PNG trong suốt phục vụ kiểm thử tải lên tại `src/backend/tests/fixtures/sample_sticker.png` (kích thước $200 \times 200\text{px}$, có kênh alpha trong suốt)

---

## Phase 2: Nền Tảng Chặn (Foundational Prerequisites)

**Mục đích**: Xây dựng service giao tiếp Cloudinary bất đồng bộ, Pydantic schemas và dependency xác thực quyền người dùng.

**⚠️ QUAN TRỌNG**: Không thể bắt đầu các User Story nếu chưa hoàn thành các tác vụ nền tảng này.

- [X] T003 Triển khai dịch vụ Cloudinary bất đồng bộ trong `src/backend/app/services/cloudinary_service.py` với cấu hình SDK từ `settings` (`CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`), bọc lời gọi upload qua `asyncio.to_thread` để không chặn Event Loop, hàm sinh URL thumbnail kích thước $160 \times 160$ qua transformation `c_fit,w_160,h_160,f_auto,q_auto`, và hàm xóa tệp đám mây `delete_asset_image(public_id)`
- [X] T004 [P] Định nghĩa các Pydantic Schemas trong `src/backend/app/schemas/asset.py` theo đúng `contracts/asset-schemas.json`: `AssetTags` (gồm `theme`, `mood`, `color` với fallback mặc định `theme: ["Others"]`), `AssetUploadForm`, `AssetItemResponse`, `AssetListResponse` và `UniformResponse` chuẩn Hiến chương
- [X] T005 [P] Triển khai dependency xác thực người dùng trong `src/backend/app/api/deps.py` cung cấp `get_current_user` và `get_current_admin` trích xuất danh tính từ header `Authorization: Bearer <token>` để kiểm tra quyền hạn Host và Admin

**Điểm kiểm soát**: Nền tảng cốt lõi đã sẵn sàng — các User Story có thể bắt đầu triển khai độc lập.

---

## Phase 3: User Story 1 - Duyệt và Lọc Tài Nguyên Đồ Họa Cho Photo Editor (Độ ưu tiên: P1) 🎯 MVP

**Mục tiêu**: Cung cấp API cho phép trình biên tập ảnh Photo Editor duyệt và lọc danh sách stickers, frames theo danh mục và thẻ chủ đề.

**Kiểm thử độc lập**: Gọi `GET /api/v1/assets?type=sticker&theme=birthday` trả về HTTP 200 OK kèm danh sách sticker đã được lọc và các đường dẫn `preview_url` tối ưu cho mobile.

- [X] T006 [P] [US1] Xây dựng bài kiểm thử hợp đồng và tích hợp cho API duyệt tài nguyên trong `src/backend/tests/test_assets.py` kiểm tra các trường hợp: lấy tất cả tài nguyên khả dụng (`is_active=True`), lọc theo `type`, lọc theo thẻ `theme`, phân trang `page/limit` và kiểm tra cấu trúc phản hồi chuẩn
- [X] T007 [US1] Triển khai endpoint duyệt danh sách tài nguyên `GET /api/v1/assets` trong `src/backend/app/api/v1/assets.py` sử dụng `Depends(get_db)` với bộ lọc truy vấn: `type`, `theme`, `mood`, `color`, phân trang `page` (mặc định 1) và `limit` (mặc định 50), hỗ trợ lấy tài nguyên hệ thống (`is_system=True`) kết hợp với tài nguyên của Host hiện tại
- [X] T008 [US1] Đăng ký router `assets.router` vào ứng dụng FastAPI chính trong `src/backend/app/main.py` với tiền tố `f"{settings.API_V1_STR}/assets"` và tag `"assets"`

**Điểm kiểm soát**: User Story 1 hoàn thành độc lập — Photo Editor có thể hiển thị thanh công cụ sticker/khung ảnh ngay lập tức.

---

## Phase 4: User Story 2 - Tải Lên Tài Nguyên Kèm Thẻ Metadata & Fallback "Others" (Độ ưu tiên: P1) 🎯 MVP

**Mục tiêu**: Cho phép Admin/Host tải lên sticker/frame từ máy tính, stream lên Cloudinary và tự động gán nhãn `theme: ["Others"]` nếu không chọn nhãn cụ thể.

**Kiểm thử độc lập**: Gửi yêu cầu `POST /api/v1/assets/upload` với file PNG và metadata; kiểm tra trả về HTTP 201 Created và bản ghi xuất hiện trong CSDL với `public_id` và `preview_url`. Thử gửi không có tags để xác nhận tự động gán `"Others"`. Thử gửi file $>5\text{MB}$ để xác nhận trả về HTTP 400 Bad Request.

- [X] T009 [P] [US2] Xây dựng bài kiểm thử tải lên tài nguyên trong `src/backend/tests/test_assets.py` kiểm tra: tải lên thành công tệp PNG trong suốt kèm nhãn đầy đủ, tải lên thành công khi bỏ trống nhãn với fallback tự động `theme: ["Others"]`, từ chối tệp không đúng định dạng ảnh hoặc vượt quá kích thước $5\text{MB}$ (HTTP 400)
- [X] T010 [US2] Triển khai endpoint tải lên tài nguyên `POST /api/v1/assets/upload` trong `src/backend/app/api/v1/assets.py` nhận payload `multipart/form-data`: `file: UploadFile`, `name: str`, `type: str`, `tags: Optional[str]`, `is_system: bool = False`, kiểm tra tính hợp lệ của tệp (đuôi file, dung lượng $\le 5\text{MB}$), gọi `cloudinary_service.upload_asset_image()`, parse và gán fallback nhãn `"Others"`, tạo bản ghi vào bảng `assets` và trả về HTTP 201 Created

**Điểm kiểm soát**: User Story 2 hoàn thành độc lập — người dùng có thể tự do mở rộng kho tài nguyên từ giao diện quản trị.

---

## Phase 5: User Story 3 - Cung Cấp Dữ Liệu Nền Tảng Cho AI & Loại Trừ 100% "Others" (Độ ưu tiên: P2)

**Mục tiêu**: Cung cấp endpoint chuyên dụng cho AI Concept Advisor truy vấn tài nguyên theo ngữ cảnh sự kiện, đảm bảo loại trừ hoàn toàn các tài nguyên nhóm "Others".

**Kiểm thử độc lập**: Gọi `GET /api/v1/assets/ai-recommendations?theme=birthday`, xác minh 100% kết quả trả về không chứa bất kỳ sticker nào có thẻ `theme` chứa `"Others"`.

- [X] T011 [P] [US3] Xây dựng bài kiểm thử chuyên dụng cho AI Advisor trong `src/backend/tests/test_assets.py` xác minh: truy vấn gợi ý theo bối cảnh chủ đề/cảm xúc, kiểm tra tốc độ phản hồi qua chỉ mục GIN, và khẳng định 100% không có asset nào mang nhãn `"Others"` lọt vào danh sách kết quả (thỏa mãn SC-003)
- [X] T012 [US3] Triển khai endpoint gợi ý AI `GET /api/v1/assets/ai-recommendations` trong `src/backend/app/api/v1/assets.py` nhận tham số `theme: Optional[str]`, `mood: Optional[str]`, `limit: int = 20`, thực thi câu lệnh truy vấn bất đồng bộ sử dụng toán tử GIN JSONB kết hợp phủ định `~Asset.tags["theme"].contains(["Others"])` và lọc theo `is_active = True`

**Điểm kiểm soát**: User Story 3 hoàn thành độc lập — AI Concept Advisor có nguồn dữ liệu chuẩn xác để tư vấn cho người dùng mà không bị nhiễu bởi các sticker rác.

---

## Phase 6: User Story 4 - Phân Quyền Sở Hữu Host & Quản Lý Vòng Đời Xóa Mềm (Độ ưu tiên: P2)

**Mục tiêu**: Phân định ranh giới giữa tài nguyên toàn cục hệ thống (`is_system=True`) và tài nguyên riêng tư của Host (`is_system=False`), đồng thời hỗ trợ vô hiệu hóa/xóa mềm an toàn.

**Kiểm thử độc lập**: Host A không thể xóa tài nguyên của Host B hoặc tài nguyên Admin; gọi `DELETE /api/v1/assets/{id}` chuyển `is_active` thành `False`, asset biến mất khỏi thanh công cụ nhưng ảnh trên Cloudinary vẫn nguyên vẹn.

- [X] T013 [P] [US4] Xây dựng bài kiểm thử phân quyền và xóa mềm trong `src/backend/tests/test_assets.py` kiểm tra: Host chỉ thấy và quản lý tài nguyên của mình và tài nguyên chung hệ thống, chặn Host sửa/xóa tài nguyên của Host khác (HTTP 403), thực hiện xóa mềm `is_active=False` thành công
- [X] T014 [US4] Triển khai endpoint lấy chi tiết `GET /api/v1/assets/{id}` và endpoint xóa mềm `DELETE /api/v1/assets/{id}` trong `src/backend/app/api/v1/assets.py` kiểm tra quyền sở hữu (`created_by == current_user.id` hoặc `current_user.role == 'admin'`), cập nhật cờ `is_active = False` và ghi nhận nhật ký thao tác

**Điểm kiểm soát**: User Story 4 hoàn thành độc lập — hệ thống bảo mật đa người dùng hoàn chỉnh.

---

## Phase 7: Hoàn Thiện & Kiểm Tra Toàn Diện (Polish & Cross-Cutting Concerns)

**Mục đích**: Cập nhật tài liệu kỹ thuật và chạy nghiệm thu toàn bộ 7 kịch bản kiểm thử thực tế.

- [X] T015 [P] Cập nhật tài liệu hướng dẫn sử dụng backend `src/backend/README.md` bổ sung hướng dẫn cấu hình biến môi trường Cloudinary và danh mục các API tài nguyên mới
- [X] T016 Thực thi toàn bộ 7 kịch bản kiểm thử nghiệm thu theo tài liệu `specs/003-sticker-asset-management/quickstart.md` để xác nhận hệ thống sẵn sàng 100%

---

## Phụ Thuộc & Thứ Tự Thực Thi (Dependencies & Execution Order)

### Phụ thuộc giữa các Phase

```mermaid
flowchart TD
    P1[Phase 1: Setup] --> P2[Phase 2: Foundational]
    P2 --> US1[Phase 3: US1 - Duyệt Tài Nguyên P1 🎯 MVP]
    P2 --> US2[Phase 4: US2 - Tải Lên & Tagging P1 🎯 MVP]
    US1 --> US3[Phase 5: US3 - Nguồn Dữ Liệu Cho AI P2]
    US2 --> US3
    US1 --> US4[Phase 6: US4 - Phân Quyền & Xóa Mềm P2]
    US2 --> US4
    US3 --> P7[Phase 7: Polish & Validation]
    US4 --> P7
```

### Phụ thuộc giữa các User Story

1. **User Story 1 (P1 - Duyệt tài nguyên)**: Phụ thuộc vào Phase 2 (`schemas/asset.py`). Không phụ thuộc vào US2 vì đã có sẵn dữ liệu mồi từ sprint trước (`seed_data.py`).
2. **User Story 2 (P1 - Tải lên tài nguyên)**: Phụ thuộc vào Phase 2 (`cloudinary_service.py`, `schemas/asset.py`). Cùng với US1 tạo thành bộ MVP hoàn chỉnh cho việc quản lý tài nguyên.
3. **User Story 3 (P2 - Nguồn dữ liệu AI Advisor)**: Phụ thuộc vào dữ liệu có sẵn từ US1/US2 để kiểm tra bộ lọc loại trừ "Others".
4. **User Story 4 (P2 - Phân quyền & Xóa mềm)**: Phụ thuộc vào US2 (để có tài nguyên do Host tạo) và dependency xác thực `deps.py`.

---

## Khả Năng Thực Hiện Song Song (Parallel Opportunities)

### Trong Phase 1 & 2:
- `T002` (sample_sticker.png) có thể tạo song song với `T001` (requirements.txt).
- `T004` (schemas/asset.py) và `T005` (deps.py) có thể viết song song với `T003` (cloudinary_service.py).

### Trong các User Stories:
- Các bài kiểm thử `T006`, `T009`, `T011`, `T013` (TDD) có thể viết song song trước khi triển khai endpoints tương ứng.

---

## Chiến Lược Triển Khai (Implementation Strategy)

### Phạm vi MVP Khuyến Nghị (User Story 1 & 2)
1. Hoàn thành **Phase 1** (Setup) và **Phase 2** (Foundational).
2. Hoàn thành **Phase 3** (User Story 1) và **Phase 4** (User Story 2).
3. **DỪNG LẠI & KIỂM THỬ**: Thử nghiệm tải lên một sticker qua Swagger UI hoặc cURL và mở Photo Editor duyệt xem ảnh thu nhỏ có hiển thị mượt mà không. Đây là giá trị cốt lõi (MVP) cần thiết nhất cho ứng dụng.
4. Triển khai tiếp **Phase 5** (AI Concept Advisor feed) và **Phase 6** (Phân quyền Host & Xóa mềm).
