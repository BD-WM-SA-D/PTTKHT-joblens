# JobLens Web (React + Vite) – kế hoạch

Chưa có code (việc C7 trong `docs/ke-hoach.md`). Làm sau khi API P0 ổn định. Công nghệ theo ADR-app 0001: React + Vite + TypeScript, chỉ gọi API cổng (`/api/...`), không gọi thẳng Trino hay mining-service.

## Khởi tạo (khi bắt đầu)

```bash
cd web
npm create vite@<phiên bản cố định> . -- --template react-ts   # ghim phiên bản, không dùng latest
npm install
npm run dev        # cấu hình proxy /api → http://localhost:8000 trong vite.config.ts
```

## Trang và API dùng

| Trang (route) | UC | API | Ghi chú giao diện |
|---|---|---|---|
| `/` Trang chủ | UC001, UC012, UC002 | `GET /api/jobs`, `GET /api/recommendations?k=10` | khách: ô tìm + kỹ năng hot; thành viên: 10 gợi ý |
| `/tim-kiem` | UC001 | `GET /api/jobs` | bộ lọc địa điểm, cấp bậc, lương, kỹ năng, **đãi ngộ** |
| `/tin/:jobUid` | UC011 | `GET /api/jobs/{job_uid}` | ✔/✘ kỹ năng, ★ đãi ngộ khớp nguyện vọng, review công ty |
| `/ho-so` | UC004 | `POST /api/profile/skills/extract`, `GET/PUT /api/profile/skills`, `GET/PUT /api/profile/preferences` | ghi rõ "văn bản không được lưu" |
| `/goi-y` | UC012 | `GET /api/recommendations` | đổi nguyện vọng ngay trên trang (`benefits=`) |
| `/cong-ty/:companyKey` | UC005 | `GET /api/companies/{key}/aspects` | khía cạnh < 10 câu: "Chưa đủ dữ liệu" |
| `/dang-nhap`, `/dang-ky` | UC010 | `POST /api/auth/login`, `POST /api/auth/register` | đăng ký xong → `/ho-so` |

Wireframe và trạng thái chung (đang tải, đường lùi, lỗi 503, màn hình 360 px): `docs/thiet-ke/giao-dien.md`.

## Quy ước

- Token lưu trong bộ nhớ trang (không lưu `localStorage` để giảm rủi ro XSS); hết hạn → chuyển tới đăng nhập.
- Khi API trả `mode: "simple"` thì hiện nhãn "chế độ đơn giản"; 409 ở `/api/recommendations` → chuyển tới `/ho-so`.
- Nhãn đãi ngộ luôn kèm "tự động nhận diện" và câu gốc.
- Không gửi văn bản CV đi đâu ngoài `POST /api/profile/skills/extract`; không lưu vào trình duyệt.
