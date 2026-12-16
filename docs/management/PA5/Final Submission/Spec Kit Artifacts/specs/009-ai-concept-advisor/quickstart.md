# Hướng Dẫn Kiểm Định Nhanh (Quickstart): Backend AI Concept Advisor

**Tính năng**: `009-ai-concept-advisor`  
**Tài liệu liên quan**: [spec.md](./spec.md) | [data-model.md](./data-model.md) | [ai-advisor-api.yaml](./contracts/ai-advisor-api.yaml)

---

## 1. Điều Kiện Tiên Quyết (Prerequisites)

1. PostgreSQL đang chạy qua Docker (`docker compose up -d postgres` tại thư mục gốc).
2. Môi trường ảo backend `src/backend/.venv` đã cài đủ `requirements.txt`.
3. Tệp `src/backend/.env` đã có:
   - `DATABASE_URL` trỏ đúng PostgreSQL.
   - `GROQ_API_KEY` hợp lệ (từ `console.groq.com`).
   - `GROQ_MODEL=qwen/qwen3.8-27b` (mặc định trong `app/core/config.py`).

---

## 2. Khởi Tạo Dữ Liệu Mẫu & Chạy Server

Chạy các lệnh sau từ thư mục `src/backend/`:

```powershell
# 1. Đảm bảo CSDL đã chạy migration mới nhất
.\.venv\Scripts\alembic.exe upgrade head

# 2. Nạp bộ tài nguyên mẫu chuẩn hóa (theme/mood/color + mẫu "Others" để kiểm định loại trừ)
.\.venv\Scripts\python.exe scripts\seed_data.py

# 3. Khởi động FastAPI dev server
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

Truy cập Swagger UI tại `http://localhost:8000/api/v1/docs` để xác nhận nhóm endpoint **`ai-advisor`** (`/api/v1/ai/recommend`, `/api/v1/ai/refine`, `/api/v1/ai/tags`) đã xuất hiện.

---

## 3. Kịch Bản Kiểm Định End-to-End

### Kịch bản 1: Gợi ý từ mô tả tiếng Việt (US1 + SC-001)
```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/v1/ai/recommend" `
  -ContentType "application/json" `
  -Body '{"prompt": "Tiệc kỷ yếu tốt nghiệp đại học vui vẻ trẻ trung", "limit": 10}' | ConvertTo-Json -Depth 6
```
**Kết quả kỳ vọng**:
- HTTP `200 OK`, `success: true`, thời gian phản hồi `< 1.5s`.
- `data.extracted_tags.theme` chứa `"graduation"`; `data.fallback_used` là `false`.
- `data.items` có tối thiểu 3 tài nguyên liên quan xếp đầu với `match_score > 0`, **0%** tài nguyên mang `"Others"`.

### Kịch bản 2: Tinh chỉnh theo thẻ không gọi lại AI (US3 + SC-004)
```powershell
Invoke-RestMethod -Method Get -Uri "http://localhost:8000/api/v1/ai/refine?theme=retro&asset_types=sticker&limit=10" | ConvertTo-Json -Depth 6
```
**Kết quả kỳ vọng**:
- HTTP `200 OK`, phản hồi `< 200ms`, không gọi ra Groq API.
- Chỉ trả về tài nguyên `type == "sticker"`, khớp nhãn `"retro"` và loại trừ 100% `"Others"`.

### Kịch bản 3: Kiểm tra dữ liệu đầu vào không hợp lệ (FR-002)
```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/v1/ai/recommend" `
  -ContentType "application/json" `
  -Body '{"prompt": "   "}'
```
**Kết quả kỳ vọng**:
- HTTP `422 Unprocessable Entity` theo định dạng lỗi thống nhất `{ "success": false, "data": null, "message": "..." }`.

### Kịch bản 4: Kiểm định tự động toàn bộ bộ Test (US1–US4, BR-09.1, Fallback)
```powershell
# Chạy riêng bộ test AI Concept Advisor (mock Groq để không tốn quota)
.\.venv\Scripts\pytest.exe tests\test_ai_advisor.py -v

# Chạy toàn bộ test suite để đảm bảo không ảnh hưởng tính năng 001–008
.\.venv\Scripts\pytest.exe -v
```
**Kết quả kỳ vọng**:
- 100% test cases vượt qua (bao gồm test loại trừ `"Others"`, test timeout/lỗi Groq kích hoạt fallback, test cache single-shot, test phân quyền tài nguyên riêng của Host/Event, và test hồi quy các module cũ).
