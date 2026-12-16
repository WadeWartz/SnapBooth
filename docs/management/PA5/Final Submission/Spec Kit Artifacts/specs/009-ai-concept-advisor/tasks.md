# Tasks: Backend AI Concept Advisor (UC09)

**Input**: Các tài liệu thiết kế từ `/specs/009-ai-concept-advisor/`  
**Prerequisites**: `plan.md` (bắt buộc), `spec.md` (bắt buộc), `research.md`, `data-model.md`, `contracts/ai-advisor-api.yaml`, `contracts/ai-advisor-schemas.json`, `quickstart.md`

**Tests**: Có bao gồm các tác vụ kiểm thử tích hợp & đơn vị trong `src/backend/tests/test_ai_advisor.py` để xác minh độc lập từng User Story (mock Groq API để chạy nhanh trên SQLite in-memory mà không tốn hạn mức).

**Organization**: Các tác vụ được phân nhóm theo từng User Story theo thứ tự ưu tiên (P1 $\rightarrow$ P2) để có thể triển khai và kiểm thử độc lập từng phân đoạn giá trị.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Có thể thực hiện song song (khác tệp tin, không phụ thuộc tác vụ chưa hoàn thành)
- **[Story]**: Mã User Story tương ứng (`[US1]`, `[US2]`, `[US3]`, `[US4]`)
- Mọi tác vụ đều chỉ rõ đường dẫn tệp tin chính xác từ thư mục gốc repository

---

## Phase 1: Setup (Cấu Hình Môi Trường & Tham Số AI)

**Purpose**: Bổ sung cấu hình model và thời gian chờ cho Groq API vào lớp cấu hình ứng dụng và mẫu môi trường.

- [X] T001 Cập nhật lớp `Settings` trong `src/backend/app/core/config.py` bổ sung `GROQ_MODEL: str = "qwen/qwen3.8-27b"`, `GROQ_TIMEOUT_SECONDS: float = 3.0`, và `GROQ_API_BASE_URL: str = "https://api.groq.com/openai/v1"`
- [X] T002 [P] Cập nhật mẫu biến môi trường trong `src/backend/.env.example` bổ sung `GROQ_MODEL=qwen/qwen3.8-27b` và `GROQ_TIMEOUT_SECONDS=3.0` dưới mục `# AI Concept Advisor (Groq API)`

---

## Phase 2: Foundational (Hạ Tầng Dùng Chung — Bắt Buộc Trước Mọi User Story)

**Purpose**: Xây dựng Pydantic schemas, dependency xác thực tùy chọn, bộ từ vựng thẻ chuẩn và dữ liệu seed đồng nhất làm nền tảng cho tất cả User Stories.

**⚠️ CRITICAL**: Không bắt đầu triển khai bất kỳ User Story nào trước khi hoàn tất Phase 2.

- [X] T003 [P] Tạo các Pydantic schemas trong `src/backend/app/schemas/ai.py` khớp `contracts/ai-advisor-schemas.json` và `data-model.md`: `AssetType` (`"sticker" | "frame" | "filter" | "background"`), `ConceptRecommendRequest` (`prompt` strip tự động, `min_length=1`, `max_length=300`, `asset_types: Optional[List[AssetType]] = None`, `limit: int = Field(20, ge=1, le=50)`), `ExtractedConceptTags` (`theme`, `mood`, `color` chữ thường, bỏ trùng, tuyệt đối loại bỏ `"others"`), `RecommendedAssetItem` (kế thừa `AssetItemResponse` bổ sung `match_score: int >= 0` và `matched_tags: List[str]`), `ConceptRecommendResponse` (`prompt`, `extracted_tags`, `items`, `total`, `fallback_used`, `fallback_reason`), `QuickChipItem`, và `TaxonomyResponse`
- [X] T004 [P] Bổ sung dependency `get_optional_actor` trong `src/backend/app/core/deps.py` trả về `PhotoAlbumActor()` rỗng khi thiếu `Authorization` header, hoặc giải mã Guest JWT / Host / Admin JWT hợp lệ thành `PhotoAlbumActor(guest=..., user=...)` mà không chặn khách vãng lai
- [X] T005 [P] Chuẩn hóa dữ liệu mẫu trong `src/backend/scripts/seed_data.py` chuyển toàn bộ `assets.tags` sang cấu trúc 3 khóa `theme`, `mood`, `color`, bổ sung đủ tài nguyên đa dạng cho các chủ đề (`wedding`, `graduation`, `birthday`, `party`, `retro`, `tet`, `corporate`, `romantic`, `travel` — tối thiểu 3 tài nguyên cho mỗi chủ đề phổ biến) và thêm 2 tài nguyên gắn `theme: ["Others"]` (đảm bảo idempotent khi chạy lại nhiều lần)
- [X] T006 Khởi tạo nền tảng `src/backend/app/services/ai_service.py` định nghĩa các hằng số bộ từ vựng chuẩn (`CANONICAL_THEMES`, `CANONICAL_MOODS`, `CANONICAL_COLORS`, `QUICK_CHIPS`) và hàm chuẩn hóa thẻ `normalize_extracted_tags` (ép chữ thường, ánh xạ về tập hợp lệ, loại bỏ trùng lặp và loại trừ `"others"`)

**Checkpoint**: Hạ tầng dữ liệu, schema, optional auth và taxonomy đã sẵn sàng — có thể triển khai từng User Story độc lập.

---

## Phase 3: User Story 1 - Gợi Ý Phong Cách Từ Mô Tả Ngôn Ngữ Tự Nhiên (Priority: P1) 🎯 MVP

**Goal**: Cho phép khách tham dự và chủ sự kiện gửi mô tả tiếng Việt / tiếng Anh (hoặc chip chủ đề nhanh) để nhận bộ thẻ thẩm mỹ trích xuất một lần từ Groq cùng danh sách tài nguyên đồ họa được chấm điểm và xếp hạng phù hợp nhất.

**Independent Test**: Gửi request `POST /api/v1/ai/recommend` với mô tả tiếng Việt (*"Tiệc kỷ yếu tốt nghiệp đại học vui vẻ trẻ trung"*) và tiếng Anh (*"Outdoor vintage romantic wedding"*), xác nhận HTTP 200 trả về `extracted_tags` đúng ngữ cảnh và `items` xếp hạng giảm dần theo `match_score`; gửi prompt rỗng/quá 300 ký tự xác nhận HTTP 422.

### Implementation for User Story 1

- [X] T007 [US1] Triển khai hàm bất đồng bộ `extract_tags_with_groq(prompt: str)` trong `src/backend/app/services/ai_service.py` dùng `httpx.AsyncClient` gọi 1 lượt duy nhất tới `{GROQ_API_BASE_URL}/chat/completions` với model `settings.GROQ_MODEL`, `response_format={"type": "json_object"}`, `temperature=0.1`, `timeout=settings.GROQ_TIMEOUT_SECONDS`, System Prompt chứa đúng danh sách `CANONICAL_THEMES`, `CANONICAL_MOODS`, `CANONICAL_COLORS`
- [X] T008 [US1] Triển khai thuật toán chấm điểm xác định `score_and_rank_assets` (trọng số `theme: +3`, `mood: +2`, `color: +1`, sắp xếp theo `(-match_score, -created_at)`) và hàm điều phối `recommend_concepts` trong `src/backend/app/services/ai_service.py` hỗ trợ lọc tùy chọn `asset_types` và giới hạn `limit` (`1..50`)
- [X] T009 [US1] Tạo API router `src/backend/app/api/v1/ai.py` triển khai endpoint `POST /ai/recommend` (nhận `ConceptRecommendRequest`, trả `success_response` bọc `ConceptRecommendResponse`) và `GET /ai/tags` (trả `success_response` bọc `TaxonomyResponse`) theo đúng `contracts/ai-advisor-api.yaml`
- [X] T010 [US1] Đăng ký `ai.router` vào `api_v1_router` trong `src/backend/app/api/v1/router.py` dưới đường dẫn `/api/v1/ai` với tag `ai-advisor`
- [X] T011 [US1] Tạo bộ kiểm thử `src/backend/tests/test_ai_advisor.py` cho US1 (mock Groq API): kiểm tra mô tả tiếng Việt, tiếng Anh, quick chip, lọc `asset_types`, thứ tự xếp hạng `match_score` giảm dần, endpoint `GET /api/v1/ai/tags`, và kiểm định lỗi `422` với prompt rỗng / khoảng trắng / vượt 300 ký tự / `limit` ngoài khoảng `1..50`

**Checkpoint**: User Story 1 hoạt động độc lập hoàn chỉnh (MVP) — có thể demo và kiểm thử ngay luồng gợi ý phong cách AI cốt lõi.

---

## Phase 4: User Story 2 - Loại Trừ Tuyệt Đối 100% Tài Nguyên Nhóm "Others" (Priority: P1)

**Goal**: Đảm bảo 100% kết quả gợi ý AI, tinh chỉnh theo thẻ và dự phòng không bao giờ chứa tài nguyên mang nhãn `"Others"` hoặc tài nguyên đã ngừng hoạt động (`is_active = False`) theo đúng quy tắc `BR-09.1`.

**Independent Test**: Nạp tài nguyên hợp lệ, tài nguyên `theme: ["Others"]` (gồm các biến thể hoa thường `"others"`, `"OTHERS"`), tài nguyên `theme: []` và tài nguyên `is_active = False` vào DB kiểm thử; gọi `POST /api/v1/ai/recommend` (kể cả prompt chứa chữ `"other"` / `"khác"`) và xác nhận 0% tài nguyên bị cấm xuất hiện.

### Implementation for User Story 2

- [X] T012 [US2] Triển khai hàm bảo vệ cứng `is_eligible_for_ai(asset: Asset) -> bool` trong `src/backend/app/services/ai_service.py` loại bỏ tuyệt đối mọi bản ghi có `is_active is False`, `tags.theme` rỗng, hoặc chứa `"others"` (so sánh không phân biệt hoa thường), và áp dụng bắt buộc cho mọi nhánh truy vấn (AI chính, tinh chỉnh thẻ, và dự phòng)
- [X] T013 [US2] Rà soát và củng cố bộ lọc loại trừ `"Others"` không phân biệt hoa thường tại endpoint `GET /api/v1/assets/ai-recommendations` trong `src/backend/app/api/v1/assets.py` để đồng bộ quy tắc `BR-09.1` trên toàn backend mà vẫn giữ nguyên tương thích ngược với các test của `003-sticker-asset-management`
- [X] T014 [US2] Bổ sung các test case US2 (`BR-09.1`) trong `src/backend/tests/test_ai_advisor.py`: kiểm chứng loại trừ 100% `"Others"`/`"others"`/`theme: []`/`is_active = False`, prompt cố tình nhập `"khác"`/`"other"`, và trường hợp kho chỉ toàn tài nguyên `"Others"` trả danh sách rỗng an toàn

**Checkpoint**: Quy tắc nghiệp vụ `BR-09.1` được bảo chứng 100% ở mọi nhánh xử lý.

---

## Phase 5: User Story 3 - Trích Xuất Một Lần (Single-Shot) & Tinh Chỉnh Theo Thẻ Không Gọi Lại AI (Priority: P2)

**Goal**: Hỗ trợ tinh chỉnh danh sách tài nguyên trực tiếp theo các chip thẻ (`theme`, `mood`, `color`) với độ trễ `< 200ms` mà không gọi lại Groq API (`BR-09.2`), tối ưu cache cho các prompt/chip lặp lại, và cô lập quyền hiển thị tài nguyên riêng của từng sự kiện/Host (`FR-012`).

**Independent Test**: Gọi `POST /api/v1/ai/recommend` 2 lần với cùng prompt xác nhận Groq chỉ được gọi 1 lần; gọi `GET /api/v1/ai/refine?theme=retro&mood=vintage` xác nhận 0 lượt gọi Groq; kiểm tra Guest của Sự kiện A thấy được sticker riêng của Host A nhưng không thấy sticker riêng của Host B.

### Implementation for User Story 3

- [X] T015 [US3] Triển khai bộ nhớ đệm TTL trong RAM (`_PromptTagCache`: tối đa 256 mục, TTL 600 giây, hỗ trợ hàm `clear_prompt_cache()` cho kiểm thử) trong `src/backend/app/services/ai_service.py` để tái sử dụng kết quả trích xuất cho các chip nhanh và mô tả lặp lại
- [X] T016 [US3] Triển khai hàm `resolve_scoped_host_id(db, actor)` trong `src/backend/app/services/ai_service.py` ánh xạ `GuestPrincipal.event_id` sang `Event.host_id` (với `Event.deleted_at.is_(None)`), `User.id` cho Host/Admin, và `None` cho khách ẩn danh; áp dụng điều kiện lọc `Asset.is_system.is_(True) | (Asset.created_by == scoped_host_id)` cho mọi truy vấn tài nguyên AI
- [X] T017 [US3] Triển khai hàm `refine_by_tags` trong `src/backend/app/services/ai_service.py` và endpoint `GET /ai/refine` trong `src/backend/app/api/v1/ai.py` nhận query params `theme`, `mood`, `color`, `asset_types`, `limit` (`1..50`) để lọc & chấm điểm trực tiếp từ CSDL không gọi Groq API
- [X] T018 [US3] Bổ sung các test case US3 trong `src/backend/tests/test_ai_advisor.py`: xác nhận Single-Shot + cache hit (1 lượt gọi Groq cho 2 request trùng prompt), `GET /api/v1/ai/refine` với 0 lượt gọi Groq, và cô lập tài nguyên riêng giữa Guest sự kiện A, Host A, Host B và người dùng ẩn danh

**Checkpoint**: Tinh chỉnh thẻ tức thì không gọi lại AI, cache hoạt động ổn định và tài nguyên riêng của từng Host được bảo vệ tuyệt đối.

---

## Phase 6: User Story 4 - Cơ Chế Dự Phòng (Fallback) An Toàn & Không Để Trống Kết Quả (Priority: P2)

**Goal**: Đảm bảo hệ thống tự động chuyển sang chế độ dự phòng an toàn (`fallback_used = True`) khi Groq quá 3 giây, trả lỗi mạng/5xx, trả JSON hỏng, chưa cấu hình `GROQ_API_KEY`, hoặc prompt dị biệt không khớp thẻ nào — luôn trả về danh sách tài nguyên hợp lệ (không rỗng khi kho có dữ liệu và loại trừ 100% `"Others"`).

**Independent Test**: Giả lập lần lượt 5 kịch bản lỗi (Groq timeout, HTTP 500, JSON lỗi, `GROQ_API_KEY=None`, prompt vô nghĩa `"xyz12345"`); xác nhận cả 5 trường hợp đều trả HTTP 200 với `fallback_used=True`, đúng `fallback_reason`, danh sách tài nguyên không rỗng và không chứa `"Others"`.

### Implementation for User Story 4

- [X] T019 [US4] Triển khai bộ trích xuất từ khóa Việt–Anh xác định (`extract_tags_by_keywords`) và nhánh dự phòng tài nguyên tiệc tùng/phổ biến (`_select_fallback_assets` ưu tiên `theme` chứa `"party"` rồi mới nhất, luôn qua bộ lọc loại trừ `"Others"`) kèm thiết lập đầy đủ `fallback_used` và `fallback_reason` (`"ai_timeout"`, `"ai_error"`, `"ai_unconfigured"`, `"no_direct_match"`) trong `src/backend/app/services/ai_service.py`
- [X] T020 [US4] Bổ sung các test case US4 trong `src/backend/tests/test_ai_advisor.py` phủ đủ 5 kịch bản fallback (`httpx.TimeoutException` $\rightarrow$ `"ai_timeout"`, HTTP 500 / malformed JSON $\rightarrow$ `"ai_error"`, thiếu `GROQ_API_KEY` $\rightarrow$ `"ai_unconfigured"`, và prompt không khớp thẻ nào $\rightarrow$ `"no_direct_match"`), đồng thời xác nhận 0% tài nguyên `"Others"` trong mọi kết quả fallback

**Checkpoint**: Mọi luồng sự cố và trường hợp biên đều được xử lý êm ái, không làm gián đoạn trải nghiệm chỉnh sửa ảnh.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Kiểm chứng tổng thể end-to-end, xác minh tính idempotent của dữ liệu seed và đảm bảo không phát sinh lỗi hồi quy trên toàn dự án backend.

- [X] T021 Chạy `src/backend/scripts/seed_data.py` kiểm chứng tính idempotent (chạy 2 lần liên tiếp không trùng dữ liệu) và kiểm thử thực tế các kịch bản trong `specs/009-ai-concept-advisor/quickstart.md` (bao gồm 1 lượt gọi thật tới Groq API với `qwen/qwen3.8-27b` để xác nhận độ trễ `< 1.5s`)
- [X] T022 Chạy toàn bộ bộ kiểm thử tự động `.\.venv\Scripts\pytest.exe -v` từ `src/backend/` để xác nhận 100% test trong `tests/test_ai_advisor.py` và toàn bộ các test hiện có (`001`–`008`) đều vượt qua không lỗi

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: Không phụ thuộc — bắt đầu ngay.
- **Phase 2 (Foundational)**: Phụ thuộc Phase 1 — **CHẶN** toàn bộ User Stories (Phase 3–6).
- **Phase 3 (US1 - P1 MVP)**: Phụ thuộc Phase 2.
- **Phase 4 (US2 - P1)**: Phụ thuộc Phase 2 (tích hợp trực tiếp vào `ai_service.py` sau T008 để bảo vệ luồng chính và fallback).
- **Phase 5 (US3 - P2)**: Phụ thuộc Phase 3 & Phase 4 (mở rộng thêm cache, ownership scope và endpoint `/ai/refine`).
- **Phase 6 (US4 - P2)**: Phụ thuộc Phase 3 & Phase 4 (bọc lớp fallback xung quanh `extract_tags_with_groq` và scoring engine).
- **Phase 7 (Polish)**: Phụ thuộc hoàn tất Phase 3–6.

### Parallel Opportunities

- **Trong Phase 1**: `T002` (`.env.example`) có thể chạy song song với `T001` (`config.py`).
- **Trong Phase 2**: `T003` (`schemas/ai.py`), `T004` (`core/deps.py`), và `T005` (`scripts/seed_data.py`) tác động 3 tệp độc lập, có thể thực hiện song song cùng lúc trước `T006`.
- **Trong Phase 4**: `T013` (`api/v1/assets.py`) độc lập tệp với `T012` (`services/ai_service.py`), có thể làm song song.

```bash
# Ví dụ chạy song song trong Phase 2 (Foundational):
Task T003: "Tạo Pydantic schemas trong src/backend/app/schemas/ai.py"
Task T004: "Bổ sung get_optional_actor trong src/backend/app/core/deps.py"
Task T005: "Chuẩn hóa seed assets trong src/backend/scripts/seed_data.py"
```

---

## Implementation Strategy

### MVP First (Phase 1 + Phase 2 + Phase 3 + Phase 4)
1. Hoàn tất Setup (Phase 1) & Foundational (Phase 2).
2. Triển khai **US1 (P1)** — Single-Shot Groq recommendation + Scoring + Endpoints `/ai/recommend`, `/ai/tags`.
3. Triển khai **US2 (P1)** — Hàng rào loại trừ 100% `"Others"` (`BR-09.1`).
4. **Dừng kiểm định MVP**: Chạy `pytest tests/test_ai_advisor.py` xác nhận toàn bộ yêu cầu P1 đạt 100%.

### Incremental Delivery (Phase 5 + Phase 6 + Phase 7)
5. Bổ sung **US3 (P2)** — TTL Cache + `GET /ai/refine` không gọi lại AI (`BR-09.2`) + cô lập tài nguyên riêng Host/Event.
6. Bổ sung **US4 (P2)** — Keyword Fallback + General Celebration Fallback khi AI timeout/lỗi/mô tả lạ.
7. Chạy **Phase 7 (Polish)** — Seed thật, đo latency Groq thực tế (`< 1.5s`) và chạy full regression `pytest -v`.
