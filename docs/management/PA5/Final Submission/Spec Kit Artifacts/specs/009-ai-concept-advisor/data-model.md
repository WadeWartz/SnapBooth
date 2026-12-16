# Mô Hình Dữ Liệu (Phase 1): Backend AI Concept Advisor

**Tính năng**: `009-ai-concept-advisor`  
**Ngày lập**: 2026-12-09  
**Tham chiếu**: [spec.md](./spec.md) | [research.md](./research.md)

---

## 1. Tổng Quan Tác Động Cơ Sở Dữ Liệu

Tính năng **Backend AI Concept Advisor** tái sử dụng hoàn toàn lược đồ cơ sở dữ liệu hiện có từ `001-setup-database` và `003-sticker-asset-management`. **Không cần tạo bảng mới hoặc migration thay đổi schema**, nhưng cần chuẩn hóa dữ liệu siêu dữ liệu (`assets.tags`) trong kịch bản seed dữ liệu (`scripts/seed_data.py`).

### Thực thể lưu trữ hiện có được sử dụng

#### 1.1 `Asset` (Bảng `assets` — `src/backend/app/models/asset.py`)
| Cột | Kiểu dữ liệu | Ràng buộc | Vai trò trong AI Concept Advisor |
|---|---|---|---|
| `id` | `UUID` | Primary Key | Định danh duy nhất tài nguyên trả về cho giao diện |
| `created_by` | `UUID` (nullable) | FK $\rightarrow$ `users.id` | Xác định chủ sở hữu tài nguyên riêng (`is_system = false`) để khoanh vùng hiển thị theo sự kiện/Host |
| `public_id` | `String(255)` | Not Null, Indexed | Mã định danh trên Cloudinary |
| `name` | `String(100)` | Not Null | Tên hiển thị của tài nguyên |
| `type` | `String(30)` | Check IN (`sticker`, `frame`, `filter`, `background`) | Bộ lọc tùy chọn `asset_types` khi gợi ý |
| `file_url` | `Text` | Not Null | Đường dẫn ảnh độ phân giải cao (dùng cho canvas) |
| `preview_url` | `Text` (nullable) | — | Đường dẫn ảnh thu nhỏ hiển thị trên khay sticker |
| `tags` | `JSONB` | Not Null, GIN Indexed (`idx_assets_tags_gin`) | Siêu dữ liệu 3 chiều `{theme, mood, color}` dùng để loại trừ `"Others"` và chấm điểm xếp hạng |
| `is_system` | `Boolean` | Not Null, Default `True` | Tài nguyên toàn hệ thống (hiển thị cho mọi sự kiện) vs tài nguyên riêng của Host |
| `is_active` | `Boolean` | Not Null, Indexed | Điều kiện bắt buộc `is_active = True` (loại trừ xóa mềm) |
| `created_at` | `DateTime(tz)` | Not Null | Tiêu chí phụ (tie-breaker) khi hai tài nguyên có cùng điểm số |

#### 1.2 `Event` (Bảng `events` — `src/backend/app/models/event.py`)
- Được truy vấn chỉ đọc (`SELECT host_id FROM events WHERE id = :event_id AND deleted_at IS NULL`) khi người dùng mang **Guest JWT Token** để mở rộng phạm vi tài nguyên hợp lệ gồm cả tài nguyên riêng của Host tổ chức sự kiện đó (`Asset.created_by == event.host_id`).

---

## 2. Cấu Trúc Bộ Từ Vựng Thẻ Chuẩn (Controlled Tag Taxonomy)

Mọi tài nguyên đủ điều kiện cho AI gợi ý tuân theo cấu trúc JSONB thống nhất của `AssetTags` (`src/backend/app/schemas/asset.py`):

```json
{
  "theme": ["graduation"],
  "mood": ["fun", "youth"],
  "color": ["bright", "gold"]
}
```

### Danh sách giá trị chuẩn (Canonical Tag Sets)
| Chiều thẻ | Danh sách giá trị hợp lệ (chữ thường) | Trọng số điểm | Quy tắc đặc biệt |
|---|---|:---:|---|
| `theme` | `wedding`, `graduation`, `birthday`, `party`, `retro`, `tet`, `corporate`, `romantic`, `travel` | **+3 / thẻ khớp** | Giá trị `"Others"` (không phân biệt hoa thường) là nhãn loại trừ tuyệt đối (`BR-09.1`). AI không bao giờ được phép sinh `"Others"` và bộ lọc luôn loại bỏ mọi asset có `theme` chứa `"Others"` hoặc `theme` rỗng. |
| `mood` | `fun`, `youth`, `vibrant`, `romantic`, `vintage`, `classic`, `elegant`, `cute`, `minimal`, `glam` | **+2 / thẻ khớp** | Tối đa 4 nhãn được trích xuất cho mỗi prompt. |
| `color` | `bright`, `pastel`, `warm`, `gold`, `white`, `pink`, `blue`, `neon`, `monochrome` | **+1 / thẻ khớp** | Tối đa 3 nhãn được trích xuất cho mỗi prompt. |

---

## 3. Các Đối Tượng Truyền Dữ Liệu (Pydantic Domain Models)

Định nghĩa tại `src/backend/app/schemas/ai.py`:

### 3.1 `ConceptRecommendRequest`
| Trường | Kiểu | Bắt buộc | Quy tắc kiểm định (Validation) |
|---|---|:---:|---|
| `prompt` | `str` | Có | Tự động `.strip()`; độ dài từ `1` đến `300` ký tự (từ chối rỗng/chỉ khoảng trắng $\rightarrow$ `422`) |
| `asset_types` | `Optional[List[AssetType]]` | Không | Mỗi phần tử thuộc `{"sticker", "frame", "filter", "background"}`; nếu bỏ trống thì xét toàn bộ loại tài nguyên |
| `limit` | `int` | Không | Mặc định `20`; giới hạn hợp lệ `1 <= limit <= 50` |

### 3.2 `ExtractedConceptTags`
| Trường | Kiểu | Mặc định | Quy tắc kiểm định |
|---|---|---:|---|
| `theme` | `List[str]` | `[]` | Chuẩn hóa chữ thường, loại bỏ trùng lặp, lọc chỉ giữ nhãn hợp lệ và **tuyệt đối loại bỏ `"others"`** |
| `mood` | `List[str]` | `[]` | Chuẩn hóa chữ thường, loại bỏ trùng lặp, lọc theo tập hợp lệ |
| `color` | `List[str]` | `[]` | Chuẩn hóa chữ thường, loại bỏ trùng lặp, lọc theo tập hợp lệ |

### 3.3 `RecommendedAssetItem` (kế thừa từ `AssetItemResponse`)
| Trường bổ sung | Kiểu | Mô tả |
|---|---|---|
| *(toàn bộ trường của `AssetItemResponse`)* | — | `id`, `name`, `type`, `file_url`, `preview_url`, `tags`, `is_system`, `is_active`, `created_by`, `created_at` |
| `match_score` | `int` | Tổng điểm tương thích ($\ge 0$) từ quy tắc `3*theme + 2*mood + 1*color` |
| `matched_tags` | `List[str]` | Danh sách các thẻ cụ thể đã khớp với yêu cầu để phục vụ hiển thị/debug |

### 3.4 `ConceptRecommendResponse`
| Trường | Kiểu | Mô tả |
|---|---|---|
| `prompt` | `str` | Chuỗi mô tả đã chuẩn hóa của người dùng |
| `extracted_tags` | `ExtractedConceptTags` | Bộ thẻ `theme / mood / color` trích xuất được (dùng để hiển thị chip lọc client-side không gọi lại AI) |
| `items` | `List[RecommendedAssetItem]` | Danh sách tài nguyên hợp lệ đã xếp hạng giảm dần theo `match_score` |
| `total` | `int` | Số lượng tài nguyên trả về (`len(items)`) |
| `fallback_used` | `bool` | `false` khi dùng kết quả trích xuất AI chuẩn; `true` khi kích hoạt dự phòng (Groq lỗi/timeout/thiếu key hoặc prompt không khớp nhãn nào) |
| `fallback_reason` | `Optional[str]` | Lý do ngắn gọn khi `fallback_used = true` (`"ai_timeout"`, `"ai_error"`, `"ai_unconfigured"`, `"no_direct_match"`), hoặc `null` |

---

## 4. Quy Trình Chuyển Trạng Thái & Xử Lý Dữ Liệu

```text
[Client Prompt]
      │
      ▼
(1) Validate ConceptRecommendRequest (1..300 chars, valid asset_types, 1..50 limit)
      │
      ▼
(2) Check In-Memory TTL Cache (normalized_prompt)
      ├── Cache HIT ────────────────────────────┐
      └── Cache MISS                            │
            │                                   │
            ▼                                   │
      (3) Single-Shot Groq Call (timeout 3.0s)  │
            ├── Success + Valid JSON ───────────┤ (Save to TTL Cache)
            └── Timeout / Error / Unconfigured  │
                  │                             │
                  ▼                             │
            (4) Local Keyword Extractor         │
                (fallback_used = True)          │
                  │                             │
                  ▼                             ▼
      (5) Query Eligible Assets from DB (is_active=True, scoped ownership, optional asset_types)
            │
            ▼
      (6) Hard Filter: Exclude 100% "Others" & Empty-Theme Assets (BR-09.1)
            │
            ▼
      (7) Deterministic Relevance Scoring (theme*3 + mood*2 + color*1)
            ├── Matches found (score > 0) ──► Sort by (-score, -created_at)
            └── Zero matches ───────────────► General Celebration Fallback (party / newest non-Others)
                                              (fallback_used = True, fallback_reason = "no_direct_match")
            │
            ▼
      (8) Return Uniform Success Envelope { success: true, data: ConceptRecommendResponse, message: ... }
```
