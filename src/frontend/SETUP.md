# SnapBooth frontend

Frontend React/Vite/TypeScript của SnapBooth, theo visual direction trong wireframe: nền kem/hồng, card bo tròn, flow tạo sự kiện và tham gia bằng mã.

## Cấu trúc

Các feature hiện có:
- `features/landing`: landing page theo wireframe.
- `features/auth`: đăng ký, đăng nhập, quên mật khẩu cho Host.
- `features/join`: khách nhập mã sự kiện, không cần tài khoản.
- `features/events`: trang phòng sự kiện và dashboard Host nền tảng.

## Cài đặt và chạy

Chạy các lệnh sau trong `src/frontend/`:

```bash
npm install
npm run dev
```

Kiểm tra production build:

```bash
npm run build
```

Routes:
- `/` landing.
- `/register`, `/login`, `/forgot-password` auth Host.
- `/join` guest nhập mã.
- `/e/:code` phòng sự kiện.
- `/dashboard` dashboard Host, yêu cầu đăng nhập.

## Ảnh landing

Bỏ vào `public/landing/`: `p1.jpg` … `p4.jpg` (ảnh chụp) và `c1.jpg` … `c4.jpg` (4 dịp sử dụng). Thiếu ảnh thì ô ảnh hiện nền hồng.

## Kết nối backend

Các endpoint auth hiện được gọi từ `src/features/auth/api.ts`:
- `POST /api/auth/register`: `{ full_name, email, password }`.
- `POST /api/auth/login`: `{ access_token, user: { id, full_name, email, role } }`.
- `POST /api/auth/forgot-password`: `{ email }`.

Dev server proxy `/api` đến `http://localhost:8000`. Đổi target trong `vite.config.ts` nếu backend dùng cổng khác; khi deploy có thể đặt `VITE_API_URL` trong `.env`.
