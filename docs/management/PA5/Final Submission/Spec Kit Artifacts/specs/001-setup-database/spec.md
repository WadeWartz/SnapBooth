# Đặc Tả Tính Năng: Khởi Tạo Cơ Sở Dữ Liệu (Setup Database Foundation)

**Nhánh tính năng**: `001-setup-database`

**Ngày tạo**: 2026-11-06

**Trạng thái**: Bản thảo (Draft)

**Đầu vào**: Mô tả người dùng: "Thiết lập nền tảng cơ sở dữ liệu PostgreSQL bất đồng bộ sử dụng SQLAlchemy 2.0, asyncpg và Alembic migrations"

---

## Làm Rõ Yêu Cầu (Clarifications)

### Phiên làm việc 2026-11-06

- Q: Hệ cơ sở dữ liệu nên áp dụng cơ chế xóa mềm (Soft Delete) hay xóa cứng (Hard Delete)? → A: Áp dụng cơ chế xóa mềm kết hợp (Hybrid Soft Delete): Thêm trường `deleted_at: Optional[datetime]` cho các thực thể chính (`users`, `events`, `photos`); các bảng phụ thuộc mang tính tạm thời trong sự kiện (`guest_sessions`, `photo_reactions`) tiếp tục dùng xóa cứng lan truyền (`ON DELETE CASCADE`).
- Q: Vòng đời và thời gian hết hạn của phiên khách tham gia (`guest_sessions`) nên được xác thực như thế nào? → A: Gắn liền trạng thái sự kiện (Event-bound Lifecycle): Phiên khách có hiệu lực tương tác khi và chỉ khi sự kiện cha ở trạng thái `active`; tự động vô hiệu hóa quyền nộp ảnh/tương tác khi sự kiện chuyển sang `locked` hoặc `archived` mà không cần cột `expires_at` cố định.
- Q: Bảng `photos` và `assets` có nên lưu trữ định danh tài nguyên `public_id` của Cloudinary thành cột riêng biệt không? → A: Lưu `public_id` (chuỗi ký tự `VARCHAR(255)`) thành một cột riêng biệt trên cả hai bảng `photos` và `assets` bên cạnh đường dẫn URL, đảm bảo việc gọi API xóa file trên Cloudinary khi kiểm duyệt/gỡ bỏ ảnh diễn ra chính xác và hỗ trợ tạo URL biến đổi ảnh động.
- Q: Hệ thống nên cấu hình tham số bộ nhớ đệm Prepared Statement (`statement_cache_size`) của driver `asyncpg` như thế nào để tương thích an toàn với CSDL đám mây? → A: Biến môi trường với mặc định an toàn: Định nghĩa biến `DB_PREPARED_STATEMENT_CACHE_SIZE: int = 0` trong `pydantic-settings` để vô hiệu hóa cache mặc định, ngăn chặn hoàn toàn lỗi xung đột với PgBouncer trên Neon/Supabase, đồng thời cho phép bật lại tùy chọn trên môi trường Docker cục bộ.
- Q: Quá trình thực thi migration của Alembic nên tách biệt qua lệnh CLI/Docker entrypoint hay tự động kích hoạt trong FastAPI lifespan? → A: Tách biệt qua CLI/Entrypoint (Strict CLI Execution): Toàn bộ thao tác migration được thực thi độc lập thông qua dòng lệnh `alembic upgrade head` hoặc trong script entrypoint của Docker trước khi khởi động server FastAPI, triệt tiêu hoàn toàn nguy cơ tranh chấp khóa (race condition / deadlock) khi triển khai nhiều tiến trình ASGI worker.

---

## Các Kịch Bản Người Dùng & Kiểm Thử (User Scenarios & Testing) *(Bắt buộc)*

### Kịch Bản 1 - Nền tảng Schema CSDL & Migration với Alembic (Độ ưu tiên: P1)

Là một lập trình viên Backend, tôi cần một lược đồ cơ sở dữ liệu quan hệ hoàn chỉnh trên PostgreSQL 16+ được quản lý phiên bản thông qua SQLAlchemy 2.0 Declarative Models và các tệp migration của Alembic, nhằm đảm bảo 8 thực thể cốt lõi của SnapBooth (`users`, `events`, `guest_sessions`, `photos`, `assets`, `photo_reactions`, `reports`, `audit_logs`) có tính toàn vẹn dữ liệu chặt chẽ, ràng buộc khóa ngoại chính xác và hệ thống chỉ mục (Index) tối ưu.

**Lý do ưu tiên**: Nếu không có lược đồ CSDL và công cụ migration, toàn bộ các API về sau (xác thực, tạo sự kiện, khách tải ảnh, AI gợi ý concept) đều không thể triển khai và lưu trữ dữ liệu.

**Kiểm thử độc lập**: Có thể kiểm thử độc lập toàn diện bằng cách chạy lệnh `alembic upgrade head` trên một cơ sở dữ liệu PostgreSQL sạch và xác nhận toàn bộ 8 bảng, các ràng buộc, chỉ mục GIN trên trường JSONB và khóa ngoại đều được khởi tạo thành công mà không có lỗi.

**Kịch bản nghiệm thu**:

1. **Cho trước** một cơ sở dữ liệu PostgreSQL trống, **Khi** thực thi script migration khởi đầu của Alembic, **Thì** toàn bộ 8 bảng cốt lõi cùng phần mở rộng `pgcrypto` (hỗ trợ `gen_random_uuid()`) được tạo lập thành công.
2. **Cho trước** hệ thống bảng đã được khởi tạo, **Khi** thực thi lệnh hạ cấp schema (`alembic downgrade base`), **Thì** tất cả các bảng và kiểu dữ liệu tùy chỉnh được gỡ bỏ sạch sẽ mà không để lại khóa treo hoặc xung đột phụ thuộc.

---

### Kịch Bản 2 - Quản lý Engine Bất Đồng Bộ & Vòng Đời Phiên Kết Nối (Độ ưu tiên: P1)

Là một API Route Handler trong FastAPI, tôi cần một dependency quản lý phiên làm việc bất đồng bộ (`get_db`) dựa trên SQLAlchemy 2.0 và driver `asyncpg` với cơ chế quản lý kết nối (Connection Pooling) mạnh mẽ, để các tác vụ đồng thời cao trong sự kiện trực tiếp (50+ khách cùng chụp, tải ảnh và xem Live Photo Wall) được xử lý mượt mà, không làm nghẽn Event Loop của máy chủ ASGI và không bị rò rỉ kết nối (connection leak).

**Lý do ưu tiên**: Các lệnh truy vấn blocking hoặc rò rỉ kết nối CSDL sẽ làm giảm độ phản hồi của sự kiện trực tiếp và gây tê liệt worker của FastAPI khi tải cao.

**Kiểm thử độc lập**: Có thể kiểm thử độc lập bằng cách gửi đồng thời nhiều yêu cầu bất đồng bộ đến một API endpoint sử dụng `Depends(get_db)` và kiểm tra rằng transaction tự động commit khi thành công, tự động rollback khi gặp ngoại lệ và hoàn trả kết nối an toàn về pool.

**Kịch bản nghiệm thu**:

1. **Cho trước** một request gửi đến FastAPI, **Khi** dependency `get_db` cung cấp một `AsyncSession`, **Thì** route thực thi truy vấn bất đồng bộ qua `await session.execute(...)` và phiên làm việc tự động đóng lại sau khi hoàn thành request.
2. **Cho trước** một route phát sinh ngoại lệ chưa xử lý giữa transaction, **Khi** context của session kết thúc, **Thì** toàn bộ các thay đổi chưa commit tự động rollback và kết nối được tái sử dụng an toàn trong pool.

---

### Kịch Bản 3 - Cấu hình Môi trường & Tiện ích Kiểm tra Kết nối (Độ ưu tiên: P2)

Là một kỹ sư DevOps hoặc lập trình viên, tôi cần thông tin cấu hình kết nối CSDL được tải và kiểm thực tự động qua `pydantic-settings` từ tệp `.env`, đi kèm một script kiểm tra kết nối độc lập và tệp cấu hình Docker Compose, giúp việc phát triển cục bộ và triển khai lên các nền tảng đám mây (Neon, Supabase, Railway) có thể kiểm tra trạng thái hoạt động trong vài giây.

**Lý do ưu tiên**: Ngăn chặn lỗi cấu hình lúc runtime, cung cấp phản hồi lập tức khi mất kết nối và tuân thủ nguyên tắc không lưu trữ bí mật (secrets) trong mã nguồn dự án.

**Kiểm thử độc lập**: Kiểm thử độc lập bằng cách chạy script `python scripts/check_db.py` đối với container PostgreSQL đang chạy, xác nhận script in ra độ trễ kết nối và phiên bản PostgreSQL khi thành công, hoặc thông báo lỗi rõ ràng nếu sai thông tin kết nối.

**Kịch bản nghiệm thu**:

1. **Cho trước** tệp cấu hình `.env` hợp lệ có biến `DATABASE_URL`, **Khi** ứng dụng khởi động, **Thì** `pydantic-settings` tự động chuẩn hóa URL sang định dạng async (`postgresql+asyncpg://`) và khởi tạo các thông số pool (`pool_size`, `max_overflow`, `pool_recycle`).
2. **Cho trước** một chuỗi kết nối sai hoặc máy chủ CSDL không thể tiếp cận, **Khi** chạy công cụ kiểm tra sức khỏe, **Thì** script kết thúc an toàn với mã lỗi khác 0 và thông báo dễ hiểu, tuyệt đối không làm lộ mật khẩu CSDL ra log.

---

### Kịch Bản 4 - Dữ liệu Mẫu Khởi tạo Môi trường Phát triển (Độ ưu tiên: P3)

Là một lập trình viên hoặc chuyên viên QA, tôi cần một script nạp dữ liệu mẫu (`seed_data.py`) để thêm sẵn tài khoản quản trị viên mặc định, tài khoản Host mẫu, một sự kiện thử nghiệm và một số tài nguyên đồ họa (sticker, khung ảnh, background) có gắn nhãn JSONB, để nhóm Frontend có thể kiểm thử ngay tính năng đăng nhập, quét QR và biên tập ảnh mà không cần nhập dữ liệu thủ công.

**Lý do ưu tiên**: Tăng tốc độ tích hợp liên nhóm, giúp lập trình viên Frontend xây dựng giao diện trước khi toàn bộ các API quản trị hoàn tất.

**Kiểm thử độc lập**: Kiểm thử độc lập bằng cách thực thi `python scripts/seed_data.py` trên CSDL đã migration và xác nhận tài khoản mẫu có thể đăng nhập được và tài nguyên mẫu có nhãn JSONB được đánh chỉ mục GIN đầy đủ.

**Kịch bản nghiệm thu**:

1. **Cho trước** một CSDL đã hoàn tất migration, **Khi** chạy script nạp dữ liệu mẫu, **Thì** các tài khoản mặc định (`admin@snapbooth.local`, `host@snapbooth.local`) với mật khẩu băm bảo mật (`bcrypt`) và các tài nguyên mẫu có gắn nhãn phân loại (`mood`, `occasion`, `style`) được thêm vào CSDL nếu chưa tồn tại.

---

### Các Trường Hợp Biên (Edge Cases)

- **Cạn kiệt Connection Pool trên nền tảng Serverless (Neon/Supabase):** Khi kết nối đến PostgreSQL đám mây thông qua PgBouncer ở chế độ transaction pooling, hệ thống cần cấu hình `prepared_statement_cache_size=0` cho `asyncpg` để tránh xung đột lỗi prepared statement.
- **Rớt mạng giữa chừng khi tải ảnh:** Nếu kết nối CSDL bị ngắt trong lúc khách đang nộp ảnh, transaction phải tự động rollback hoàn toàn, ngăn chặn tình trạng tạo ra bản ghi ảnh rác không có file tương ứng trên Cloudinary.
- **Trùng lặp mã sự kiện (event_code):** Ràng buộc duy nhất trên cột `events.event_code` (chuỗi 8 ký tự) phải được phối hợp với logic retry tự động sinh mã mới ở tầng ứng dụng nếu xảy ra va chạm ngẫu nhiên.
- **Truy vấn trên dữ liệu đã xóa mềm:** Khi một sự kiện hoặc ảnh bị xóa mềm (`deleted_at IS NOT NULL`), các câu truy vấn hiển thị album và Live Photo Wall phải tự động lọc bỏ (`WHERE deleted_at IS NULL`). Thao tác xóa cứng lan truyền chỉ áp dụng khi dọn dẹp hệ thống hoặc khi xóa các bảng tạm thời (`guest_sessions`, `photo_reactions`).
- **Tối ưu hóa tìm kiếm nhãn JSONB của AI Concept Advisor:** Các truy vấn lọc tài nguyên đồ họa theo nhãn cảm xúc/phong cách phải được định tuyến qua chỉ mục GIN (`USING gin (tags)`), đảm bảo tốc độ phản hồi dưới 10ms kể cả khi danh mục tài nguyên mở rộng lên hàng nghìn mục.

---

## Yêu Cầu Kỹ Thuật (Requirements) *(Bắt buộc)*

### Các Yêu Cầu Chức Năng

- **FR-001**: Hệ thống PHẢI thiết lập engine và session maker bất đồng bộ theo chuẩn SQLAlchemy 2.0 (`async_sessionmaker[AsyncSession]`) sử dụng driver `asyncpg`.
- **FR-002**: Hệ thống PHẢI cấu hình các tham số connection pooling (`pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle`, `pool_pre_ping=True`) và hỗ trợ truyền `prepared_statement_cache_size` qua `connect_args` của `asyncpg` nhằm đảm bảo tính ổn định trên cả Docker cục bộ lẫn dịch vụ CSDL đám mây (Neon, Supabase) chạy PgBouncer.
- **FR-003**: Hệ thống PHẢI nạp và kiểm thực các tham số kết nối từ `.env` bằng `pydantic-settings` (`SettingsConfigDict`), tự động chuẩn hóa tiền tố URL sang `postgresql+asyncpg://`, bao gồm các biến quản lý pool (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`) và biến `DB_PREPARED_STATEMENT_CACHE_SIZE: int = 0` (mặc định tắt cache cho môi trường serverless).
- **FR-004**: Hệ thống PHẢI định nghĩa bảng `users` hỗ trợ các vai trò `Host` và `Admin`, khóa chính UUID (`gen_random_uuid()`), email duy nhất, mật khẩu băm bảo mật (`passlib[bcrypt]`), dấu thời gian (`created_at`, `updated_at`) và cột `deleted_at: Optional[datetime]` phục vụ xóa mềm.
- **FR-005**: Hệ thống PHẢI định nghĩa bảng `events` bao gồm tiêu đề, mô tả, mã sự kiện 8 ký tự duy nhất (`event_code`), đường dẫn mã QR (`qr_code_url`), khóa ngoại liên kết tới `users.id`, cờ bật tắt kiểm duyệt (`is_moderated`), cấu hình đếm ngược (`countdown_sec`), danh sách bố cục cho phép (`allowed_layouts: JSONB`) và cột `deleted_at: Optional[datetime]`.
- **FR-006**: Hệ thống PHẢI định nghĩa bảng `photos` bao gồm khóa ngoại trỏ tới `events.id` và `guest_sessions.id`, mã định danh `public_id: VARCHAR(255)` trên Cloudinary, đường dẫn ảnh gốc và thumbnail, loại bố cục, metadata canvas (`JSONB`), trạng thái kiểm duyệt (`pending`, `approved`, `rejected`) và cột `deleted_at: Optional[datetime]`.
- **FR-007**: Hệ thống PHẢI định nghĩa bảng `assets` cho sticker, khung ảnh, filter và background với tên tài nguyên, mã định danh `public_id: VARCHAR(255)`, đường dẫn Cloudinary và trường `tags: JSONB` (chứa các nhãn `occasion`, `mood`, `style`, `color`) phục vụ chấm điểm gợi ý của AI Concept Advisor.
- **FR-008**: Hệ thống PHẢI thiết lập các chỉ mục CSDL cho các trường thường xuyên truy vấn: chỉ mục duy nhất cho `events.event_code`, chỉ mục kết hợp `photos(event_id, status, created_at DESC)`, chỉ mục cho `users.email` và chỉ mục GIN cho `assets.tags`.
- **FR-009**: Hệ thống PHẢI cấu hình môi trường migration Alembic (`alembic.ini` và `env.py`) hỗ trợ thực thi bất đồng bộ với `asyncpg` và tự động nhận diện models từ `app.models`, hoạt động độc lập thông qua giao diện dòng lệnh CLI (nghiêm cấm chạy migration tự động trong vòng đời khởi động của tiến trình API web).
- **FR-010**: Hệ thống PHẢI tạo script migration ban đầu của Alembic để khởi tạo toàn bộ 8 bảng, các ràng buộc toàn vẹn, chỉ mục và kích hoạt extension `pgcrypto`, có thể kiểm thử nâng cấp (`upgrade head`) và hạ cấp (`downgrade base`) một cách an toàn và độc lập.
- **FR-011**: Hệ thống PHẢI cung cấp dependency `get_db` cho FastAPI trả về một `AsyncSession` với cơ chế quản lý transaction tự động commit khi thành công và rollback khi gặp ngoại lệ.
- **FR-012**: Hệ thống PHẢI cung cấp script kiểm tra kết nối độc lập (`check_db.py`) và router kiểm tra sức khỏe hệ thống trả về độ trễ round-trip và phiên bản PostgreSQL.

---

### Các Thực Thể Chính (Key Entities)

- **Users**: Đại diện cho tài khoản người dùng đăng ký (Host, Admin). Lưu thông tin xác thực, hồ sơ, vai trò và trường `deleted_at` hỗ trợ xóa mềm.
- **Events**: Đại diện cho các sự kiện photobooth do Host tạo ra. Chứa mã tham gia duy nhất, thời gian bắt đầu/kết thúc, quy tắc kiểm duyệt, cấu hình bố cục và trường `deleted_at` hỗ trợ xóa mềm.
- **GuestSessions**: Đại diện cho phiên khách tham gia sự kiện qua việc quét mã QR. Được định danh bằng fingerprint thiết bị và session token tạm thời mà không cần đăng ký tài khoản. Tính hợp lệ của phiên gắn liền với trạng thái `active` của sự kiện cha; tự động bị xóa cứng lan truyền khi sự kiện bị xóa vật lý.
- **Photos**: Đại diện cho các dải ảnh chụp và biên tập được nộp vào sự kiện. Lưu mã định danh `public_id` và URL trên Cloudinary CDN, metadata các sticker/khung ảnh đã dán, trạng thái duyệt hiển thị lên Live Wall và trường `deleted_at` hỗ trợ xóa mềm. Tuân thủ tuyệt đối chính sách Zero-Binary Storage.
- **Assets**: Đại diện cho kho nhãn dán, khung ảnh và hình nền trang trí. Chứa mã `public_id`, URL Cloudinary và bộ nhãn JSONB được đánh chỉ mục GIN phục vụ thuật toán so khớp của AI Concept Advisor.
- **PhotoReactions**: Lưu trữ các lượt thả cảm xúc (tim, lửa, vỗ tay) của khách tham gia đối với ảnh trong album sự kiện. Tự động xóa cứng lan truyền theo ảnh.
- **Reports**: Lưu trữ các báo cáo vi phạm nội dung ảnh do khách hoặc Host gửi, phục vụ công tác kiểm duyệt.
- **AuditLogs**: Ghi lại các hành vi quản trị quan trọng (khóa tài khoản, gỡ ảnh, kết thúc sự kiện) kèm mốc thời gian và địa chỉ IP nhằm phục vụ bảo mật và hậu kiểm.

---

## Tiêu Chí Thành Công (Success Criteria) *(Bắt buộc)*

### Các Kết Quả Đo Lường Được

- **SC-001**: Lệnh migration khởi đầu của Alembic thực thi thành công từ đầu trên một CSDL PostgreSQL sạch trong thời gian dưới 5 giây không phát sinh lỗi.
- **SC-002**: Cơ chế Connection Pool bất đồng bộ xử lý được 100 truy vấn mô phỏng đồng thời thông qua `get_db` mà không bị timeout hoặc nghẽn kết nối.
- **SC-003**: Truy vấn lọc tài nguyên đồ họa dựa trên nhãn JSONB qua chỉ mục GIN trên `assets.tags` đạt thời gian phản hồi dưới 10ms đối với danh mục 1.000+ tài nguyên.
- **SC-004**: Endpoint kiểm tra sức khỏe CSDL phản hồi trạng thái `"healthy"` với độ trễ ping round-trip dưới 50ms trong môi trường Docker cục bộ.

---

## Giả Định & Giới Hạn Phạm Vi

- **Thực thi triệt để chính sách Không Lưu Trữ Nhị Phân (Zero-Binary Storage):** PostgreSQL chỉ lưu trữ siêu dữ liệu, kích thước và đường dẫn URL/public_id từ Cloudinary. Nghiêm cấm lưu file ảnh gốc (BLOB) trực tiếp trong CSDL.
- **Tách biệt với giao diện Frontend:** Việc xây dựng các thành phần giao diện người dùng (React/Vite) nằm ngoài phạm vi của tính năng nền tảng CSDL này, mặc dù cấu trúc dữ liệu phải đáp ứng hoàn toàn các hợp đồng API tương ứng.
- **Phiên bản PostgreSQL mục tiêu:** Phiên bản mục tiêu là PostgreSQL 16+ (hỗ trợ hàm `gen_random_uuid()` gốc, với extension `pgcrypto` làm phương án dự phòng cho PostgreSQL 15).
