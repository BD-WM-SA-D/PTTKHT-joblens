# Thiết kế giao diện cổng JobLens

Nguồn: blueprint mục 6 (sitemap), persona, đặc tả UC. Wireframe dưới đây là bản chữ để thống nhất nội dung và luồng; bản vẽ đẹp (Figma/draw.io) là việc T6.

## 1. Sơ đồ điều hướng

```
Trang chủ ──▶ Kết quả tìm kiếm ──▶ Chi tiết tin ──▶ Trang công ty
   │                                    ▲
   │ (thành viên)                       │
   ├──▶ Gợi ý việc làm ─────────────────┘
   │        └──▶ Nên học thêm (UC013)
   ├──▶ Hồ sơ kỹ năng + nguyện vọng ──▶ Gợi ý việc làm
   ├──▶ Thông báo (UC006)
   ├──▶ Xu hướng kỹ năng (UC002)
   └──▶ Đăng ký / Đăng nhập ──▶ Hồ sơ kỹ năng (lần đầu)
Quản trị: Tình trạng dữ liệu (UC009)
```

## 2. Màn hình P0

### 2.1 Trang chủ (UC001, UC012, UC002)

```
┌────────────────────────────────────────────────────────────┐
│ JobLens         [Tìm việc] [Gợi ý] [Xu hướng]   [Đăng nhập]│
├────────────────────────────────────────────────────────────┤
│  [ java fresher hà nội                         ] [Tìm]     │
│  Bộ lọc nhanh: (Hà Nội) (Fresher) (Hybrid/remote)          │
├────────────────────────────────────────────────────────────┤
│ Khách: Kỹ năng hot tháng này: Python ▲12%, React ▲8% …     │
│ Thành viên: 10 tin gợi ý cho bạn  → [Xem tất cả]           │
│             Nên học thêm: Docker (khớp thêm 14 tin)        │
└────────────────────────────────────────────────────────────┘
```

### 2.2 Kết quả tìm kiếm (UC001)

```
┌ Bộ lọc ─────────────┐ ┌ 23 kết quả cho "java" ──────────────────────┐
│ Địa điểm  [Hà Nội ▾]│ │ Java Developer · Công ty Mẫu X · Hà Nội      │
│ Cấp bậc   [Fresher▾]│ │ 15–25 triệu · Java, Spring Boot, MySQL       │
│ Lương từ  [15 tr  ] │ │ [Hybrid/remote] [Cấp thiết bị]   nguồn: TopCV│
│ Kỹ năng   [+ thêm ] │ ├──────────────────────────────────────────────┤
│ Đãi ngộ (tự nhận diện)│ │ …                                           │
│ ☐ Hybrid/remote     │ │                                              │
│ ☐ Cấp thiết bị      │ │                [‹ Trước] 1 2 3 [Sau ›]       │
│ ☐ Lộ trình thăng tiến│ └─────────────────────────────────────────────┘
│ ☐ Phụ cấp  ☐ Đào tạo│
└─────────────────────┘
Không có kết quả: "Không tìm thấy tin phù hợp. Thử bỏ bớt bộ lọc: [Bỏ lọc lương] [Bỏ lọc đãi ngộ]"
```

### 2.3 Chi tiết tin (UC011)

```
Java Developer                                      [Xem trên trang gốc ↗]
Công ty Mẫu X · Hà Nội · 15–25 triệu · Hạn nộp 31/12      nguồn: TopCV
── Kỹ năng ──  ✔ Java  ✔ SQL  ✘ Spring Boot  ✘ Docker   (✔ bạn đã có, ✘ còn thiếu)
── Đãi ngộ (tự động nhận diện) ──
  ★ Hybrid/remote: "Làm việc hybrid 2 ngày mỗi tuần"     (★ khớp nguyện vọng)
    Thưởng: "Thưởng tháng 13 và thưởng KPI"
── Mô tả / Yêu cầu / Quyền lợi (nguyên văn) ──
── Đánh giá công ty ──  Lương thưởng 62% tích cực · Quản lý: chưa đủ dữ liệu  [Xem trang công ty]
```

### 2.4 Hồ sơ kỹ năng (UC004)

```
Dán CV hoặc đoạn mô tả bản thân                 🔒 Văn bản không được lưu
┌──────────────────────────────────────────────┐
│ Tôi đã làm 1 năm với Java, Spring Boot…      │
└──────────────────────────────────────────────┘
[Trích kỹ năng]                                  (chế độ đơn giản – nếu đường lùi)
Kỹ năng đề xuất:  ☑ Java   ☑ Spring Boot   ☑ MySQL   ☐ Excel
Thêm tay: [ Doc… ▾ Docker ]
Nguyện vọng (không bắt buộc, tối đa 5):
  ☑ Hybrid/remote  ☐ Được cấp thiết bị  ☐ Lộ trình thăng tiến  ☐ Phụ cấp  ☐ Đào tạo
[Lưu]  → "Đã lưu. [Xem gợi ý việc làm]"
```

### 2.5 Gợi ý việc làm (UC012, UC013)

```
10 tin hợp với bạn          Nguyện vọng: [Hybrid/remote ×] [+ thêm]      (chế độ đơn giản)
┌──────────────────────────────────────────────────────────────┐
│ Backend Java · Công ty Mẫu Y · HCM            khớp 3/5 kỹ năng │
│ Khớp: Java, SQL, Spring Boot · Thiếu: Docker, Kafka           │
│ ★ Hybrid/remote: "Flexible working hours"                     │
└──────────────────────────────────────────────────────────────┘
Nên học thêm gì? → Docker (khớp thêm 14 tin), Kafka (9 tin)   [Bật cảnh báo tin mới]
```

### 2.6 Đăng ký / Đăng nhập (UC010)

Email, mật khẩu (≥ 8 ký tự), nút "Đăng ký"/"Đăng nhập". Lỗi đăng nhập luôn là một câu chung. Đăng ký xong chuyển tới Hồ sơ kỹ năng.

### 2.7 Trang công ty (UC005)

Bảng 6 khía cạnh × (số câu, % tích cực, % tiêu cực), khía cạnh < 10 câu ghi "Chưa đủ dữ liệu".

## 3. Trạng thái chung mọi màn hình

| Trạng thái | Hiển thị |
|---|---|
| Đang tải | khung xương (skeleton), không chặn cả trang |
| Đường lùi | nhãn nhỏ "chế độ đơn giản" khi API trả `mode: simple` |
| Lỗi 503 | "Hệ thống đang bận, thử lại sau" + nút thử lại |
| Chưa đăng nhập vào trang thành viên | chuyển tới Đăng nhập, quay lại trang cũ sau khi đăng nhập |
| Màn hình hẹp (360 px, NFR-09) | bộ lọc thu thành nút "Bộ lọc" mở ngăn kéo |

## 4. Nội dung chữ

- Tiếng Việt; tên nhóm đãi ngộ hiển thị: Hybrid/remote (`can_bang_cuoc_song`), Được cấp thiết bị (`thiet_bi`), Lộ trình thăng tiến (`thang_tien`), Phụ cấp (`phu_cap`), Đào tạo (`dao_tao`); nhóm khác: Lương, Thưởng, Bảo hiểm, Nghỉ phép & team, Môi trường & văn hóa, Phúc lợi khác.
- Luôn ghi "tự động nhận diện" cạnh nhãn đãi ngộ và cho xem câu gốc.
