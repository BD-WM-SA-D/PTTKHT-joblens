# Kế hoạch kiểm thử cổng JobLens

Nguồn cho báo cáo chương 6. Kết quả thật ghi vào bảng ở mục 5 khi chạy; chưa chạy thì để `<…>`.

## 1. Mức kiểm thử

| Mức | Công cụ | Ở đâu | Chạy khi |
|---|---|---|---|
| Đơn vị (service, adapter, đường lùi) | `pytest` | `tests/unit/` | mỗi PR (CI) |
| API (endpoint qua `TestClient`, gold mẫu) | `pytest` + FastAPI `TestClient` | `tests/unit/test_api_*.py` | mỗi PR (CI) |
| Chấp nhận (Given/When/Then) | `pytest-bdd` chạy file `.feature` | `tests/acceptance/` | mỗi PR (CI) cho UC đã có step |
| Phi chức năng (NFR) | script đo + kiểm tra tay | mục 4 | trước khi gắn `report-sad-v1` |
| Khả năng dùng | thử với người dùng | mục 4, NFR-06 | giai đoạn C |

Mọi test chạy được **không cần** Trino, Kafka, PostgreSQL hay mining-service (NFR-07): dùng gold mẫu từ `scripts/make_sample_gold.py`, kho trong bộ nhớ và client giả.

## 2. Dữ liệu kiểm thử

- Gold mẫu: 3 tin từ fixtures dùng chung (repo joblens) + tin tổng hợp sinh có seed cố định, mọi công ty và URL đều giả (`example.invalid`). Không dùng dữ liệu crawl thật trong test.
- Tài khoản test tạo trong từng test, email đuôi `@example.invalid`.
- Văn bản CV trong test là câu tự soạn ngắn; test `test_cv_text_not_logged_or_stored` kiểm tra log và kho dữ liệu không chứa văn bản đó.

## 3. Kịch bản chấp nhận

| File | UC | Có step trong khung | Ghi chú |
|---|---|---|---|
| `uc001_tim_kiem.feature` | UC001 | có | đường lùi `search-service`: khung chưa gọi `search-service` nên kịch bản này kiểm thời gian phản hồi của đường tìm trên gold mẫu |
| `uc004_ho_so_ky_nang.feature` | UC004 | có | |
| `uc010_tai_khoan.feature` | UC010 | có | |
| `uc011_chi_tiet_tin.feature` | UC011 | có | |
| `uc012_goi_y.feature` | UC012 | có | |
| `uc005_danh_gia_cong_ty.feature` | UC005 | chưa – việc C9 | endpoint đã có |

## 4. Kiểm thử phi chức năng

| NFR | Cách đo | Điều kiện đạt |
|---|---|---|
| NFR-01 | Gửi 20 luồng đồng thời tới `/api/jobs`, `/api/jobs/{id}`, `/api/companies/…` (script `locust` hoặc `hey`), lấy p95 | p95 ≤ 3 giây |
| NFR-02 | 100 văn bản ≤ 3.000 ký tự gửi `/api/profile/skills/extract` khi có mining-service trên CPU | p95 ≤ 3 giây |
| NFR-03 | Tắt mining-service (hoặc trỏ `JOBLENS_MINING_URL` tới cổng chết), gọi UC004/UC012 | có kết quả `mode: simple` ≤ 5 giây; có test đơn vị `test_fallback_*` |
| NFR-04 | So `crawl_ts` với lúc tin hiện trên UC001 (cần BD); thông báo UC006 ≤ 5 phút | trích số đo của BD (`report-bd-v1`), không đo lại |
| NFR-05 | Rà code + test: không lưu/log CV; mật khẩu argon2; endpoint thành viên trả 401 khi thiếu token | test đơn vị xanh; rà code ghi vào báo cáo |
| NFR-06 | 5 người chưa dùng, nhiệm vụ "dán CV → xem gợi ý", bấm giờ | ≥ 4/5 xong ≤ 3 phút |
| NFR-07 | Máy sạch, không biến `JOBLENS_*`: `make_sample_gold` → chạy API → `pytest` | đủ P0 chạy |
| NFR-08 | Máy sạch: `docker compose up` (việc C8) | ≤ 10 phút |
| NFR-09 | Chrome/Edge bản mới, cửa sổ 360 px | không vỡ bố cục ở 6 màn hình P0 |

## 5. Kết quả (điền khi chạy)

| Ngày | Mức | Phiên bản (commit) | Kết quả | Người chạy |
|---|---|---|---|---|
| `<…>` | Đơn vị + API + chấp nhận | `<…>` | `<…>` | `<…>` |
| `<…>` | NFR-01 | `<…>` | `<…>` | `<…>` |
