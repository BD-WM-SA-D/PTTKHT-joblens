# Thiết kế kiến trúc cổng JobLens

Nguồn: blueprint hệ thống (repo joblens, `docs/project-plan/14-blueprint-he-thong.md`, mục 8–12), ADR-app 0001–0003. Tài liệu này là bản dùng để code; báo cáo chương 4 viết lại từ đây.

## 1. Bối cảnh

Cổng JobLens là ứng dụng web cho người tìm việc IT. Cổng **không** xử lý dữ liệu lớn và **không** chạy mô hình: dữ liệu tin, kỹ năng, đãi ngộ, review do nền tảng dữ liệu cung cấp (đọc qua Trino); trích kỹ năng và gợi ý do dịch vụ khai phá (`mining-service`) làm. Cổng chịu trách nhiệm: tài khoản, hồ sơ kỹ năng và nguyện vọng, giao diện, ghép kết quả, và **đường lùi** khi dịch vụ ngoài không có.

```
Người dùng ──HTTP──▶ Web (React) ──HTTP/JSON──▶ API cổng (FastAPI) ──┬──▶ PostgreSQL (schema app) – ghi
                                                                     ├──▶ Trino / DuckDB gold mẫu – chỉ đọc
                                                                     ├──▶ mining-service – trích kỹ năng, gợi ý
                                                                     └──▶ Kafka / hàng đợi bộ nhớ – cảnh báo
```

## 2. Kiểu kiến trúc

- **Phân lớp** (layered) theo ECB: Boundary (`api/routers/`, trang Web) → Control (`api/services/`) → Entity (`api/domain/`). Lớp dưới không gọi lớp trên.
- **Cổng và bộ chuyển** (ports and adapters) cho mọi nguồn ngoài: service chỉ biết giao diện (`Protocol`) trong `api/repositories/base.py` và `api/clients/mining.py`; bản cài đặt chọn theo biến môi trường trong `api/deps.py`.
- **SPA + API**: Web chỉ gọi API cổng (Facade), không gọi thẳng Trino hay mining-service.

## 3. Bốn + một góc nhìn

| Góc nhìn | Nội dung | Sơ đồ |
|---|---|---|
| Logical | Lớp miền, ECB | `uml/domain-model.puml`, `uml/ecb-uc004-uc012.puml` (+ ECB còn thiếu: việc T3) |
| Process | Trình tự UC chính, cảnh báo bất đồng bộ | `uml/seq-uc001.puml`, `uml/seq-uc004-uc012.puml`, `uml/seq-uc006.puml` |
| Development | Gói và cấu trúc code (mục 4) | `uml/package.puml` |
| Physical | Container và kết nối | `uml/deployment.puml` |
| Scenarios | Câu chuyện demo "Minh dán CV → gợi ý → chi tiết tin → bật cảnh báo" | `uml/use-case.puml`, `tests/acceptance/` |

## 4. Cấu trúc code (Development view)

```
api/
├── main.py            # tạo ứng dụng, gắn router, xử lý lỗi chung
├── settings.py        # đọc biến môi trường JOBLENS_*
├── deps.py            # Dependency injection: chọn adapter theo môi trường
├── domain/            # Entity: Job, Skill, SkillProfile, Recommendation…
├── repositories/      # Repository: base.py (giao diện), duckdb_gold.py, memory_store.py, (trino_*, postgres_* – việc C2, C6)
├── clients/           # MiningClient: Http… + Dictionary… (đường lùi) + Fallback… (circuit breaker)
├── services/          # Control: JobService, ProfileService, RecommendationService, AuthService
└── routers/           # Boundary: một file mỗi nhóm endpoint
scripts/make_sample_gold.py   # sinh gold mẫu DuckDB/Parquet từ fixtures (không commit file sinh ra)
tests/unit/, tests/acceptance/
web/                   # React + Vite (sau)
```

Quy tắc phụ thuộc: `routers → services → (domain, repositories.base, clients.mining)`. Router không import adapter cụ thể; chỉ `deps.py` biết adapter nào được dùng.

## 5. Chọn adapter theo môi trường

| Biến | Có | Không có (mặc định khi chạy local) |
|---|---|---|
| `JOBLENS_TRINO_URL` | `TrinoGold` (việc C6) | `DuckDbGold` đọc `data/sample_gold/` (đổi được bằng `JOBLENS_SAMPLE_GOLD_DIR`) |
| `JOBLENS_MINING_URL` | `HttpMiningClient` (timeout 3 giây) bọc trong `FallbackMiningClient` | `DictionaryMiningClient` (từ điển `gold.dim_skill`) + gợi ý đếm kỹ năng trùng |
| `JOBLENS_DATABASE_URL` | Repository PostgreSQL (việc C2, C3) | Kho trong bộ nhớ (mất khi tắt – chỉ để demo/test) |
| `JOBLENS_KAFKA_BOOTSTRAP` | Kafka thật (việc C5) | Hàng đợi trong bộ nhớ |
| `JOBLENS_JWT_SECRET` | Ký token | Khóa ngẫu nhiên mỗi lần chạy (token mất khi khởi động lại) |

Blueprint ghi `JOBLENS_TRINO_HOST`; code dùng `JOBLENS_TRINO_URL` cho khớp `.env.example` chung. `.env.example` là file đồng bộ từ repo joblens và chưa có `JOBLENS_MINING_URL`, `JOBLENS_DATABASE_URL`, `JOBLENS_JWT_SECRET`, `JOBLENS_SAMPLE_GOLD_DIR`: cần thêm ở mẫu gốc bên joblens (`docs/project-plan/templates/env.example`).

## 6. Mẫu thiết kế

| Mẫu | Ở đâu trong code | Giải quyết gì |
|---|---|---|
| Repository | `api/repositories/base.py` (`JobRepository`, `SkillRepository`, `UserRepository`, `ProfileRepository`) | Tách nghiệp vụ khỏi DuckDB/Trino/PostgreSQL |
| Adapter | `DuckDbGold` / `TrinoGold` (việc C6); `HttpMiningClient` / `DictionaryMiningClient` | Cùng giao diện, đổi nguồn không sửa service |
| Strategy | `RecommendationService` dùng `MiningClient.recommend` (mô hình) hoặc `SkillOverlapStrategy` (đếm trùng) | Đổi thuật toán gợi ý không sửa router |
| Circuit breaker / fallback | `FallbackMiningClient`: lỗi hoặc quá 3 giây → đường lùi, mở mạch 30 giây | NFR-03 |
| Facade | API cổng trước Web | Web chỉ thấy một API gọn |
| Dependency injection | FastAPI `Depends` trong `api/deps.py` | Tiêm adapter theo cấu hình; test thay bằng bản giả |
| Observer (pub-sub) | UC006 qua Kafka (việc C5) | Cảnh báo bất đồng bộ |

## 7. Bảo mật và riêng tư

- Mật khẩu băm argon2 (`argon2-cffi`); token JWT HS256 hạn 24 giờ; endpoint thành viên yêu cầu `Authorization: Bearer`.
- Văn bản CV chỉ đi qua bộ nhớ trong một request: không ghi CSDL, không ghi log (uvicorn chạy `--no-access-log`, lỗi 400 không lặp lại nội dung đầu vào). Test `test_cv_text_not_logged_or_stored` (tests/unit/test_api.py) và kịch bản "Không lưu văn bản CV" kiểm tra điều này.
- Không lưu email trong log; thông báo lỗi đăng nhập dùng chung một câu.

## 8. Việc còn mở

- `search-service` (WM4) có làm hay không: chưa chốt. Khung dùng tìm kiếm bằng truy vấn trên gold mẫu/Trino.
- Gom nhiều request mining-service (cache theo hồ sơ) nếu NFR-01 không đạt.
