# Mô Hình Dữ Liệu (Data Model): Quản Lý Nhãn Dán & Tài Nguyên (Sticker & Asset Management)

**Tính năng**: `003-sticker-asset-management`  
**Ngày**: 2026-11-10  
**Trạng thái**: Hoàn thành (Approved)

---

## 1. Sơ Đồ Thực Thể Quan Hệ (Entity-Relationship Diagram)

Bảng `assets` đóng vai trò là kho lưu trữ trung tâm của các nhãn dán, khung ảnh và hình nền trang trí, liên kết chặt chẽ với bảng `users` (người tạo) và gián tiếp phục vụ cho việc tạo dựng các đối tượng `photos` trong sự kiện.

```mermaid
erDiagram
    USERS ||--o{ ASSETS : "tạo và quản lý (created_by)"
    ASSETS ||--o{ PHOTOS : "được nhúng vào canvas_metadata"

    USERS {
        uuid id PK
        string email
        string full_name
        string role "admin hoặc host"
        boolean is_active
    }

    ASSETS {
        uuid id PK "gen_random_uuid()"
        uuid created_by FK "Khóa ngoại trỏ tới users(id) ON DELETE SET NULL"
        string public_id "Mã định danh Cloudinary (INDEX)"
        string name "Tên nhãn dán / khung ảnh"
        string type "Phân loại: sticker, frame, filter, background (INDEX)"
        text file_url "Đường dẫn ảnh chất lượng cao trên CDN"
        text preview_url "Đường dẫn thumbnail 160x160 phục vụ UI Editor"
        jsonb tags "Siêu dữ liệu: theme, mood, color (GIN INDEX)"
        boolean is_system "True: toàn hệ thống, False: của riêng Host"
        boolean is_active "True: khả dụng, False: ẩn/xóa mềm (INDEX)"
        timestamp created_at "Mặc định NOW()"
    }

    PHOTOS {
        uuid id PK
        uuid event_id FK
        string public_id
        string image_url
        jsonb canvas_metadata "Lưu tọa độ, tỷ lệ và asset.id của các sticker đã dán"
    }
```

---

## 2. Chi Tiết Thực Thể `assets`

### 2.1 Bảng CSDL PostgreSQL `assets`

| Tên Cột | Kiểu Dữ Liệu | Ràng Buộc | Ý Nghĩa Nghiệp Vụ |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY, DEFAULT gen_random_uuid()` | Khóa chính duy nhất của tài nguyên |
| `created_by` | `UUID` | `NULLABLE, FOREIGN KEY -> users(id) ON DELETE SET NULL` | ID của Admin hoặc Host đã tải lên |
| `public_id` | `VARCHAR(255)` | `NOT NULL, INDEX` | Mã định danh Cloudinary (VD: `assets/stickers/hat_01`) |
| `name` | `VARCHAR(100)` | `NOT NULL` | Tên hiển thị của sticker/khung ảnh |
| `type` | `VARCHAR(30)` | `NOT NULL, CHECK (type IN ('sticker', 'frame', 'filter', 'background')), INDEX` | Phân loại đồ họa |
| `file_url` | `TEXT` | `NOT NULL` | Đường dẫn CDN phân giải cao |
| `preview_url` | `TEXT` | `NULLABLE` | Đường dẫn ảnh thu nhỏ tối ưu cho thanh công cụ di động |
| `tags` | `JSONB` | `NOT NULL, DEFAULT '{}'` | Siêu dữ liệu phân loại phục vụ tìm kiếm & AI |
| `is_system` | `BOOLEAN` | `NOT NULL, DEFAULT TRUE` | `true`: tài nguyên toàn cầu; `false`: của riêng Host |
| `is_active` | `BOOLEAN` | `NOT NULL, DEFAULT TRUE, INDEX` | Cờ xóa mềm (ẩn khỏi thanh công cụ khi `false`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT NOW()` | Thời điểm tạo |

---

## 3. Cấu Trúc Siêu Dữ Liệu `tags` (JSONB Specification)

Cột `tags` được thiết kế linh hoạt nhằm đáp ứng yêu cầu phân loại của con người và bóc tách dữ liệu của AI Concept Advisor.

### 3.1 JSON Schema Định Dạng `tags`

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "AssetTags",
  "type": "object",
  "properties": {
    "theme": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Chủ đề sự kiện, ví dụ: birthday, wedding, halloween, party, vintage, Others"
    },
    "mood": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Cảm xúc hoặc phong cách: fun, cute, elegant, energetic, romantic, spooky"
    },
    "color": {
      "type": "array",
      "items": { "type": "string" },
      "description": "Gam màu chủ đạo: pastel, neon, gold, monochrome, vibrant"
    }
  },
  "required": ["theme"]
}
```

### 3.2 Quy Tắc Gán Nhãn & Phân Đoạn "Others"

1. **Trường hợp tài nguyên có chủ đề rõ ràng**:
   ```json
   {
     "theme": ["birthday", "party"],
     "mood": ["fun", "vibrant"],
     "color": ["pastel", "pink"]
   }
   ```
2. **Trường hợp tài nguyên không thuộc chủ đề nào (Others Fallback)**:
   Nếu người dùng không chọn bất kỳ nhãn nào khi upload, hệ thống tự động lưu:
   ```json
   {
     "theme": ["Others"],
     "mood": [],
     "color": []
   }
   ```
3. **Quy tắc phân đoạn AI Advisor**:
   - Khi AI Advisor truy vấn danh mục đồ họa để gợi ý concept, hệ thống tự động lọc bỏ các bản ghi có chứa `theme: ["Others"]`.
   - Kết quả trả về cho AI chỉ bao gồm các bản ghi có thông tin ngữ cảnh rõ ràng.

---

## 4. Vòng Đời Trạng Thái (Lifecycle State Transitions)

```mermaid
stateDiagram-v2
    [*] --> Active : Tải lên thành công (Cloudinary + CSDL)
    
    state Active {
        [*] --> InUse : Hiển thị trên thanh công cụ Photo Editor
        InUse --> AIEligible : Có nhãn chủ đề cụ thể (AI đưa vào danh mục gợi ý)
        InUse --> AIOthers : Gắn nhãn 'Others' (AI tự động loại trừ)
    }

    Active --> Inactive : Host/Admin bấm Xóa (Soft Delete: is_active = false)
    Inactive --> [*] : Không hiển thị trên Editor mới; vẫn giữ ảnh trên CDN để ảnh cũ không lỗi
```
