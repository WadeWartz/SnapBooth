# Đặc Tả Tính Năng: Quản Lý Nhãn Dán & Tài Nguyên Đồ Họa (Sticker & Asset Management)

**Nhánh tính năng**: `003-sticker-asset-management`  
**Ngày tạo**: 2026-11-10  
**Trạng thái**: Bản thảo (Draft)  
**Đầu vào**: Yêu cầu người dùng: "3.7. Sticker & Asset Management: This group manages the library of stickers, frames, and filters available in the editor. Users can browse categorized assets or upload their own personal stickers. The system tags these assets with metadata (theme, mood, color) which serves as the foundational data for the AI feature. Note: If the uploaded stickers or any assets don't belong to a specific tag, users can tag them as 'Others'. However, AI advisors won't be able to recommend stickers or assets within this segment due to the lack of contextual meaning."

---

## Các Kịch Bản Người Dùng & Kiểm Thử (User Scenarios & Testing) *(Bắt buộc)*

### User Story 1 - Duyệt và Lựa chọn Tài nguyên Đồ họa trong Trình Biên Tập Ảnh (Độ ưu tiên: P1) 🎯 MVP

Là một Khách tham gia hoặc Host đang sử dụng trình biên tập ảnh (Photo Editor), tôi muốn duyệt qua danh mục các nhãn dán (stickers), khung hình (frames) và bộ lọc (filters) được phân loại trực quan theo chủ đề (theme, mood, color) để nhanh chóng tìm thấy và dán các tài nguyên trang trí phù hợp lên dải ảnh của mình.

**Vì sao độ ưu tiên P1**: Đây là giá trị trải nghiệm cốt lõi của ứng dụng Photobooth. Nếu không có thư viện tài nguyên được phân loại sẵn, tính năng chỉnh sửa ảnh và cá nhân hóa trải nghiệm khách chụp sẽ không thể hoạt động.

**Kiểm thử độc lập**: Có thể kiểm thử độc lập bằng cách gọi API lấy danh mục tài nguyên theo loại (`sticker`, `frame`), hiển thị danh sách dạng lưới trên giao diện Editor, và xác nhận người dùng có thể chọn dán tài nguyên lên canvas thành công.

**Các kịch bản nghiệm thu**:
1. **Given** người dùng đang ở màn hình Photo Editor, **When** người dùng mở bảng công cụ nhãn dán (Sticker Drawer), **Then** hệ thống hiển thị danh sách các nhãn dán hệ thống được nhóm theo thẻ chủ đề (ví dụ: Sinh nhật, Tiệc tùng, Lãng mạn, Khác).
2. **Given** danh sách tài nguyên đang hiển thị, **When** người dùng chọn một danh mục cụ thể (ví dụ: "Tiệc tùng"), **Then** danh sách lập tức lọc và chỉ hiển thị các nhãn dán có chứa nhãn chủ đề đó trong vòng dưới 1 giây.
3. **Given** các tài nguyên không thuộc bất kỳ nhóm chủ đề cụ thể nào, **When** người dùng bấm vào tab "Khác (Others)", **Then** hệ thống hiển thị đầy đủ các tài nguyên mang nhãn "Others" để người dùng chọn thủ công.

---

### User Story 2 - Quản Trị Viên & Host Tải Lên Tài Nguyên Mới và Gắn Nhãn Siêu Dữ Liệu (Độ ưu tiên: P1) 🎯 MVP

Là một Quản trị viên (Admin) hoặc Chủ sự kiện (Host), tôi muốn tải lên các tệp đồ họa mới (sticker trong suốt, khung hình) từ máy tính và gắn các thẻ siêu dữ liệu (metadata tags) như chủ đề (`theme`), cảm xúc (`mood`) và tông màu (`color`) để làm giàu thư viện tài nguyên và cung cấp dữ liệu nền tảng cho trợ lý AI.

**Vì sao độ ưu tiên P1**: Đảm bảo hệ thống có cơ chế liên tục cập nhật kho đồ họa mà không cần can thiệp trực tiếp vào mã nguồn hay cơ sở dữ liệu vật lý.

**Kiểm thử độc lập**: Có thể kiểm thử độc lập bằng cách gửi yêu cầu tải lên một tệp hình ảnh kèm bộ nhãn metadata, xác nhận tệp được lưu trữ trên dịch vụ lưu trữ đám mây và bản ghi siêu dữ liệu được lưu vào cơ sở dữ liệu với đường dẫn URL và mã định danh hợp lệ.

**Các kịch bản nghiệm thu**:
1. **Given** Admin/Host chọn một tệp hình ảnh hợp lệ (PNG trong suốt, dung lượng $\le 5\text{MB}$) và nhập các thẻ metadata (`theme: ["birthday"], mood: ["fun"], color: ["pastel"]`), **When** gửi yêu cầu tải lên, **Then** hệ thống lưu trữ tệp lên đám mây, lưu bản ghi vào CSDL và trả về thông tin tài nguyên thành công.
2. **Given** Admin/Host tải lên một sticker nhưng không chọn bất kỳ chủ đề cụ thể nào, **When** bấm lưu tài nguyên, **Then** hệ thống tự động gán nhãn `theme: ["Others"]` và ghi nhận thành công.
3. **Given** tệp tải lên không đúng định dạng (ví dụ tệp văn bản hoặc ảnh vượt quá kích thước cho phép), **When** người dùng cố gắng tải lên, **Then** hệ thống từ chối tệp với thông báo lỗi rõ ràng và không lưu rác vào bộ nhớ đám mây.

---

### User Story 3 - Cung Cấp Nguồn Dữ Liệu và Phân Đoạn Loại Trừ Cho AI Concept Advisor (Độ ưu tiên: P2)

Là Trợ lý Gợi ý Khái niệm AI (AI Concept Advisor), tôi muốn truy vấn danh mục tài nguyên đồ họa dựa trên các thẻ ngữ cảnh (theme, mood, color) của sự kiện, đồng thời tự động bỏ qua toàn bộ phân đoạn tài nguyên gắn nhãn "Others" để đảm bảo các đề xuất đưa ra cho người dùng luôn chính xác và có ý nghĩa ngữ cảnh cao nhất.

**Vì sao độ ưu tiên P2**: Nhãn "Others" thiếu tính định danh ngữ cảnh, nếu AI gợi ý ngẫu nhiên các nhãn dán trong nhóm này sẽ làm giảm độ tin cậy và chất lượng tư vấn của tính năng thông minh.

**Kiểm thử độc lập**: Có thể kiểm thử độc lập bằng cách gọi endpoint truy vấn gợi ý của AI với một ngữ cảnh cụ thể (ví dụ: chủ đề "tiệc cưới"), xác nhận danh sách trả về chứa các tài nguyên khớp với nhãn yêu cầu và tuyệt đối không chứa bất kỳ tài nguyên nào thuộc nhóm "Others".

**Các kịch bản nghiệm thu**:
1. **Given** kho tài nguyên chứa cả nhãn dán có chủ đề rõ ràng và nhãn dán thuộc nhóm "Others", **When** AI Advisor yêu cầu danh sách tài nguyên phù hợp cho chủ đề "sinh nhật", **Then** hệ thống trả về các tài nguyên có nhãn "birthday" và loại trừ 100% các tài nguyên có gắn nhãn "Others".
2. **Given** một sự kiện có phong cách chủ đạo là "vintage" và "classic", **When** hệ thống tìm kiếm tài nguyên nền tảng cho AI, **Then** kết quả trả về được sắp xếp theo độ trùng khớp của các thẻ `theme`, `mood`, `color` với độ trễ phản hồi dưới 50ms.

---

### User Story 4 - Tải Lên Nhãn Dán Cá Nhân Cho Sự Kiện (Độ ưu tiên: P2)

Là một Chủ sự kiện (Host), tôi muốn tải lên các nhãn dán đặc thù của riêng sự kiện mình (ví dụ logo công ty, hình ảnh biếm họa của cô dâu chú rể) để khách tham gia sự kiện có thể sử dụng riêng trong phòng chụp của sự kiện đó mà không bị lộ sang các sự kiện khác trên toàn hệ thống.

**Vì sao độ ưu tiên P2**: Tăng tính cá nhân hóa và tính độc quyền cho từng sự kiện Photobooth, đặc biệt là các sự kiện doanh nghiệp hoặc tiệc cưới riêng tư.

**Kiểm thử độc lập**: Đăng nhập tài khoản Host A, tải lên 1 sticker cá nhân gắn với sự kiện A. Xác nhận khách tại sự kiện A nhìn thấy sticker này, trong khi khách tại sự kiện B của Host B hoàn toàn không nhìn thấy.

**Các kịch bản nghiệm thu**:
1. **Given** Host đang quản lý sự kiện của mình, **When** Host tải lên một sticker và chọn phạm vi sự kiện, **Then** sticker đó được đánh dấu là tài nguyên riêng biệt (`is_system = false`) và liên kết với tài khoản của Host.
2. **Given** Khách tham gia truy cập Photo Editor của sự kiện, **When** mở danh mục nhãn dán, **Then** giao diện hiển thị kết hợp cả nhãn dán dùng chung toàn hệ thống (`is_system = true`) và các nhãn dán riêng của sự kiện đó.

---

### Các Trường Hợp Biên (Edge Cases)

- **Ảnh không có kênh trong suốt (Alpha Channel)**: Nếu người dùng tải lên ảnh JPG có nền trắng thay vì PNG trong suốt làm sticker, nhãn dán dán lên ảnh sẽ bị lộ khối vuông nền trắng. Hệ thống cần khuyến cáo định dạng PNG/SVG/WebP trong suốt trên giao diện và hiển thị bản xem trước trực quan.
- **Kích thước hình ảnh quá lớn**: Nếu người dùng tải lên ảnh có độ phân giải siêu cao (ví dụ $4000 \times 4000\text{px}$), việc tải và xử lý trên Fabric.js canvas sẽ làm đơ trình duyệt điện thoại. Hệ thống cần tự động tối ưu hóa kích thước hiển thị và nén thumbnail xem trước nhẹ nhàng.
- **Mất kết nối tới dịch vụ lưu trữ đám mây**: Khi dịch vụ Cloudinary gặp sự cố hoặc timeout, hệ thống phải đảm bảo không tạo bản ghi mồ côi trong cơ sở dữ liệu và thông báo lỗi thân thiện để người dùng thử lại.
- **Xóa tài nguyên đã được dán vào ảnh cũ**: Khi một sticker hoặc frame bị xóa, hệ thống phải áp dụng xóa mềm (ẩn khỏi thư viện) để các ảnh cũ đã xuất bản trong album sự kiện không bị lỗi hiển thị hoặc mất liên kết đồ họa.
- **Tất cả tài nguyên đều gắn nhãn "Others"**: Khi một kho sự kiện chỉ toàn nhãn dán "Others", AI Advisor cần nhận biết và phản hồi thông báo phù hợp thay vì báo lỗi hệ thống.

---

## Yêu Cầu Kỹ Thuật (Requirements) *(Bắt buộc)*

### Các Yêu Cầu Chức Năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI hỗ trợ 4 phân loại tài nguyên đồ họa chuẩn: nhãn dán (`sticker`), khung ảnh (`frame`), bộ lọc màu (`filter`), và hình nền (`background`).
- **FR-002**: Hệ thống PHẢI tiếp nhận tệp hình ảnh tài nguyên từ người dùng thông qua cơ chế xử lý tải lên đa phần (`multipart/form-data`) và kiểm tra hợp lệ về định dạng tệp (PNG, SVG, WebP) cùng giới hạn kích thước tối đa (mặc định $5\text{MB}$).
- **FR-003**: Hệ thống PHẢI tuân thủ tuyệt đối Chính sách Không Lưu Trữ File Cục Bộ (Zero Local File Storage): tải trực tiếp tệp lên dịch vụ lưu trữ đám mây và chỉ lưu trữ đường dẫn bảo mật (`file_url`), đường dẫn ảnh thu nhỏ (`preview_url`), và mã định danh đám mây (`public_id`) vào cơ sở dữ liệu.
- **FR-004**: Hệ thống PHẢI lưu trữ siêu dữ liệu phân loại (`tags`) dưới định dạng cấu trúc JSON linh hoạt, bao gồm các chiều: `theme` (mảng chuỗi), `mood` (mảng chuỗi), và `color` (mảng chuỗi).
- **FR-005**: Hệ thống PHẢI hỗ trợ chỉ định nhãn `"Others"` cho các tài nguyên không thuộc bất kỳ nhóm chủ đề cụ thể nào; nếu người dùng không chọn bất kỳ thẻ nào khi tải lên, hệ thống PHẢI tự động gán giá trị mặc định là `theme: ["Others"]`.
- **FR-006**: Hệ thống PHẢI cung cấp cơ chế phân quyền tài nguyên rõ ràng:
  - Tài nguyên hệ thống (`is_system = true`): Chỉ Quản trị viên (Admin) mới có quyền tạo, sửa, xóa; hiển thị cho tất cả sự kiện trong hệ thống.
  - Tài nguyên cá nhân (`is_system = false`): Do Host tạo ra, gắn với mã định danh người tạo (`created_by`), chỉ hiển thị cho các sự kiện thuộc quyền sở hữu của Host đó.
- **FR-007**: Hệ thống PHẢI cung cấp giao diện lập trình (API) cho phép trình biên tập ảnh (Photo Editor) truy vấn danh mục tài nguyên có phân trang, lọc theo loại tài nguyên (`type`), và lọc theo danh mục thẻ (bao gồm cả phân nhóm "Others").
- **FR-008**: Hệ thống PHẢI cung cấp endpoint truy vấn chuyên dụng phục vụ tính năng AI Concept Advisor; endpoint này PHẢI tự động lọc bỏ (loại trừ 100%) các tài nguyên có gắn thẻ `"Others"` trước khi thực hiện chấm điểm và gợi ý.
- **FR-009**: Hệ thống PHẢI hỗ trợ thao tác xóa mềm hoặc ẩn tài nguyên (`is_active = false`) để ngăn chặn việc hiển thị trên trình biên tập mới mà vẫn bảo toàn tính toàn vẹn hình ảnh cho các sản phẩm ảnh đã tạo trước đó.
- **FR-010**: Hệ thống PHẢI giới hạn quyền tải lên tài nguyên đồ họa chỉ dành riêng cho tài khoản Quản trị viên (Admin) và Chủ sự kiện (Host) thông qua bảng điều khiển quản lý; Khách tham gia sự kiện (Guest) chỉ được phép chọn và sử dụng các tài nguyên sẵn có trong phòng chụp, không được cấp quyền tải trực tiếp tệp từ giao diện Photo Editor nhằm đảm bảo an toàn nội dung và tối ưu hiệu năng.
- **FR-011**: Tài nguyên đồ họa do Host tải lên PHẢI được tự động kích hoạt sử dụng ngay lập tức (`is_active = true`) trong phạm vi sự kiện của Host đó mà không cần chờ Admin phê duyệt trước, giúp Host chuẩn bị sự kiện tức thì và tự chịu trách nhiệm về nội dung tài nguyên của mình.

---

### Các Thực Thể Chính (Key Entities)

- **Asset (Tài nguyên đồ họa)**: Đại diện cho một sticker, khung ảnh hoặc hình nền trong hệ thống.
  - `id`: Mã định danh duy nhất (UUID).
  - `name`: Tên mô tả của tài nguyên (ví dụ: "Nón sinh nhật rực rỡ").
  - `type`: Phân loại (`sticker`, `frame`, `filter`, `background`).
  - `file_url`: Đường dẫn tải ảnh độ phân giải cao phục vụ xuất ảnh in/ghép dải.
  - `preview_url`: Đường dẫn tải ảnh thu nhỏ nhẹ phục vụ hiển thị mượt mà trên thanh công cụ di động.
  - `public_id`: Mã định danh tệp trên bộ nhớ đám mây để quản lý vòng đời (xóa, biến đổi kích thước).
  - `tags`: Đối tượng JSON chứa siêu dữ liệu phân loại (`theme`, `mood`, `color`, `category`).
  - `is_system`: Cờ đánh dấu tài nguyên dùng chung toàn cầu của hệ thống (`true`) hay tài nguyên cá nhân (`false`).
  - `created_by`: Khóa ngoại liên kết tới tài khoản người tạo (Admin hoặc Host).
  - `is_active`: Trạng thái khả dụng phục vụ bật/tắt hoặc xóa mềm.
  - `created_at`: Dấu thời gian khởi tạo.

- **AssetTagMetadata (Cấu trúc siêu dữ liệu nhãn)**:
  - `theme`: Danh sách các chủ đề (ví dụ: `["birthday", "party", "Others"]`).
  - `mood`: Danh sách các cảm xúc tương ứng (ví dụ: `["fun", "cute", "energetic"]`).
  - `color`: Danh sách các gam màu chủ đạo (ví dụ: `["pastel", "neon", "monochrome"]`).

---

## Tiêu Chí Thành Công (Success Criteria) *(Bắt buộc)*

### Các Kết Quả Đo Lường Được (Measurable Outcomes)

- **SC-001**: Thời gian tải lên một tài nguyên đồ họa mới (bao gồm truyền tệp, tối ưu đám mây và lưu CSDL) hoàn tất trong thời gian dưới **3 giây** đối với tệp ảnh dung lượng dưới 5MB trên kết nối mạng băng thông tiêu chuẩn.
- **SC-002**: Người dùng trên trình biên tập ảnh có thể tải và hiển thị danh mục 50 nhãn dán đầu tiên trong thời gian dưới **800 mili-giây** nhờ cơ chế ảnh thu nhỏ (`preview_url`).
- **SC-003**: 100% các truy vấn gợi ý tự động của AI Concept Advisor tuyệt đối không chứa bất kỳ tài nguyên nào được đánh dấu nhãn `"Others"`.
- **SC-004**: Tỷ lệ người dùng tìm kiếm và chọn được nhãn dán mong muốn theo chủ đề trong vòng dưới 3 lần chạm (clicks/taps) trên giao diện Photo Editor đạt trên **85%**.
- **SC-005**: Thư viện tài nguyên xử lý mượt mà và trả kết quả chính xác khi quy mô danh mục mở rộng lên đến hơn **5.000 tài nguyên** với độ trễ truy vấn CSDL dưới **20 mili-giây** nhờ cơ chế chỉ mục chuyên dụng.

---

## Các Giả Định & Giới Hạn Phạm Vi (Assumptions)

- **Giả định về hạ tầng lưu trữ**: Dịch vụ Cloudinary đã được đăng ký và cung cấp các khóa API hợp lệ trong cấu hình môi trường hệ thống.
- **Giả định về định dạng đồ họa**: Nhãn dán sticker chủ yếu ở định dạng PNG với kênh trong suốt (Alpha transparency); khung ảnh (frames) được thiết kế theo tỷ lệ kích thước chuẩn của các bố cục Photobooth (`1x4`, `2x2`, `polaroid`).
- **Giới hạn phạm vi**: Tính năng này không bao gồm trình thiết kế đồ họa trực tuyến chuyên sâu (như Canva); người dùng tự chuẩn bị tệp hình ảnh đồ họa đã cắt nền sẵn trước khi tải lên.
- **Quy tắc phân đoạn AI**: Tính năng AI Concept Advisor chỉ khai thác các nhãn có ý nghĩa ngữ cảnh rõ ràng; việc gán nhãn "Others" được coi là vùng dữ liệu mở dành riêng cho việc lựa chọn thủ công của con người.
