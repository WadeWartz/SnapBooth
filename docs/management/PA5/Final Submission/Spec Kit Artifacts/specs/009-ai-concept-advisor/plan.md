# Kế Hoạch Triển Khai (Implementation Plan): Backend AI Concept Advisor

**Branch**: `009-ai-concept-advisor` | **Date**: 2026-12-09 | **Spec**: [spec.md](./spec.md)

**Input**: Đặc tả tính năng tại `specs/009-ai-concept-advisor/spec.md`

---

## Summary

Triển khai phân hệ **Backend AI Concept Advisor (UC09)** cho nền tảng SnapBooth nhằm chuyển đổi mô tả sự kiện bằng ngôn ngữ tự nhiên (tiếng Việt & tiếng Anh) hoặc các chip chủ đề nhanh thành bộ tài nguyên đồ họa (`sticker`, `frame`, `filter`, `background`) được chấm điểm và xếp hạng phù hợp nhất.

Hướng tiếp cận kỹ thuật (từ [research.md](./research.md)):
1. **Single-Shot Intent Extraction qua Groq API**: Gọi 1 yêu cầu duy nhất bằng `httpx.AsyncClient` (`timeout=3.0s`, `response_format={"type": "json_object"}`) với model cấu hình được qua `GROQ_MODEL` (mặc định `qwen/qwen3.8-27b`, đo thực tế ~410ms) để trích xuất JSON có cấu trúc gồm 3 chiều `theme`, `mood`, `color` thuộc bộ từ vựng chuẩn (Controlled Vocabulary).
2. **In-Memory TTL Cache & Deterministic Fallback**: Cache ngắn hạn cho các prompt/chip phổ biến để giảm độ trễ và bảo vệ hạn mức; tự động fallback sang bộ tách từ khóa Việt–Anh và danh sách tiệc tùng phổ biến khi Groq quá hạn, lỗi hoặc chưa cấu hình.
3. **Rule-Based Scoring & 100% `"Others"` Exclusion**: Lọc tài nguyên đang hoạt động theo đúng phạm vi quyền sở hữu (toàn hệ thống + tài nguyên riêng của sự kiện/Host nếu có JWT hợp lệ), loại trừ tuyệt đối 100% tài nguyên gắn nhãn `"Others"` (`BR-09.1`), và chấm điểm theo trọng số `theme (+3) > mood (+2) > color (+1)`.
4. **Client-Side Tag Refinement (`BR-09.2`)**: Cung cấp endpoint tinh chỉnh trực tiếp theo thẻ (`GET /api/v1/ai/refine`) và danh mục từ vựng/chip nhanh (`GET /api/v1/ai/tags`) không gọi lại Groq API.
5. **Đồng bộ dữ liệu seed**: Cập nhật `scripts/seed_data.py` sang cấu trúc `theme / mood / color` chuẩn với đa dạng chủ đề sự kiện kèm tài nguyên `"Others"` mẫu để kiểm định.

---

## Technical Context

**Language/Version**: Python 3.13 (tương thích Python 3.10+ trong `.venv`)

**Primary Dependencies**: FastAPI `>=0.115.0`, SQLAlchemy 2.0 (Async), Pydantic v2 + `pydantic-settings`, `httpx >=0.27.0` (gọi Groq REST API bất đồng bộ), `python-jose` (xác thực optional Guest/Host JWT)

**Storage**: PostgreSQL 16 (production/local Docker, cột `assets.tags` kiểu `JSONB` với GIN index `idx_assets_tags_gin`); SQLite in-memory (`aiosqlite`) cho bộ test tự động (`pytest`). Không cần migration mới.

**Testing**: `pytest >=8.2.0` + `pytest-asyncio >=0.23.7` + `httpx.AsyncClient` (`ASGITransport`) với mock Groq API (không phụ thuộc mạng khi chạy CI).

**Target Platform**: Linux / Windows ASGI server (`uvicorn[standard]`)

**Project Type**: Backend Web Service (phân hệ FastAPI trong monorepo `src/backend/`)

**Performance Goals**:
- `POST /api/v1/ai/recommend`: `< 1.5s` cho $\ge 95\%$ prompt thông thường (`SC-001`; thực đo Groq `qwen/qwen3.8-27b` là ~410ms).
- `GET /api/v1/ai/refine` & `GET /api/v1/ai/tags`: `< 200ms` (`SC-004`, không gọi AI).
- Fallback khi Groq timeout/lỗi: hoàn tất trong `< 3.5s` (`SC-003`).

**Constraints**:
- Single-Shot extraction duy nhất cho mỗi yêu cầu mới, cấm multi-turn chat (`Principle 6`, `BR-09.2`).
- Loại trừ 100% tài nguyên `"Others"` và `is_active = False` ở mọi luồng kể cả fallback (`BR-09.1`).
- Không lưu file cục bộ (`Principle 2`), không commit khóa bí mật (`Principle 1`).
- Phải chạy tương thích 100% trên cả PostgreSQL (prod) và SQLite in-memory (`tests/conftest.py`).

**Scale/Scope**: 3 endpoint mới dưới `/api/v1/ai` (`/recommend`, `/refine`, `/tags`), 1 service nghiệp vụ (`ai_service.py`), 1 bộ schema Pydantic (`schemas/ai.py`), 1 dependency optional auth (`get_optional_actor`), cập nhật seed assets và 1 bộ test tích hợp đầy đủ (`tests/test_ai_advisor.py`).

---

## Constitution Check

*GATE: Đánh giá trước Phase 0 và tái kiểm định sau khi hoàn tất Phase 1 Design.*

| Nguyên tắc (Constitution) | Đánh giá Pre-Phase 0 | Đánh giá Post-Phase 1 | Ghi chú tuân thủ |
|---|:---:|:---:|---|
| **1. Security & Secrets Governance** | PASS | PASS | `GROQ_API_KEY` và `GROQ_MODEL` nạp qua `pydantic-settings` từ `.env` (đã nằm trong `.gitignore`), không hardcode secret. |
| **2. Zero Local File Storage** | PASS | PASS | Toàn bộ xử lý diễn ra trong RAM và DB metadata; không ghi tệp tạm xuống ổ đĩa. |
| **3. Frictionless Guest Experience** | PASS | PASS | Hỗ trợ Guest JWT lẫn truy cập không cần đăng nhập (trả tài nguyên hệ thống); không đòi hỏi tài khoản cho khách. |
| **6. Cost-Effective, Purposeful AI** | PASS (có giải trình model/client) | PASS | Thực thi nghiêm Single-Shot JSON extraction, không multi-turn chat; lọc/chấm điểm hoàn toàn ở backend + cache TTL cho chip nhanh. *(Xem Complexity Tracking về lý do cấu hình model mặc định `qwen/qwen3.8-27b` và dùng `httpx`)*. |
| **7. Specification-Driven Rigor** | PASS | PASS | Đầy đủ `spec.md` (16/16 checklist), `research.md`, `data-model.md`, `contracts/`, `quickstart.md`. |
| **4.1 Backend Coding Standards** | PASS | PASS | 100% `async def`/`await`, Pydantic schemas nghiêm ngặt cho mọi I/O, không bare `dict`, tuân thủ uniform envelope `{success, data, message}`, xử lý lỗi chuẩn hóa không rò rỉ stack trace. |

**Kết quả Gate**: **PASS** — Đủ điều kiện chuyển sang giai đoạn tạo tác vụ (`/speckit-tasks`) và triển khai.

---

## Project Structure

### Documentation (this feature)

```text
specs/009-ai-concept-advisor/
├── spec.md                              # Đặc tả tính năng (/speckit-specify)
├── checklists/
│   └── requirements.md                  # Checklist kiểm định chất lượng đặc tả
├── plan.md                              # File này (/speckit-plan)
├── research.md                          # Nghiên cứu & quyết định kỹ thuật (Phase 0)
├── data-model.md                        # Mô hình dữ liệu, bộ thẻ chuẩn & luồng xử lý (Phase 1)
├── quickstart.md                        # Hướng dẫn kiểm định E2E (Phase 1)
├── contracts/
│   ├── ai-advisor-api.yaml              # OpenAPI 3.1 contract cho /api/v1/ai/*
│   └── ai-advisor-schemas.json          # JSON Schema cho Request/Tags/Response
└── tasks.md                             # Sẽ được tạo bởi /speckit-tasks (Phase 2)
```

### Source Code (repository root)

```text
src/backend/
├── .env.example                         # [Cập nhật] Thêm GROQ_MODEL mặc định
├── app/
│   ├── core/
│   │   ├── config.py                    # [Cập nhật] Thêm GROQ_MODEL, GROQ_TIMEOUT_SECONDS
│   │   └── deps.py                      # [Cập nhật] Thêm get_optional_actor (hỗ trợ Guest/Host/Anonymous)
│   ├── schemas/
│   │   └── ai.py                        # [Mới] ConceptRecommendRequest, ExtractedConceptTags, RecommendedAssetItem, ConceptRecommendResponse, TaxonomyResponse
│   ├── services/
│   │   └── ai_service.py                # [Mới] Controlled taxonomy, TTL cache, Groq single-shot extractor, keyword fallback, scoring engine & "Others" guard
│   └── api/
│       └── v1/
│           ├── ai.py                    # [Mới] Router /ai (/recommend, /refine, /tags)
│           └── router.py                # [Cập nhật] Đăng ký ai.router vào api_v1_router
├── scripts/
│   └── seed_data.py                     # [Cập nhật] Chuẩn hóa tags (theme/mood/color) + bổ sung tài nguyên đa chủ đề & mẫu "Others"
└── tests/
    └── test_ai_advisor.py               # [Mới] Unit & Integration tests (US1–US4, BR-09.1, BR-09.2, Fallback, Scope Isolation)
```

**Structure Decision**: Tuân thủ hoàn toàn cấu trúc phân lớp hiện có của `src/backend/` (`core` $\rightarrow$ `schemas` $\rightarrow$ `services` $\rightarrow$ `api/v1` $\rightarrow$ `tests`). Không thêm dịch vụ hạ tầng mới, không sửa đổi cấu trúc bảng CSDL, giữ tương thích ngược 100% với các module `001`–`008` đã hoàn thiện (bao gồm `GET /api/v1/assets/ai-recommendations`).

---

## Complexity Tracking

| Độ lệch nhẹ so với Constitution | Lý do cần thiết | Phương án thay thế bị loại vì |
|---|---|---|
| Dùng `GROQ_MODEL` mặc định `qwen/qwen3.8-27b` (cấu hình được qua `.env`) thay vì hardcode tên `Llama 3` | Thực tế gọi Groq API bằng tài khoản dự án cho thấy `llama-3.1-8b-instant` trả về `404 model_not_found`; `qwen/qwen3.8-27b` khả dụng trên cùng Groq API, phản hồi ~410ms và hỗ trợ JSON + tiếng Việt chính xác nhất. | Hardcode `llama-3.1-8b-instant` sẽ khiến tính năng luôn lỗi 404 và rơi vào fallback; `openai/gpt-oss-20b` chậm >4s và lệch nghĩa tiếng Việt. |
| Dùng `httpx.AsyncClient` gọi Groq REST API thay vì cài thêm gói `groq` Python SDK | `httpx>=0.27.0` đã có sẵn trong `requirements.txt`, hỗ trợ `async/await` chuẩn xác, timeout chặt 3.0s và dễ mock trong `pytest` mà không cần thêm dependency mới. | Cài thêm `groq` SDK làm phình môi trường phụ thuộc trong khi tính năng chỉ cần đúng 1 lệnh `POST /openai/v1/chat/completions`. |
