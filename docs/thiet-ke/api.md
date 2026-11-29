# Thiết kế API cổng JobLens

API mà Web gọi (Facade). FastAPI tự sinh đặc tả OpenAPI tại `/docs` và `/openapi.json` khi chạy; khi chốt thì lưu `api/openapi.json` (blueprint mục 11.1). Tài liệu này là thiết kế để duyệt; code ở `api/routers/` phải khớp.

## 1. Quy ước chung

- Tiền tố `/api`. JSON UTF-8. Thời gian ISO 8601 UTC.
- Lỗi luôn có dạng `{"error": "<thông điệp tiếng Việt>"}`; **không** lặp lại nội dung người dùng gửi (đặc biệt văn bản CV).
- Mã lỗi: 400 đầu vào sai · 401 thiếu/sai token · 403 không đủ quyền · 404 không có · 409 xung đột trạng thái (ví dụ chưa có hồ sơ) · 501 chưa làm · 503 nguồn dữ liệu không phản hồi.
- Xác thực: `Authorization: Bearer <JWT>`; token hạn 24 giờ.
- Trường `mode` trong response cho biết dùng mô hình (`model`) hay đường lùi (`simple`) – Web hiển thị nhãn "chế độ đơn giản" khi là `simple` (UC004 3a, UC012 3a).

## 2. Danh sách endpoint

| Phương thức | Đường dẫn | UC | Đăng nhập | Trạng thái khung |
|---|---|---|---|---|
| GET | `/api/health` | – | không | có |
| POST | `/api/auth/register` | UC010 | không | có (kho bộ nhớ) |
| POST | `/api/auth/login` | UC010 | không | có (kho bộ nhớ) |
| GET | `/api/jobs` | UC001 | không | có (gold mẫu) |
| GET | `/api/jobs/{job_uid}` | UC011 | không (có thì đánh dấu khớp) | có |
| POST | `/api/profile/skills/extract` | UC004 | có | có (mining-service hoặc từ điển) |
| GET / PUT | `/api/profile/skills` | UC004 | có | có |
| GET / PUT | `/api/profile/preferences` | UC004, UC012 | có | có |
| GET | `/api/recommendations` | UC012 | có | có (mining-service hoặc đếm trùng) |
| GET | `/api/companies/{company_key}/aspects` | UC005 | không | có (gold mẫu) |
| GET | `/api/recommendations/skill-gap` | UC013 | có | 501 – việc C5 |
| GET | `/api/trends/skills` | UC002 | không | 501 – việc C4 |
| POST / PATCH / DELETE | `/api/alerts` | UC006 | có | 501 – việc C5 |
| GET / PATCH | `/api/notifications` | UC006 | có | 501 – việc C5 |
| GET | `/api/admin/data-status` | UC009 | admin | 501 – việc C5 |
| POST | `/api/search/parse` | UC001 1a (P2) | không | chưa có |

## 3. Chi tiết

### `GET /api/health`

```json
{"status": "ok", "adapters": {"jobs": "duckdb", "mining": "dictionary", "store": "memory"}}
```

### `POST /api/auth/register` – UC010

Request `{"email": "minh@example.invalid", "password": "matkhau123"}`; mật khẩu ≥ 8 ký tự. Response 201 `{"user_id": "...", "access_token": "...", "token_type": "bearer"}`. Email đã dùng → 409 "Email đã được đăng ký".

### `POST /api/auth/login` – UC010

Như trên, response 200 `{"access_token": "...", "token_type": "bearer"}`. Sai email hoặc mật khẩu → 401 với **một** thông điệp chung "Email hoặc mật khẩu không đúng".

### `GET /api/jobs` – UC001

| Tham số | Kiểu | Ghi chú |
|---|---|---|
| `q` | chuỗi 1–200 ký tự, bắt buộc | từ khóa, tìm trong tiêu đề, tag kỹ năng, mô tả |
| `location` | chuỗi | mã tỉnh, ví dụ `HN` |
| `level` | chuỗi | `level_code` |
| `skills` | danh sách `skill_id`, lặp tham số | tin phải có mọi kỹ năng |
| `benefits` | danh sách nhóm đãi ngộ, lặp tham số | tin phải có mọi nhóm (BR-17) |
| `min_salary` | số nguyên (VND/tháng) | so với `salary_max_vnd` |
| `page`, `page_size` | số nguyên, mặc định 1 và 20 (tối đa 50) | |

Response:

```json
{
  "items": [
    {"job_uid": "…40 hex…", "title": "Java Developer", "company_name": "Công ty Mẫu X", "company_key": "cong-ty-mau-x",
     "source": "synthetic", "location_codes": ["HN"], "salary_text": "15 - 25 triệu",
     "salary_min_vnd": 15000000, "salary_max_vnd": 25000000, "top_skills": ["Java", "Spring Boot"],
     "benefit_groups": ["can_bang_cuoc_song", "thiet_bi"]}
  ],
  "page": 1, "page_size": 20, "total": 1
}
```

Không có kết quả → 200 với `items: []` (Web hiển thị gợi ý bỏ bớt bộ lọc).

### `GET /api/jobs/{job_uid}` – UC011

Thêm các trường so với một item ở trên: `url`, `description`, `requirements`, `benefits_text`, `deadline`, `is_active`, `skills: [{skill_id, label, matched}]`, `benefits: [{benefit_group, evidence, wished}]`, `company_aspects` (như UC005, hoặc `null` khi chưa đủ dữ liệu). `matched`/`wished` chỉ có giá trị khi gửi token và thành viên có hồ sơ; không thì `null`. `job_uid` không tồn tại → 404 "Không tìm thấy tin".

### `POST /api/profile/skills/extract` – UC004

Request `{"text": "…≤ 20.000 ký tự…"}`. Response:

```json
{"candidates": [{"skill_id": "joblens:java", "label": "Java", "surface_form": "Java"}], "mode": "model"}
```

Văn bản không được lưu và không được ghi log. Rỗng hoặc quá dài → 400.

### `GET` / `PUT /api/profile/skills` – UC004

PUT `{"skills": [{"skill_id": "joblens:java", "source": "extracted"}]}`; tối đa 50; `skill_id` phải có trong danh mục kỹ năng (BR-07), không thì 400 liệt kê mã sai. Response (cả GET và PUT): `{"skills": [{"skill_id", "label", "source"}], "updated_at": "…"}`. Chưa có hồ sơ → GET trả `skills: []`.

### `GET` / `PUT /api/profile/preferences` – UC004, UC012

PUT `{"benefit_groups": ["can_bang_cuoc_song", "thiet_bi"]}`; tối đa 5, chỉ nhận 5 nhóm của ADR-app 0003, không lặp. Response `{"benefit_groups": [...]}`.

### `GET /api/recommendations?k=10` – UC012

Có thể ghi đè nguyện vọng đã lưu bằng tham số `benefits` (lặp) để thử nhanh trên trang Gợi ý. Response:

```json
{
  "items": [
    {"job": {"…": "như một item của /api/jobs"}, "score": 1.3,
     "matched_skill_ids": ["joblens:java"], "missing_skill_ids": ["joblens:docker"],
     "matched_benefits": [{"benefit_group": "can_bang_cuoc_song", "evidence": "Làm việc hybrid 2 ngày mỗi tuần"}]}
  ],
  "mode": "model"
}
```

Chưa có hồ sơ hoặc hồ sơ rỗng → 409 "Chưa có hồ sơ kỹ năng" (Web dẫn tới trang Hồ sơ – UC012 2a).

### `GET /api/companies/{company_key}/aspects` – UC005

```json
{"company_key": "cong-ty-mau-x", "company_name": "Công ty Mẫu X",
 "aspects": [{"aspect": "luong_thuong", "sentence_count": 24, "positive_share": 0.62, "negative_share": 0.25, "enough_data": true}]}
```

Khía cạnh có < 10 câu: `enough_data: false` và các tỉ lệ là `null` (BR-04).

## 4. Ánh xạ sang dịch vụ ngoài

| Endpoint cổng | Gọi | Đường lùi |
|---|---|---|
| `/api/profile/skills/extract` | `POST /v1/skills:extract` (`mining.v1`) | so khớp từ điển `gold.dim_skill.label` + `aliases` |
| `/api/recommendations` | `POST /v1/recommend` (`mining.v1` 0.2.0, `preferred_benefits`) | đếm kỹ năng trùng trên `silver.job_skills`, hòa thì ưu tiên tin nhiều nguyện vọng khớp |
| `/api/jobs` | (`search-service` nếu có – chưa chốt) | lọc trên `silver.job_postings` + `silver.job_benefits` |
