# Kế hoạch làm cổng JobLens (PTTKHT)

Cập nhật 2026-11-29. Tài liệu sống: ai nhận việc thì ghi tên vào cột "Người làm", xong thì đánh dấu. Ngày trong bảng là **đề xuất**, nhóm chốt lại khi họp.

## 1. Hiện trạng

| Phần | Trạng thái | Ở đâu |
|---|---|---|
| Persona, danh sách UC, quan hệ, gói | Có (chưa người kiểm tra) | `requirements/` |
| Đặc tả 10 UC, user story, NFR | Có; đã cập nhật theo ADR-app 0003 | `requirements/` |
| UML: UC, miền, gói, ECB UC004/UC012, 3 trình tự, 2 máy trạng thái, triển khai | Có; thiếu ECB/trình tự cho UC001, UC011, UC010, UC005; thiếu ERD | `uml/` |
| Kịch bản chấp nhận P0 (6 file `.feature`) | Có; **chưa chạy được** (chưa có step) → khung này thêm step cho UC001, UC004, UC010, UC011, UC012 | `tests/acceptance/` |
| Thiết kế CSDL, API cổng, giao diện, kiến trúc | **Mới** trong lần này | `docs/thiet-ke/` |
| Kế hoạch kiểm thử, ma trận truy vết | **Mới** | `docs/kiem-thu.md`, `requirements/truy-vet.md` |
| Khung báo cáo 7 chương | **Mới** (dàn ý + nguồn) | `docs/bao-cao/` |
| Code API | **Khung mới**: chạy được với gold mẫu, P0 có endpoint; P1 trả 501 | `api/` |
| Code Web | Chưa (làm sau API) – kế hoạch ở `web/README.md` | `web/` |
| ADR-app 0001 (công nghệ), 0002 (không lưu CV), 0003 (nguyện vọng, bỏ gộp trùng) | Cả ba **chờ duyệt** | `docs/adr/` |

So với lộ trình blueprint (khung API + Web lẽ ra xong T3–T4), phần code đang chậm khoảng 4 tuần. Kế hoạch dưới ưu tiên P0 chạy được end-to-end trước.

## 2. Các phụ thuộc ngoài repo

| Cần | Từ | Trạng thái | Nếu chưa có thì |
|---|---|---|---|
| `mining-service` có nguyện vọng | WM | Image `0.2.0` đã build, chờ joblens PR #3 | Đường lùi đếm kỹ năng trùng (đã có trong khung) |
| Bảng `silver.job_benefits` | joblens PR #2 + BD chạy `benefit-extractor` | Contract nháp | Gold mẫu sinh sẵn bảng này |
| Trino + các bảng silver/gold thật | BD | Chưa ghép | DuckDB đọc gold mẫu (NFR-07) |
| Kafka + job ghép cảnh báo (UC006) | BD | Chưa ghép | Hàng đợi trong bộ nhớ |
| `gold.data_status` (UC009) | BD | Có contract | Gold mẫu |
| Số đo hiệu năng làm bằng chứng NFR | BD (tag `report-bd-v1`) | Chưa | Ghi `<chờ report-bd-v1>` |

## 3. Lộ trình đề xuất

| Giai đoạn | Thời gian | Việc | Xong khi |
|---|---|---|---|
| A. Khung | 29/11–03/12 | Duyệt PR khung này; duyệt ADR-app 0001–0003; mỗi người chạy được `uv run uvicorn api.main:app` với gold mẫu | 3 ADR có người duyệt; `pytest` xanh trên máy mọi người |
| B. P0 chạy end-to-end | 04/12–08/12 | Hoàn thiện API P0 (UC001, UC011, UC004, UC012, UC010, UC005); PostgreSQL + Alembic thay kho trong bộ nhớ; Web P0 (6 màn hình); kịch bản chấp nhận P0 chạy hết | Demo "dán CV → gợi ý → chi tiết tin" trên trình duyệt |
| C. P1 + ghép thật | 09/12–13/12 | UC002, UC013, UC006, UC009; ghép `mining-service` thật và Trino (nếu BD sẵn sàng); đo NFR-01/02/03/07/08; vẽ thêm ECB + trình tự còn thiếu, ERD; gắn tag `report-sad-v1` | Bảng kết quả NFR có số; tag đã gắn |
| D. Báo cáo, demo | 14/12–27/12 | Viết 7 chương từ `docs/bao-cao/`; slide; diễn tập demo (UC001→UC005, truy vết UC → deployment) | Nộp |

## 4. Danh sách việc

### Phân tích và thiết kế

| # | Việc | Người làm | Trạng thái |
|---|---|---|---|
| T1 | Người kiểm tra rà persona, UC, user story, NFR (đang ghi "chưa kiểm tra" trong `docs/ai-log.md`) | `<...>` | ☐ |
| T2 | Duyệt ADR-app 0001, 0002, 0003 | `<...>` | ☐ |
| T3 | ECB + trình tự cho UC001, UC011, UC010, UC005 | `<...>` | ☐ |
| T4 | ERD CSDL ứng dụng – bản nháp `uml/erd-app.puml` có sẵn, cần rà | `<...>` | ☐ |
| T5 | Sơ đồ lớp thiết kế (Repository/Adapter/Strategy) cho báo cáo chương 4 | `<...>` | ☐ |
| T6 | Wireframe 6 màn hình P0 (bản chữ ở `docs/thiet-ke/giao-dien.md`, vẽ lại bằng công cụ nhóm chọn) | `<...>` | ☐ |
| T7 | Đặc tả UC003 (P2) – chỉ nếu còn thời gian | `<...>` | ☐ |

### Code

| # | Việc | Người làm | Trạng thái |
|---|---|---|---|
| C1 | Hoàn thiện UC001: phân trang, lọc lương, xếp hạng; `SearchClient` gọi `search-service` (nếu WM làm) | `<...>` | ☐ |
| C2 | UC010: chuyển `InMemoryUserRepository` sang PostgreSQL (SQLAlchemy + Alembic) | `<...>` | ☐ |
| C3 | UC004/UC012: lưu hồ sơ và nguyện vọng vào PostgreSQL | `<...>` | ☐ |
| C4 | UC005, UC002: đọc mart từ gold mẫu/Trino (khung có endpoint trả 501) | `<...>` | ☐ |
| C5 | UC013 (khoảng trống kỹ năng), UC006 (cảnh báo qua Kafka/bộ nhớ), UC009 (tình trạng dữ liệu) | `<...>` | ☐ |
| C6 | `TrinoJobRepository` (đọc thật khi có `JOBLENS_TRINO_HOST`) | `<...>` | ☐ |
| C7 | Web React + Vite: 6 màn hình P0 theo `web/README.md` | `<...>` | ☐ |
| C8 | `docker compose` (api + web + postgres + mining-service stub) – NFR-08 | `<...>` | ☐ |
| C9 | Step cho kịch bản chấp nhận UC005 và các UC P1 | `<...>` | ☐ |

### Kiểm thử và báo cáo

| # | Việc | Người làm | Trạng thái |
|---|---|---|---|
| Q1 | Đo NFR theo `docs/kiem-thu.md` mục 4, ghi kết quả vào bảng | `<...>` | ☐ |
| Q2 | Thử khả năng dùng NFR-06 với 5 người | `<...>` | ☐ |
| R1 | Viết chương 1–7 (`docs/bao-cao/`) | `<...>` | ☐ |
| R2 | Ghi `docs/ai-log.md` mỗi lần dùng AI (môn chấm phần này) | mọi người | liên tục |

## 5. Quy ước làm việc

- Mỗi việc một nhánh `<loại>/<việc>` và một PR; người khác xem rồi mới merge. Kể cả khi `AGENTS.md` cho phép push thẳng `main`, nhóm thống nhất đi qua PR để có chỗ ghi lý do.
- Trước khi mở PR: `uv run pre-commit run --all-files` và `uv run pytest -q`.
- Dùng AI cho phân tích/thiết kế/code: ghi một dòng vào `docs/ai-log.md` (ngày, công cụ, AI làm gì, người sửa gì, người kiểm tra).
- Không lưu văn bản CV ở bất cứ đâu, kể cả log và test (ADR-app 0002).
- Đổi contract bảng/API: sửa ở repo `joblens` trước, rồi mới sửa code ở đây.
