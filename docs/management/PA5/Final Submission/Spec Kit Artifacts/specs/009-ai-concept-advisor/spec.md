# Đặc Tả Tính Năng: Backend AI Concept Advisor (Trợ Lý Gợi Ý Phong Cách AI)

**Nhánh tính năng**: `009-ai-concept-advisor`

**Ngày tạo**: 2026-12-09

**Trạng thái**: Bản thảo (Draft)

**Đầu vào**: Yêu cầu người dùng: "thực hiện Backend AI Concept Advisor"

## Các Kịch Bản Người Dùng & Kiểm Thử (User Scenarios & Testing) *(Bắt buộc)*

### User Story 1 - Gợi Ý Phong Cách Từ Mô Tả Ngôn Ngữ Tự Nhiên (Độ ưu tiên: P1)

Là một Khách tham dự sự kiện hoặc Chủ sự kiện (Host) đang trang trí dải ảnh photostrip, tôi muốn nhập mô tả về sự kiện hoặc phong cách mong muốn bằng tiếng Việt hoặc tiếng Anh tự nhiên (hoặc chọn nhanh một chip chủ đề gợi ý) và nhận về danh sách nhãn dán (sticker), khung hình (frame), bộ lọc (filter) được xếp hạng phù hợp nhất để trang trí ảnh nhanh chóng mà không cần tự tìm kiếm thủ công qua toàn bộ thư viện.

**Vì sao độ ưu tiên P1**: Đây là giá trị cốt lõi của tính năng AI Concept Advisor (UC09). Việc đưa ra gợi ý thẩm mỹ đúng ngữ cảnh từ một câu mô tả ngắn giúp giải quyết triệt để tình trạng "bí ý tưởng thiết kế" của người dùng và tạo nên sản phẩm khả dụng tối thiểu (MVP).

**Kiểm thử độc lập**: Có thể kiểm thử độc lập bằng cách gửi một mô tả sự kiện bằng tiếng Việt và tiếng Anh tới chức năng gợi ý, sau đó xác nhận hệ thống trả về bộ thẻ thẩm mỹ có cấu trúc kèm danh sách tài nguyên trang trí đang hoạt động, phù hợp với mô tả và được sắp xếp theo độ tương thích.

**Các kịch bản nghiệm thu**:

1. **Given** thư viện đang có các tài nguyên đồ họa được gắn nhãn theo nhiều chủ đề sự kiện, cảm xúc và tông màu khác nhau, **When** người dùng gửi mô tả tiếng Việt như *"Tiệc kỷ yếu tốt nghiệp đại học vui vẻ trẻ trung"*, **Then** hệ thống trích xuất các thẻ thẩm mỹ phù hợp (ví dụ: chủ đề tốt nghiệp, cảm xúc vui vẻ/trẻ trung, màu sắc tươi sáng) và trả về danh sách tài nguyên khớp ngữ cảnh, ưu tiên hiển thị những tài nguyên khớp nhất lên đầu.
2. **Given** thư viện đang có các tài nguyên thuộc phong cách đám cưới và cổ điển, **When** người dùng gửi mô tả tiếng Anh như *"Outdoor vintage romantic wedding"*, **Then** hệ thống trích xuất các thẻ chủ đề, cảm xúc và màu sắc tương ứng rồi trả về bộ tài nguyên phù hợp với phong cách đó.
3. **Given** người dùng chọn một chip chủ đề nhanh (ví dụ: *"Birthday"* hoặc *"Retro 90s"*), **When** yêu cầu gợi ý theo chủ đề đó được gửi đi, **Then** hệ thống trả về danh sách tài nguyên khớp với chủ đề mà không yêu cầu người dùng phải nhập mô tả dài.
4. **Given** người dùng gửi mô tả rỗng, chỉ chứa khoảng trắng hoặc vượt quá độ dài cho phép, **When** hệ thống kiểm tra dữ liệu đầu vào, **Then** hệ thống từ chối yêu cầu kèm thông báo lỗi xác thực rõ ràng, dễ hiểu.

---

### User Story 2 - Loại Trừ Tuyệt Đối 100% Tài Nguyên Nhóm "Others" (Độ ưu tiên: P1)

Là chủ sở hữu nền tảng và người tham dự sự kiện, tôi muốn AI Concept Advisor loại trừ hoàn toàn mọi tài nguyên thuộc nhóm `"Others"` (và các tài nguyên đã bị tắt/xóa mềm) khỏi kết quả gợi ý để đảm bảo mọi nhãn dán, khung ảnh hay bộ lọc được đề xuất đều mang ý nghĩa ngữ cảnh rõ ràng và giữ vững độ tin cậy của trợ lý thông minh.

**Vì sao độ ưu tiên P1**: Các tài nguyên gắn nhãn `"Others"` thiếu thông tin ngữ cảnh thẩm mỹ. Nếu AI gợi ý ngẫu nhiên nhóm tài nguyên này sẽ làm giảm chất lượng tư vấn và vi phạm trực tiếp quy tắc nghiệp vụ cốt lõi `BR-09.1` đã thống nhất trên toàn hệ thống.

**Kiểm thử độc lập**: Có thể kiểm thử độc lập bằng cách nạp vào thư viện cả tài nguyên có chủ đề rõ ràng, tài nguyên gắn nhãn `theme: ["Others"]` và tài nguyên đã ngừng kích hoạt (`is_active = false`), sau đó gọi gợi ý với nhiều loại mô tả khác nhau và xác nhận không có bất kỳ tài nguyên `"Others"` hay tài nguyên đã tắt nào xuất hiện — kể cả trong luồng dự phòng (fallback).

**Các kịch bản nghiệm thu**:

1. **Given** kho tài nguyên chứa đồng thời các tài nguyên chủ đề tốt nghiệp và các tài nguyên gắn nhãn `"Others"`, **When** người dùng yêu cầu gợi ý cho tiệc tốt nghiệp, **Then** 100% tài nguyên trả về đều có nhãn chủ đề hợp lệ và tuyệt đối không có tài nguyên nào thuộc nhóm `"Others"`.
2. **Given** một tài nguyên đã bị tắt/xóa mềm dù vẫn mang nhãn chủ đề trùng khớp, **When** người dùng yêu cầu gợi ý cho chủ đề đó, **Then** tài nguyên đã tắt tuyệt đối không xuất hiện trong kết quả.
3. **Given** hệ thống rơi vào chế độ dự phòng (fallback) do mô tả lạ hoặc dịch vụ AI tạm thời không khả dụng, **When** hệ thống trả về danh sách tài nguyên phổ biến mặc định, **Then** mọi tài nguyên mang nhãn `"Others"` vẫn bị loại trừ 100%.

---

### User Story 3 - Trích Xuất Một Lần (Single-Shot) & Tinh Chỉnh Theo Thẻ Không Gọi Lại AI (Độ ưu tiên: P2)

Là một Khách tham dự đang tinh chỉnh phong cách ảnh, tôi muốn nhìn thấy các thẻ thẩm mỹ được suy luận từ mô tả của mình và có thể bấm chọn hoặc chuyển đổi từng thẻ trực tiếp mà không phải gọi lại dịch vụ AI, giúp thao tác lọc lại diễn ra tức thì và giữ chi phí vận hành ở mức gần như bằng 0.

**Vì sao độ ưu tiên P2**: Việc trả kèm danh sách thẻ đã trích xuất cùng kết quả gợi ý cho phép người dùng tương tác tinh chỉnh liên tục mà không phát sinh thêm lượt suy luận AI (`BR-09.2`), vừa tăng tốc độ phản hồi vừa tối ưu hạn mức sử dụng dịch vụ.

**Kiểm thử độc lập**: Có thể kiểm thử độc lập bằng cách gửi một mô tả sự kiện, xác nhận kết quả trả về bộ thẻ phân loại (`theme`, `mood`, `color`) chỉ sau đúng một lượt trích xuất AI, sau đó thực hiện lọc lại danh sách tài nguyên theo một thẻ cụ thể và xác nhận không phát sinh thêm lượt gọi AI nào.

**Các kịch bản nghiệm thu**:

1. **Given** người dùng gửi một mô tả sự kiện, **When** trợ lý tạo gợi ý, **Then** hệ thống chỉ thực hiện tối đa một lượt trích xuất ngữ nghĩa duy nhất và trả về bộ thẻ `theme`, `mood`, `color` kèm danh sách tài nguyên đã xếp hạng.
2. **Given** người dùng đã nhận được bộ thẻ trích xuất từ lượt gợi ý trước, **When** người dùng bấm lọc hoặc chuyển sang một thẻ cụ thể (ví dụ chuyển sang `"retro"`), **Then** hệ thống truy xuất trực tiếp các tài nguyên khớp thẻ từ thư viện mà không gọi lại dịch vụ AI.
3. **Given** một Chủ sự kiện (Host) đã tải lên nhãn dán riêng cho sự kiện của mình có gắn nhãn chủ đề hợp lệ, **When** khách thuộc sự kiện đó yêu cầu gợi ý theo chủ đề tương ứng, **Then** hệ thống có thể xét cả tài nguyên hệ thống và tài nguyên riêng hợp lệ của sự kiện đó, đồng thời tuyệt đối không để lộ tài nguyên riêng từ các sự kiện khác.

---

### User Story 4 - Cơ Chế Dự Phòng (Fallback) An Toàn & Không Để Trống Kết Quả (Độ ưu tiên: P2)

Là một Khách tham dự đang chụp ảnh tại sự kiện đông người, tôi muốn trợ lý tự động chuyển sang bộ tài nguyên dự phòng hợp lệ mỗi khi dịch vụ AI phản hồi chậm, gặp sự cố hoặc không tìm thấy thẻ khớp với mô tả lạ, để quá trình chỉnh sửa ảnh của tôi không bị gián đoạn hay gặp khay nhãn dán trống.

**Vì sao độ ưu tiên P2**: Sự kiện thực tế diễn ra theo thời gian thực trong điều kiện mạng không ổn định. Đảm bảo trình biên tập ảnh luôn có gợi ý hữu ích giúp bảo vệ trải nghiệm người dùng ngay cả khi dịch vụ bên ngoài gặp trục trặc.

**Kiểm thử độc lập**: Có thể kiểm thử độc lập bằng cách giả lập các tình huống dịch vụ AI vượt quá thời gian chờ, dịch vụ AI lỗi, phản hồi sai cấu trúc và mô tả vô nghĩa; xác nhận trong mọi trường hợp hệ thống vẫn trả về danh sách tài nguyên hợp lệ (không rỗng, không chứa `"Others"`) kèm cờ báo trạng thái dự phòng.

**Các kịch bản nghiệm thu**:

1. **Given** dịch vụ phân tích AI bên ngoài quá thời gian phản hồi (trên 3 giây) hoặc trả về lỗi, **When** người dùng yêu cầu gợi ý phong cách, **Then** hệ thống tự động kích hoạt chế độ dự phòng, trả về bộ tài nguyên phổ biến/đa dụng hợp lệ (loại trừ `"Others"`) và đánh dấu cờ báo đang dùng kết quả dự phòng.
2. **Given** người dùng nhập một mô tả quá dị biệt hoặc trừu tượng không khớp với bất kỳ nhãn nào trong kho, **When** hệ thống chấm điểm thư viện và không tìm thấy mục trùng khớp trực tiếp, **Then** hệ thống tự động trả về bộ tài nguyên tiệc tùng/đa dụng (loại trừ `"Others"`) thay vì trả về danh sách rỗng.
3. **Given** dịch vụ AI bên ngoài trả về chuỗi văn bản sai định dạng thay vì cấu trúc thẻ hợp lệ, **When** hệ thống phân tích kết quả, **Then** hệ thống xử lý lỗi an toàn mà không làm gián đoạn yêu cầu của người dùng và tự động chuyển sang khớp từ khóa hoặc danh sách phổ biến hợp lệ.

---

### Các Trường Hợp Biên (Edge Cases)

- **Mô tả pha trộn nhiều ngôn ngữ hoặc có lỗi chính tả**: Điều gì xảy ra khi người dùng trộn tiếng Việt và tiếng Anh (ví dụ: *"Đám cưới outdoor phong cách vintage nhẹ nhàng"*) hoặc viết tắt? Hệ thống phải chuẩn hóa các khái niệm trích xuất về đúng bộ từ vựng thẻ tiêu chuẩn của thư viện để việc đối chiếu vẫn đạt độ chính xác cao.
- **Người dùng cố tình nhập từ khóa liên quan đến "Others"**: Điều gì xảy ra nếu người dùng gõ `"other"` hoặc `"khác"`? Hệ thống tuyệt đối không được ánh xạ sang nhóm `"Others"` và luôn duy trì quy tắc loại trừ 100% tài nguyên `"Others"`.
- **Thư viện chỉ toàn tài nguyên gắn nhãn "Others"**: Điều gì xảy ra nếu môi trường triển khai chưa có tài nguyên hợp lệ nào ngoài nhóm `"Others"`? Hệ thống phải trả về danh sách trống một cách an toàn kèm thông báo trạng thái rõ ràng thay vì phát sinh lỗi hệ thống hoặc làm rò rỉ tài nguyên `"Others"`.
- **Lọc theo loại tài nguyên cụ thể**: Điều gì xảy ra khi màn hình gọi chỉ cần lấy nhãn dán (ví dụ trong tab Sticker) so với khi cần lấy cả bộ phong cách (nhãn dán, khung hình, bộ lọc)? Hệ thống cần hỗ trợ tùy chọn lọc theo loại tài nguyên trong khi vẫn giữ nguyên thứ tự xếp hạng phù hợp.
- **Lưu lượng tăng đột biến tại sự kiện đông người**: Điều gì xảy ra khi nhiều khách trong cùng một sự kiện liên tục gửi các mô tả trùng lặp hoặc bấm cùng một chip gợi ý nhanh (như *"Wedding"*, *"Birthday"*)? Các yêu cầu lặp lại cần phản hồi nhanh chóng, không gây nghẽn hay tiêu hao hạn mức dịch vụ AI không cần thiết.
- **Thiếu thông tin cấu hình dịch vụ AI**: Điều gì xảy ra ở môi trường cục bộ hoặc kiểm thử khi chưa thiết lập khóa truy cập dịch vụ AI? Hệ thống phải chuyển êm sang cơ chế đối chiếu từ khóa và gợi ý bộ tài nguyên phổ biến (loại trừ `"Others"`) thay vì báo lỗi không xử lý được.

## Yêu Cầu Hệ Thống (Requirements) *(Bắt buộc)*

### Các Yêu Cầu Chức Năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI tiếp nhận mô tả phong cách bằng ngôn ngữ tự nhiên (hỗ trợ cả tiếng Việt và tiếng Anh) kèm các bộ lọc tùy chọn theo loại tài nguyên (`sticker`, `frame`, `filter`, `background`) và giới hạn số lượng kết quả trả về.
- **FR-002**: Hệ thống PHẢI kiểm tra tính hợp lệ của yêu cầu đầu vào, từ chối mô tả rỗng, chỉ có khoảng trắng hoặc quá dài (tối đa 300 ký tự) cũng như giới hạn số lượng ngoài khoảng cho phép, kèm thông báo lỗi xác thực rõ ràng.
- **FR-003**: Hệ thống PHẢI thực hiện trích xuất ngữ nghĩa một lần (Single-Shot) cho mỗi yêu cầu gợi ý để suy ra bộ thẻ thẩm mỹ có cấu trúc gồm 3 chiều: `theme` (chủ đề), `mood` (cảm xúc) và `color` (tông màu), ánh xạ về bộ từ vựng chuẩn thống nhất với thư viện tài nguyên.
- **FR-004**: Hệ thống TUYỆT ĐỐI KHÔNG thực hiện hội thoại AI nhiều lượt (multi-turn chat); mỗi yêu cầu gợi ý phải được xử lý độc lập qua đúng một bước trích xuất, còn toàn bộ việc truy vấn thư viện, chấm điểm và xếp hạng do logic nghiệp vụ của ứng dụng đảm nhiệm.
- **FR-005**: Hệ thống PHẢI loại trừ tuyệt đối 100% các tài nguyên có `theme` chứa `"Others"` và toàn bộ tài nguyên đã ngừng hoạt động (`is_active = false`) khỏi mọi kết quả gợi ý AI và kết quả dự phòng.
- **FR-006**: Hệ thống PHẢI xếp hạng các tài nguyên hợp lệ bằng quy tắc chấm điểm độ tương thích xác định, ưu tiên cao nhất cho độ trùng khớp `theme`, tiếp theo là `mood`, và sau đó là `color`.
- **FR-007**: Hệ thống PHẢI trả về bộ thẻ đã trích xuất (`theme`, `mood`, `color`) cùng danh sách tài nguyên đã xếp hạng và cờ báo chế độ dự phòng (`fallback_used`) để phía giao diện có thể hiển thị các chip tinh chỉnh và thông báo trạng thái phù hợp.
- **FR-008**: Hệ thống PHẢI hỗ trợ truy vấn tinh chỉnh trực tiếp theo thẻ (`theme`, `mood`, `color` và loại tài nguyên tùy chọn, vẫn loại trừ `"Others"`) từ thư viện mà không kích hoạt lại dịch vụ phân tích AI.
- **FR-009**: Hệ thống PHẢI áp đặt giới hạn thời gian phản hồi tối đa 3 giây cho bước trích xuất AI bên ngoài và tự động chuyển sang cơ chế dự phòng (đối chiếu từ khóa và/hoặc trả về tài nguyên phổ biến không thuộc `"Others"`) khi dịch vụ AI quá hạn, gặp lỗi, chưa cấu hình hoặc trả kết quả không đọc được.
- **FR-010**: Hệ thống PHẢI đảm bảo các mô tả dị biệt không khớp trực tiếp thẻ nào vẫn nhận về một bộ tài nguyên tiệc tùng/đa dụng hữu ích (loại trừ `"Others"`) miễn là kho tài nguyên có ít nhất một tài nguyên hợp lệ.
- **FR-011**: Hệ thống PHẢI chuẩn hóa bộ tài nguyên dữ liệu mẫu ban đầu theo đúng cấu trúc siêu dữ liệu thống nhất `theme`, `mood`, `color` để tính năng gợi ý hoạt động đồng bộ ngay trên các môi trường mới khởi tạo.
- **FR-012**: Hệ thống PHẢI cho phép Khách tham dự và Chủ sự kiện sử dụng chức năng gợi ý phong cách mà không đòi hỏi quyền Quản trị viên, đồng thời kiểm soát phạm vi hiển thị để không làm lộ tài nguyên riêng của các Host/sự kiện không liên quan.

### Các Thực Thể Chính (Key Entities) *(nếu tính năng có liên quan dữ liệu)*

- **ConceptRequest (Yêu cầu gợi ý phong cách)**: Đại diện cho yêu cầu tư vấn phong cách từ người dùng. Thuộc tính chính: chuỗi mô tả tự nhiên `prompt`, danh sách lọc loại tài nguyên tùy chọn `asset_types`, ngữ cảnh sự kiện tùy chọn `event_id` (để xét tài nguyên riêng hợp lệ), và số lượng tối đa `limit`.
- **ExtractedConceptTags (Bộ thẻ ngữ cảnh trích xuất)**: Đại diện cho ý định thẩm mỹ đã được chuẩn hóa từ mô tả của người dùng. Thuộc tính chính: `theme` (danh sách nhãn chủ đề chuẩn), `mood` (danh sách nhãn cảm xúc chuẩn) và `color` (danh sách nhãn tông màu chuẩn).
- **Asset (Tài nguyên đồ họa)** *(thực thể miền có sẵn)*: Đại diện cho một tài nguyên trang trí (`sticker`, `frame`, `filter`, hoặc `background`) gồm tên hiển thị, đường dẫn phương tiện, siêu dữ liệu phân loại `tags` (`theme`, `mood`, `color`), trạng thái hoạt động và phạm vi sở hữu (`is_system`, `created_by`).
- **ConceptRecommendationResult (Kết quả gợi ý phong cách)**: Đại diện cho phản hồi hoàn chỉnh trả về cho người dùng. Thuộc tính chính: `extracted_tags`, danh sách `items` đã xếp hạng theo độ phù hợp, tổng số lượng `total`, cờ `fallback_used`, và thông điệp trạng thái `message`.

## Tiêu Chí Thành Công (Success Criteria) *(Bắt buộc)*

### Kết Quả Đo Lường Được (Measurable Outcomes)

- **SC-001**: Người dùng nhận được kết quả gợi ý phong cách phù hợp trong thời gian dưới 1,5 giây cho ít nhất 95% các mô tả tiếng Việt và tiếng Anh thông thường trong điều kiện vận hành bình thường.
- **SC-002**: 100% kết quả gợi ý (bao gồm luồng chính, luồng tinh chỉnh theo thẻ và luồng dự phòng) không chứa bất kỳ tài nguyên nào mang nhãn `"Others"` và không chứa tài nguyên đã tắt.
- **SC-003**: 100% các tình huống lỗi dịch vụ AI giả lập (quá hạn trên 3 giây, lỗi dịch vụ, kết quả sai cấu trúc, hoặc thiếu cấu hình) vẫn trả về phản hồi dự phòng thành công trong vòng dưới 3,5 giây với danh sách tài nguyên hợp lệ không rỗng (khi kho có tài nguyên hợp lệ).
- **SC-004**: 100% thao tác chuyển đổi/tinh chỉnh theo thẻ hoàn tất mà không phát sinh thêm lượt gọi phân tích AI nào, trả về danh sách tài nguyên cập nhật trong dưới 200 mili-giây.
- **SC-005**: Ít nhất 90% các kịch bản sự kiện phổ biến (đám cưới, kỷ yếu/tốt nghiệp, sinh nhật, retro/cổ điển, lễ Tết, tiệc tùng) nhận được tối thiểu 3 tài nguyên xếp đầu thực sự phù hợp ngữ cảnh từ bộ dữ liệu mẫu ngay ở lần thử đầu tiên.

## Các Giả Định (Assumptions)

- **Phạm vi triển khai (Chỉ Backend)**: Bản đặc tả này giới hạn trong năng lực xử lý phía máy chủ của AI Concept Advisor (UC09), bao gồm tiếp nhận mô tả, trích xuất ngữ cảnh, chấm điểm xếp hạng tài nguyên, đồng bộ siêu dữ liệu mẫu và cơ chế dự phòng. Phần giao diện người dùng (thanh nhập prompt, hiển thị chip, khay sticker) do phía Frontend phụ trách riêng.
- **Không tạo hình ảnh bằng AI sinh ảnh**: Tuân thủ nguyên tắc chung của dự án, AI Concept Advisor chỉ gợi ý các sticker, khung ảnh, bộ lọc và hình nền đã được biên tập sẵn trong thư viện; không bao gồm tạo ảnh mới hay chỉnh sửa ảnh bằng mô hình sinh ảnh.
- **Bộ từ vựng thẻ được kiểm soát**: Hệ thống duy trì một tập nhãn tiêu chuẩn xác định cho `theme`, `mood` và `color` để kết quả trích xuất ngôn ngữ tự nhiên ánh xạ ổn định với dữ liệu tài nguyên lưu trữ.
- **Kế thừa nền tảng thư viện tài nguyên có sẵn**: Tính năng xây dựng trực tiếp trên nền tảng quản lý nhãn dán & tài nguyên (`003-sticker-asset-management`) và tuân thủ nguyên trạng cơ chế bật/tắt (`is_active`) cũng như quy tắc loại trừ nhóm `"Others"`.
- **Truy cập thuận tiện cho Khách và Host**: Cả khách tham dự (không cần tài khoản đăng nhập) và chủ sự kiện đều có thể gọi trợ lý gợi ý ngay khi chỉnh sửa ảnh mà không tạo thêm rào cản đăng nhập.
