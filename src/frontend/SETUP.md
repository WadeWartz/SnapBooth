# SnapBooth Frontend

Frontend React 19 / Vite 6 / TypeScript / Tailwind CSS 4 của SnapBooth, hỗ trợ đầy đủ luồng Guest Photobooth, Photo Editor (Fabric.js 6), AI Concept Advisor, Event Album, Live Wall, Host Dashboard và Admin Portal.

## Cấu trúc

Các module chính trong `src/features/`:
- `features/landing`: Landing page giới thiệu sản phẩm.
- `features/auth`: Đăng ký, đăng nhập (Email/Password & Google OAuth 2.0), quên/đặt lại mật khẩu, hồ sơ cá nhân & đổi mật khẩu.
- `features/join`: Khách quét QR hoặc nhập mã sự kiện, đặt & đổi nickname mà không cần tài khoản.
- `features/camera`: Live camera preview, đếm ngược `3s/5s/10s`, gương lật, chụp lại, trang xuất ảnh.
- `features/studio`: Chọn bố cục (`single`, `2x2`, `1x4`, `polaroid`), chọn khung, Fabric.js Canvas Editor (sticker, chữ, filter) và thanh **AI Concept Advisor**.
- `features/album`: Album ảnh Masonry, Lightbox, chia sẻ liên kết/QR, tải ảnh, báo cáo vi phạm & gỡ ảnh.
- `features/events`: Host Dashboard, tạo/cấu hình sự kiện, mã QR lời mời, tải album ZIP và bàn duyệt ảnh Host.
- `features/assets`: Kho tài nguyên Sticker & Frame (xem, upload, gắn tag, xóa).
- `features/wall`: Màn hình trình chiếu Live Photo Wall toàn màn hình.
- `features/admin`: Cổng quản trị Admin (tổng quan, sự kiện đang chạy, quản lý Host, kiểm duyệt ảnh, xử lý báo cáo).

## Cài đặt và chạy

Chạy các lệnh sau trong `src/frontend/`:

```bash
npm install
npm run dev
```

Kiểm tra TypeScript và production build:

```bash
npm run build
```

## Routes chính

- `/` — Landing page.
- `/register`, `/login`, `/forgot-password`, `/reset-password` — Xác thực Host/Admin (hỗ trợ Google OAuth 2.0).
- `/profile` — Cập nhật hồ sơ và đổi mật khẩu (yêu cầu đăng nhập).
- `/join`, `/join/:code` — Khách nhập mã hoặc vào từ liên kết/QR mời.
- `/e/:code` — Phòng sự kiện (Camera Studio + Photo Editor + AI Advisor).
- `/e/:code/album` — Album ảnh công khai của sự kiện.
- `/e/:code/export/:photoId` — Trang xem & tải ảnh vừa xuất.
- `/wall/:code` — Live Photo Wall trình chiếu trực tiếp.
- `/dashboard` — Dashboard Host (yêu cầu đăng nhập).
- `/dashboard/events/:eventId` — Cài đặt, trạng thái, QR mời, album ZIP và bàn duyệt ảnh của sự kiện.
- `/dashboard/assets` — Kho quản lý Sticker & Frame.
- `/admin/:section?` — Cổng quản trị Admin (`hosts`, `photos`, `reports`).

QR và nút sao chép liên kết dùng cùng địa chỉ frontend đang mở. Khi thử bằng điện thoại trong cùng mạng Wi-Fi, chạy `npm run dev -- --host` và mở Dashboard bằng địa chỉ LAN của máy tính. Khi triển khai có thể đặt `VITE_PUBLIC_APP_URL` thành địa chỉ HTTPS công khai của frontend và đặt `FRONTEND_URL` ở backend cùng địa chỉ đó.

## Ảnh landing

Bỏ vào `public/landing/`: `p1.jpg` … `p4.jpg` (ảnh chụp) và `c1.jpg` … `c4.jpg` (4 dịp sử dụng). Thiếu ảnh thì ô ảnh hiện nền hồng.

## Kết nối backend & Biến môi trường

Dev server proxy `/api` đến `http://localhost:8000` (tất cả API dùng prefix `/api/v1`). Đổi target trong `vite.config.ts` nếu backend dùng cổng khác, hoặc cấu hình trong `src/frontend/.env`:

- `VITE_API_URL`: Địa chỉ API backend khi deploy (mặc định `/api/v1`).
- `VITE_PUBLIC_APP_URL`: Địa chỉ công khai dùng cho mã QR và liên kết chia sẻ.
- `VITE_GOOGLE_CLIENT_ID`: Google OAuth 2.0 Client ID (khớp với `GOOGLE_CLIENT_ID` ở backend) để bật nút **Tiếp tục với Google** trên `/login`.
