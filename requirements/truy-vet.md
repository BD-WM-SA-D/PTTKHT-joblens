# Ma trận truy vết

Từ ca sử dụng tới story, màn hình, API, lớp, dữ liệu và kiểm thử. Dùng cho báo cáo chương 6 và cho demo "truy vết từ UC tới deployment". Cập nhật mỗi khi thêm endpoint hay kịch bản.

| UC | Story | Màn hình | API cổng | Router → Service | Dữ liệu đọc / ghi | Kiểm thử chấp nhận | NFR |
|---|---|---|---|---|---|---|---|
| UC001 | US-01 | Trang chủ, Kết quả tìm kiếm | `GET /api/jobs` | `jobs` → `JobService.search` | đọc `silver.job_postings`, `silver.job_skills`, `silver.job_benefits` | `uc001_tim_kiem.feature` | 01, 03, 04, 07 |
| UC011 | US-05 | Chi tiết tin | `GET /api/jobs/{job_uid}` | `jobs` → `JobService.detail` | đọc như UC001 + `gold.dim_skill`, `gold.mart_company_aspect_sentiment`; đọc hồ sơ `app.*` | `uc011_chi_tiet_tin.feature` | 01 |
| UC004 | US-02 | Hồ sơ kỹ năng | `POST /api/profile/skills/extract`, `GET/PUT /api/profile/skills`, `GET/PUT /api/profile/preferences` | `profile` → `ProfileService` | `mining.v1 /v1/skills:extract` hoặc `gold.dim_skill`; ghi `app.skill_profile`, `app.profile_skill`, `app.profile_preference` | `uc004_ho_so_ky_nang.feature` | 02, 03, 05, 06 |
| UC012 | US-03 | Gợi ý việc làm, Trang chủ | `GET /api/recommendations` | `recommendations` → `RecommendationService` | `mining.v1 /v1/recommend` hoặc `silver.job_skills` + `silver.job_benefits`; đọc `app.*` | `uc012_goi_y.feature` | 01, 03 |
| UC005 | US-04 | Trang công ty, khối review ở Chi tiết tin | `GET /api/companies/{company_key}/aspects` | `companies` → `CompanyService` | đọc `gold.mart_company_aspect_sentiment` | `uc005_danh_gia_cong_ty.feature` (chưa có step) | 01 |
| UC010 | US-06 | Đăng ký / Đăng nhập | `POST /api/auth/register`, `POST /api/auth/login` | `auth` → `AuthService` | ghi/đọc `app.user_account` | `uc010_tai_khoan.feature` | 05 |
| UC002 | US-07 | Xu hướng kỹ năng | `GET /api/trends/skills` (501) | – | đọc `gold.mart_skill_demand_monthly` | chưa có | 01 |
| UC013 | US-08 | Gợi ý → Nên học thêm | `GET /api/recommendations/skill-gap` (501) | – | đọc `silver.job_skills` | chưa có | 01 |
| UC006 | US-09 | Thông báo | `/api/alerts`, `/api/notifications` (501) | – | ghi `app.alert_subscription` + topic `app.alert_subscriptions.v1`; đọc `alerts.job_match.v1`, ghi `app.notification` | chưa có | 04 |
| UC009 | US-10 | Tình trạng dữ liệu | `GET /api/admin/data-status` (501) | – | đọc `gold.data_status` | chưa có | – |

Sơ đồ liên quan: UC → `uml/use-case.puml`; lớp → `uml/domain-model.puml`, `uml/ecb-uc004-uc012.puml`; trình tự → `uml/seq-*.puml`; CSDL → `uml/erd-app.puml`; triển khai → `uml/deployment.puml`.
