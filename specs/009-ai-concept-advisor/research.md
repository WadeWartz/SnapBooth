# Nghiên Cứu Kỹ Thuật (Phase 0): Backend AI Concept Advisor

**Tính năng**: `009-ai-concept-advisor`  
**Ngày lập**: 2026-12-09  
**Tham chiếu**: [spec.md](./spec.md) | [constitution.md](../../.specify/memory/constitution.md)

---

## 1. Lựa Chọn Model & Phương Thức Gọi Groq API

- **Decision**: Sử dụng `httpx.AsyncClient` (đã có sẵn trong `src/backend/requirements.txt`) gọi trực tiếp endpoint OpenAI-compatible của Groq (`POST https://api.groq.com/openai/v1/chat/completions`) với chế độ `response_format={"type": "json_object"}`, `temperature=0.1`, `timeout=3.0s`, và tên model đọc từ biến cấu hình `GROQ_MODEL` (mặc định: `qwen/qwen3.8-27b`).
- **Rationale**:
  - Kiểm thử trực tiếp trên tài khoản Groq của dự án ngày 2026-12-09 cho thấy `llama-3.1-8b-instant` trả về `404 model_not_found`. Trong các model hiện có trên Groq (`qwen/qwen3.8-27b`, `openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `allam-2-7b`), `qwen/qwen3.8-27b` đạt độ trễ **410 ms** (dễ dàng thỏa mãn `SC-001 < 1.5s`), hiểu cực tốt cả tiếng Việt và tiếng Anh, và trả về JSON sạch không kèm reasoning text thừa.
  - Tham số hóa `GROQ_MODEL` trong `app/core/config.py` giúp chuyển đổi model (sang Llama/Qwen khác khi Groq cập nhật danh mục) chỉ bằng 1 dòng trong `.env` mà không cần sửa mã nguồn.
  - Dùng `httpx.AsyncClient` gốc giúp tận dụng async event loop của FastAPI, dễ mock trong `pytest` và không tăng kích thước cài đặt thêm SDK ngoài.
- **Alternatives considered**:
  - `openai/gpt-oss-20b`: Bị loại vì đo thực tế mất `4,138 ms` (vượt ngưỡng timeout `3s` và mục tiêu `1.5s`) và trích xuất sai ngữ cảnh tiếng Việt.
  - Thư viện `groq` Python SDK: Không bắt buộc vì Groq hỗ trợ chuẩn REST OpenAI-compatible và `httpx` đã được cài sẵn cho hệ thống backend & test suite.

---

## 2. Bộ Từ Vựng Thẻ Chuẩn (Controlled Vocabulary) & Đồng Bộ Dữ Liệu Seed

- **Decision**: Chuẩn hóa 3 chiều siêu dữ liệu trong `assets.tags` là `theme`, `mood`, `color` khớp với `app/schemas/asset.py`, sử dụng tập nhãn chuẩn cố định (chữ thường tiếng Anh) đưa trực tiếp vào System Prompt của AI và bộ lọc chuẩn hóa đầu ra:
  - `theme` (9 giá trị hợp lệ): `wedding`, `graduation`, `birthday`, `party`, `retro`, `tet`, `corporate`, `romantic`, `travel` *(riêng `"Others"` bị cấm tuyệt đối trong output AI)*.
  - `mood` (10 giá trị hợp lệ): `fun`, `youth`, `vibrant`, `romantic`, `vintage`, `classic`, `elegant`, `cute`, `minimal`, `glam`.
  - `color` (9 giá trị hợp lệ): `bright`, `pastel`, `warm`, `gold`, `white`, `pink`, `blue`, `neon`, `monochrome`.
  - Cập nhật `src/backend/scripts/seed_data.py` để chuyển các tài nguyên mẫu cũ từ `occasion/style` sang `theme/mood/color` và bổ sung đủ bộ tài nguyên đa dạng cho các chủ đề sự kiện phổ biến (tối thiểu 3–4 tài nguyên mỗi chủ đề chính + 2 tài nguyên `theme: ["Others"]` để kiểm định `BR-09.1`).
- **Rationale**:
  - Hiện tại `scripts/seed_data.py` đang dùng khóa `occasion/style`, lệch với `app/schemas/asset.py` và `app/api/v1/assets.py` (dùng `theme/mood/color`). Nếu không đồng bộ, truy vấn theo `theme` sẽ trả rỗng trên DB seed.
  - Dùng Controlled Vocabulary ép AI chỉ chọn trong danh sách nhãn tồn tại thật trong DB, đảm bảo tỷ lệ khớp cao (`SC-005 >= 90%`) và hỗ trợ tốt tiếng Việt pha tiếng Anh.
- **Alternatives considered**:
  - Cho AI tự do sinh tag mở (free-form tags): Bị loại vì AI dễ sinh từ đồng nghĩa không khớp DB (ví dụ `"grad"` thay vì `"graduation"`, `"retro 90s"` thay vì `"retro"`), gây trượt kết quả.

---

## 3. Chiến Lược Truy Vấn CSDL, Tương Thích SQLite/PostgreSQL & Thuật Toán Chấm Điểm

- **Decision**:
  - **Bước lọc ở SQL**: Truy vấn bảng `assets` với điều kiện `Asset.is_active.is_(True)`, lọc phạm vi sở hữu (`Asset.is_system.is_(True)` hoặc `Asset.created_by == scoped_host_id` nếu actor có ngữ cảnh sự kiện/host), và lọc `Asset.type.in_(asset_types)` khi có yêu cầu.
  - **Bước lọc cứng `"Others"` & Chấm điểm ở tầng Service (Python)**:
    - Loại bỏ mọi bản ghi có `"others"` (so sánh không phân biệt hoa thường) trong `tags.theme` hoặc không có `theme` hợp lệ.
    - Chấm điểm xác định cho từng asset:
      - Mỗi nhãn khớp trong `theme`: **+3 điểm**
      - Mỗi nhãn khớp trong `mood`: **+2 điểm**
      - Mỗi nhãn khớp trong `color`: **+1 điểm**
    - Sắp xếp theo `(-score, -is_custom_match, -created_at)` và giới hạn `limit`.
    - Nếu không có asset nào đạt `score > 0` (prompt quá lạ): tự động trả về tập asset tiệc tùng/phổ biến (`theme` chứa `party` hoặc mới nhất, vẫn loại trừ `"Others"`) và bật cờ `fallback_used = True` (hoặc thông báo rõ).
- **Rationale**:
  - Bộ test tự động (`tests/conftest.py`) chạy trên SQLite in-memory (`sqlite+aiosqlite:///:memory:`), trong khi production chạy PostgreSQL 16 (có GIN index `idx_assets_tags_gin`). Việc dùng toán tử JSONB đặc thù PostgreSQL trực tiếp trong scoring query dễ gây lỗi cú pháp trên SQLite; trong khi lọc `is_active`, `type`, ownership bằng SQL kết hợp loại trừ `"Others"` và scoring trên tập ứng viên hợp lệ đảm bảo **chạy giống hệt 100% trên cả PostgreSQL và SQLite**, tốc độ thực thi $< 5\text{ms}$ cho vài trăm đến vài nghìn asset.
- **Alternatives considered**:
  - Viết raw SQL PostgreSQL với `jsonb_array_elements_text` để tính điểm trong DB: Bị loại vì phá vỡ hoàn toàn khả năng chạy unit/integration test nhanh trên SQLite in-memory trong `conftest.py`.

---

## 4. Cơ Chế Cache Ngắn Hạn (In-Memory Prompt Cache) & Fallback Từ Khóa

- **Decision**:
  - **In-Memory TTL Cache (LRU nhẹ)**: Lưu cache ánh xạ `normalized_prompt -> ExtractedConceptTags` trong bộ nhớ RAM (TTL 10 phút, tối đa 256 mục) cho các prompt phổ biến và quick chips (ví dụ `"#Graduation"`, `"Wedding"`, `"Birthday"`, `"Retro 90s"`).
  - **Deterministic Keyword Fallback**: Duy trì từ điển ánh xạ từ khóa Việt–Anh (ví dụ `"kỷ yếu", "tốt nghiệp", "graduation"` $\rightarrow$ `theme: ["graduation"]`; `"cưới", "wedding", "cô dâu"` $\rightarrow$ `theme: ["wedding"]`; `"sinh nhật", "birthday"` $\rightarrow$ `theme: ["birthday"]`; `"tết", "lì xì", "xuân"` $\rightarrow$ `theme: ["tet"]`; `"retro", "cổ điển", "vintage", "90s"` $\rightarrow$ `theme: ["retro"]`...).
  - Khi Groq timeout (`> 3s`), lỗi mạng/5xx, trả JSON lỗi, hoặc `GROQ_API_KEY` chưa được thiết lập: service lập tức chạy bộ trích xuất từ khóa cục bộ; nếu từ khóa không khớp gì, trả về bộ tài nguyên tiệc tùng/phổ biến (loại trừ 100% `"Others"`) và trả `fallback_used = True`.
- **Rationale**:
  - Thỏa mãn đồng thời `SC-003` (100% tình huống lỗi AI vẫn phản hồi trong $< 3.5\text{s}$ với tài nguyên hợp lệ), edge case lưu lượng đột biến tại sự kiện đông người (nhiều khách bấm cùng chip không tốn thêm quota Groq), và đảm bảo hệ thống chạy tốt cả khi chưa cài key.
- **Alternatives considered**:
  - Dùng Redis cho cache: Bị loại vì dự án hiện không vận hành Redis container (chỉ có FastAPI + PostgreSQL), thêm Redis vi phạm tính đơn giản và không cần thiết cho 256 chuỗi prompt nhỏ.

---

## 5. Phân Quyền & Tách Biệt Tài Nguyên Riêng Sự Kiện

- **Decision**: Tạo dependency `get_optional_actor` trong `app/core/deps.py` trả về `PhotoAlbumActor(guest=..., user=...)` (hoặc rỗng nếu không gửi `Authorization` header):
  - **Không có token**: Chỉ truy vấn `Asset.is_system.is_(True)`.
  - **Có Guest Token**: Truy xuất `Event.host_id` từ `guest.event_id` trong token $\rightarrow$ cho phép `is_system = True` HOẶC `created_by == event.host_id`.
  - **Có Host/Admin Token**: Cho phép `is_system = True` HOẶC `created_by == user.id`.
  - Nếu client gửi thêm `event_id` trong request nhưng không có quyền với `event_id` đó, hệ thống bỏ qua quyền truy cập tài nguyên riêng của event lạ (chỉ dùng phạm vi hợp lệ của actor) để đảm bảo không rò rỉ tài nguyên riêng tư (`FR-012`).
- **Rationale**: Giữ nguyên trải nghiệm không ma sát cho khách (`Principle 3`), đồng thời bảo vệ nghiêm ngặt quyền riêng tư tài nguyên custom của từng Host (`User Story 3`, `FR-012`).
