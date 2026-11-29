# PTTKHT-joblens (joblens-app)

Cổng JobLens VN (API + UI) giúp **người tìm việc IT** tìm việc hợp kỹ năng, biết nên học thêm gì và biết công ty có đáng vào không; kèm toàn bộ tài liệu phân tích thiết kế theo khung báo cáo 7 chương. Phạm vi: [Blueprint hệ thống](https://github.com/BD-WM-SA-D/joblens/blob/main/docs/project-plan/14-blueprint-he-thong.md).

> **Phạm vi đánh giá – môn Phân tích thiết kế hệ thống (IT3120, học kỳ 20261)**
>
> Dự án JobLens dùng chung hạ tầng dữ liệu với môn Big Data Storage and Processing và Web Mining (đã được giảng viên đồng ý ngày <dd/mm/yyyy>). Repo này chỉ chứa và đề nghị đánh giá các phần sau:
> - Mô hình nghiệp vụ, ca sử dụng, user story, yêu cầu phi chức năng.
> - UML, mẫu thiết kế, kiến trúc 4+1.
> - Cổng JobLens (API + UI) và các kịch bản kiểm thử chấp nhận.
>
> Các phần sau thuộc môn khác, nằm ở repo riêng và chỉ được nhắc tới để làm rõ bối cảnh:
> - Nền tảng dữ liệu (Kafka, Iceberg, dbt, Airflow, Trino, Kubernetes): môn Big Data.
> - Crawler và các mô hình khai phá: môn Web Mining.
>
> Số đo hiệu năng lấy từ môn Big Data chỉ được trích làm bằng chứng kiểm thử NFR, không phân tích lại.

## Thành viên phụ trách

| Thành viên | MSSV | Vai trò trong repo này |
|---|---|---|
| <Họ tên> | <MSSV> | <…> |

## Chạy nhanh (không cần các repo khác)

```bash
# 1. Cài môi trường (Python 3.12, uv) – kéo cả joblens-contracts từ repo joblens
uv sync

# 2. Sinh gold mẫu (DuckDB/Parquet từ fixtures + tin tổng hợp giả) vào data/sample_gold/ (không commit)
uv run python scripts/make_sample_gold.py

# 3. Chạy API – không cần Trino, PostgreSQL, Kafka hay mining-service (NFR-07)
uv run uvicorn api.main:app --reload --no-access-log --port 8000
#    tài liệu API tự sinh: http://localhost:8000/docs
#    có mining-service: đặt JOBLENS_MINING_URL=http://localhost:8091 trước lệnh trên

# 4. Kiểm thử (đơn vị + API + kịch bản chấp nhận)
uv run pytest -q
```

Web (React) chưa có code – kế hoạch ở [`web/README.md`](web/README.md). Việc cần làm và ai làm: [`docs/ke-hoach.md`](docs/ke-hoach.md).

## Cấu trúc thư mục

```
api/                 JobLens API
web/                 JobLens Web UI
uml/                 nguồn PlantUML / draw.io: UC, ECB, sequence, state, package, deployment
requirements/        user story, đặc tả UC, NFR
tests/acceptance/    kịch bản Given/When/Then
docs/                nguồn báo cáo 7 chương
docs/adr/            ADR phía ứng dụng
```

## Tài liệu

| Nội dung | File |
|---|---|
| Persona | [`requirements/personas.md`](requirements/personas.md) |
| Ca sử dụng, actor, quan hệ, gói | [`requirements/use-cases.md`](requirements/use-cases.md) |
| Đặc tả UC | [`requirements/uc/`](requirements/uc/) |
| User story + tiêu chí chấp nhận | [`requirements/user-stories.md`](requirements/user-stories.md) |
| Yêu cầu phi chức năng | [`requirements/nfr.md`](requirements/nfr.md) |
| Ma trận truy vết UC → story → API → test | [`requirements/truy-vet.md`](requirements/truy-vet.md) |
| Sơ đồ UML (PlantUML) | [`uml/`](uml/) |
| Thiết kế kiến trúc, CSDL, API, giao diện | [`docs/thiet-ke/`](docs/thiet-ke/) |
| Kế hoạch kiểm thử | [`docs/kiem-thu.md`](docs/kiem-thu.md) |
| Kịch bản chấp nhận | [`tests/acceptance/`](tests/acceptance/) |
| Kế hoạch và phân việc | [`docs/ke-hoach.md`](docs/ke-hoach.md) |
| Nhật ký Human-AI | [`docs/ai-log.md`](docs/ai-log.md) |

- Báo cáo môn (dàn ý 7 chương): [`docs/bao-cao/`](docs/bao-cao/)
- Quyết định kiến trúc: [`docs/adr/`](docs/adr/)
- Thuật ngữ: [`glossary.md` trong repo joblens](https://github.com/BD-WM-SA-D/joblens/blob/main/glossary.md)

## Phụ thuộc (chỉ để tham khảo, không thuộc phần chấm)

| Repo | Vai trò | Version đang dùng |
|---|---|---|
| [`joblens`](https://github.com/BD-WM-SA-D/joblens) (joblens-contracts) | Schema bảng gold, fixtures, glossary | v<x.y.z> |
| [`Big-Data-Storage-and-Processing-joblens`](https://github.com/BD-WM-SA-D/Big-Data-Storage-and-Processing-joblens) (joblens-platform) | Cung cấp các bảng gold qua Trino | v<x.y.z> |

## Chốt số liệu cho báo cáo

| Tag | Ngày | Iceberg tag / snapshot | Ghi chú |
|---|---|---|---|
| `report-sad-v1` | <dd/mm/yyyy> | <…> | <version platform + contracts dùng khi kiểm thử chấp nhận> |

## Dữ liệu và giấy phép

Repo không chứa dữ liệu crawl. Dữ liệu mẫu nằm trong fixtures của repo `joblens`. Nếu dùng VietJobs (Pham Dinh et al., LREC 2026) thì phải trích dẫn theo giấy phép của dataset.
