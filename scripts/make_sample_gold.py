"""Sinh gold mẫu (Parquet) cho cổng chạy local không cần Trino (NFR-07).

    uv run python scripts/make_sample_gold.py            # → data/sample_gold/*.parquet (đã gitignore, không commit)

Nguồn:
- 3 tin trong fixtures dùng chung (`joblens_contracts.fixture_path("job_posting.v1")`, dữ liệu tự soạn).
- Tin tổng hợp sinh có seed cố định: công ty, URL (`example.invalid`), mô tả đều giả, không lấy từ trang nào.
- Một tin cố định "Java Developer" của công ty "X" (Hà Nội, hybrid) cho kịch bản chấp nhận UC001/UC011.

Bảng và cột theo contract trong repo joblens (một phần cột, đủ cho cổng):
silver.job_postings, silver.job_skills, silver.job_benefits (contract nháp), gold.dim_skill,
gold.mart_company_aspect_sentiment. Đây là dữ liệu giả để phát triển và kiểm thử, không dùng làm số liệu báo cáo.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb
from joblens_contracts import fixture_path, job_uid

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261129
N_SYNTHETIC = 48

# skill_id, label, aliases
SKILLS = [
    ("joblens:java", "Java", []),
    ("joblens:spring-boot", "Spring Boot", ["springboot"]),
    ("joblens:mysql", "MySQL", []),
    ("joblens:sql", "SQL", []),
    ("joblens:postgresql", "PostgreSQL", ["postgres"]),
    ("joblens:python", "Python", []),
    ("joblens:django", "Django", []),
    ("joblens:docker", "Docker", []),
    ("joblens:kubernetes", "Kubernetes", ["k8s"]),
    ("joblens:aws", "AWS", ["Amazon Web Services"]),
    ("joblens:linux", "Linux", []),
    ("joblens:react", "React", ["ReactJS", "React.js"]),
    ("joblens:typescript", "TypeScript", []),
    ("joblens:javascript", "JavaScript", ["JS"]),
    ("joblens:nodejs", "Node.js", ["NodeJS"]),
    ("joblens:golang", "Golang", []),
    ("joblens:kafka", "Kafka", ["Apache Kafka"]),
    ("joblens:redis", "Redis", []),
    ("joblens:apache-spark", "Apache Spark", ["Spark", "PySpark"]),
    ("joblens:power-bi", "Power BI", ["PowerBI"]),
    ("joblens:excel", "Excel", []),
    ("joblens:machine-learning", "Machine Learning", ["ML"]),
    ("joblens:selenium", "Selenium", []),
    ("joblens:android", "Android", []),
    ("joblens:kotlin", "Kotlin", []),
    ("joblens:csharp", "C#", []),
    ("joblens:dotnet", ".NET", ["dotnet"]),
    ("joblens:figma", "Figma", []),
]
LABEL = {sid.split(":", 1)[1]: label for sid, label, _ in SKILLS}  # tên ngắn ("java") → nhãn

TEMPLATES = [
    ("Java Developer", ["java", "spring-boot", "mysql", "docker"]),
    ("Backend Java (Spring Boot)", ["java", "spring-boot", "postgresql", "kafka"]),
    ("Python Developer", ["python", "django", "postgresql", "docker"]),
    ("Data Analyst", ["sql", "python", "power-bi", "excel"]),
    ("Data Engineer", ["python", "sql", "apache-spark", "kafka"]),
    ("Frontend Developer (React)", ["react", "typescript", "javascript"]),
    ("Fullstack Node.js", ["nodejs", "react", "typescript", "mysql"]),
    ("DevOps Engineer", ["docker", "kubernetes", "aws", "linux"]),
    ("Tester tự động", ["selenium", "java", "sql"]),
    ("Android Developer", ["android", "kotlin", "java"]),
    (".NET Developer", ["csharp", "dotnet", "sql"]),
    ("Golang Backend", ["golang", "docker", "kafka", "redis"]),
    ("Machine Learning Engineer", ["python", "machine-learning", "docker"]),
    ("UI/UX Designer", ["figma"]),
]
COMPANIES = [f"Công ty Mẫu {c}" for c in "ABCDEFGH"]
LOCATIONS = {"HN": "Hà Nội", "HCM": "Hồ Chí Minh", "DN": "Đà Nẵng"}
LEVELS = ["intern", "fresher", "junior", "middle", "senior"]
EVIDENCE = {
    "luong": ["Lương thỏa thuận theo năng lực", "Review lương 2 lần mỗi năm"],
    "thuong": ["Thưởng tháng 13 và thưởng theo dự án", "Thưởng KPI hằng quý"],
    "bao_hiem": ["Đóng bảo hiểm đầy đủ theo luật", "Bảo hiểm sức khỏe cho nhân viên"],
    "nghi_phep_team": ["12 ngày phép năm, du lịch công ty hằng năm", "Team building mỗi quý"],
    "dao_tao": ["Hỗ trợ chi phí thi chứng chỉ", "Đào tạo nội bộ hằng tháng"],
    "phu_cap": ["Phụ cấp ăn trưa hằng tháng", "Phụ cấp gửi xe và điện thoại"],
    "thiet_bi": ["Được cấp laptop khi vào làm", "Cấp MacBook và màn hình phụ"],
    "can_bang_cuoc_song": ["Làm việc hybrid 2 ngày mỗi tuần", "Giờ làm linh hoạt, không OT"],
    "thang_tien": ["Lộ trình thăng tiến rõ ràng", "Xét lên cấp mỗi năm"],
    "moi_truong_van_hoa": ["Môi trường trẻ, cởi mở"],
    "phuc_loi_khac": ["Trà, cà phê miễn phí"],
}
COMMON = ["luong", "thuong", "bao_hiem", "nghi_phep_team"]  # có ở phần lớn tin
RARE = ["dao_tao", "phu_cap", "thiet_bi", "can_bang_cuoc_song", "thang_tien", "moi_truong_van_hoa", "phuc_loi_khac"]
ASPECTS = ["luong_thuong", "dao_tao_thang_tien", "quan_ly", "van_hoa", "van_phong", "can_bang"]


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def posting(
    *,
    source: str,
    source_job_id: str,
    title: str,
    company: str,
    locs: list[str],
    smin: int | None,
    smax: int | None,
    level: str,
    skills: list[str],
    benefits: dict[str, str],
    posted: date,
    active: bool = True,
) -> tuple[dict, list[dict], list[dict]]:
    uid = job_uid(source, source_job_id)
    labels = [LABEL[s] for s in skills]
    row = {
        "job_uid": uid,
        "source": source,
        "source_job_id": source_job_id,
        "url": f"https://example.invalid/{source}/{source_job_id}",
        "title": title,
        "company_name": company,
        "company_key": slug(company),
        "salary_text": f"{smin // 10**6} - {smax // 10**6} triệu" if smin and smax else "Thỏa thuận",
        "salary_min_vnd": smin,
        "salary_max_vnd": smax,
        "salary_is_negotiable": smin is None,
        "location_codes": locs,
        "level_code": level,
        "deadline": posted + timedelta(days=45),
        "posted_date": posted,
        "skill_tags": labels,
        "description": f"{title}: phát triển và vận hành sản phẩm cùng nhóm. Công nghệ: {', '.join(labels)}.",
        "requirements": f"Có kinh nghiệm hoặc đồ án với {', '.join(labels)}.",
        "benefits": "\n".join(f"- {e}" for e in benefits.values()),
        "is_active": active,
        "updated_ts": datetime(posted.year, posted.month, posted.day, 2, 0),
    }
    skill_rows = [
        {"job_uid": uid, "skill_id": f"joblens:{s}", "surface_form": LABEL[s], "field": "skill_tags", "span_start": i}
        for i, s in enumerate(skills)
    ]
    benefit_rows = [
        {"job_uid": uid, "benefit_group": g, "field": "benefits", "sentence_index": i, "sentence_text": e}
        for i, (g, e) in enumerate(benefits.items())
    ]
    return row, skill_rows, benefit_rows


def synthetic(rng: random.Random) -> list[tuple[dict, list[dict], list[dict]]]:
    out = []
    # tin cố định cho kịch bản chấp nhận: "Java Developer" của công ty "X" (mọi khía cạnh review < 10 câu)
    out.append(
        posting(
            source="synthetic",
            source_job_id="syn-x-001",
            title="Java Developer",
            company="X",
            locs=["HN"],
            smin=15 * 10**6,
            smax=25 * 10**6,
            level="fresher",
            skills=["java", "spring-boot", "mysql", "docker"],
            benefits={
                "luong": "Lương thỏa thuận theo năng lực",
                "can_bang_cuoc_song": "Làm việc hybrid 2 ngày mỗi tuần",
            },
            posted=date(2026, 11, 20),
        )
    )
    for i in range(N_SYNTHETIC):
        title, skills = TEMPLATES[i % len(TEMPLATES)]
        groups = [g for g in COMMON if rng.random() < 0.8] + rng.sample(RARE, rng.randint(0, 3))
        smin = rng.choice([None, 8, 12, 15, 20, 25, 30])
        out.append(
            posting(
                source=rng.choice(["synthetic-a", "synthetic-b"]),
                source_job_id=f"syn-{i:04d}",
                title=title,
                company=rng.choice(COMPANIES),
                locs=rng.sample(list(LOCATIONS), rng.choice([1, 1, 2])),
                smin=smin * 10**6 if smin else None,
                smax=(smin + rng.choice([5, 10, 15])) * 10**6 if smin else None,
                level=rng.choice(LEVELS),
                skills=skills,
                benefits={g: rng.choice(EVIDENCE[g]) for g in groups},
                posted=date(2026, 11, 28) - timedelta(days=rng.randint(0, 60)),
                active=i % 16 != 7,  # vài tin đã đóng để kiểm BR-01
            )
        )
    return out


def from_fixtures(path: Path) -> list[tuple[dict, list[dict], list[dict]]]:
    ids_by_label = {name.lower(): sid for sid, label, aliases in SKILLS for name in [label, *aliases]}
    loc_code = {v: k for k, v in LOCATIONS.items()}
    out = []
    for m in json.loads(path.read_text(encoding="utf-8")):
        p = m["payload"]
        skills = [
            ids_by_label[t.lower()].split(":", 1)[1] for t in p.get("skill_tags", []) if t.lower() in ids_by_label
        ]
        nums = [int(x) for x in re.findall(r"\d+", p.get("salary_text") or "")][:2]
        out.append(
            posting(
                source=m["source"],
                source_job_id=m["source_job_id"],
                title=p["title"],
                company=p.get("company_name") or "Không rõ",
                locs=[loc_code[x] for x in p.get("locations", []) if x in loc_code],
                smin=nums[0] * 10**6 if len(nums) == 2 else None,
                smax=nums[1] * 10**6 if len(nums) == 2 else None,
                level="fresher",
                skills=skills,
                benefits={},
                posted=date.fromisoformat(p.get("date_posted") or "2026-10-01"),
            )
        )
    return out


def aspects(companies: list[str], rng: random.Random) -> list[dict]:
    rows = []
    for name in companies:
        for a in ASPECTS:
            n = rng.randint(3, 9) if name == "X" else rng.randint(5, 40)
            pos = round(rng.uniform(0.3, 0.8), 2)
            neg = round(rng.uniform(0.05, 1 - pos), 2)
            rows.append(
                {
                    "company_key": slug(name),
                    "company_name": name,
                    "aspect": a,
                    "sentence_count": n,
                    "positive_share": pos,
                    "negative_share": neg,
                    "neutral_share": round(1 - pos - neg, 2),
                }
            )
    return rows


def write(con: duckdb.DuckDBPyConnection, name: str, ddl: str, rows: list[dict], out: Path) -> None:
    con.execute(f"CREATE OR REPLACE TABLE {name} ({ddl})")
    if rows:
        cols = list(rows[0])
        con.executemany(
            f"INSERT INTO {name} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
            [[r[c] for c in cols] for r in rows],
        )
    target = (out / f"{name}.parquet").as_posix().replace("'", "''")
    con.execute(f"COPY {name} TO '{target}' (FORMAT parquet)")


def build(out: Path, fixtures: Path | None = None) -> dict[str, int]:
    rng = random.Random(SEED)
    items = from_fixtures(fixtures or fixture_path("job_posting.v1")) + synthetic(rng)
    jobs = [r for r, _, _ in items]
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(":memory:")
    write(
        con,
        "job_postings",
        "job_uid VARCHAR, source VARCHAR, source_job_id VARCHAR, url VARCHAR, title VARCHAR, company_name VARCHAR, "
        "company_key VARCHAR, salary_text VARCHAR, salary_min_vnd BIGINT, salary_max_vnd BIGINT, "
        "salary_is_negotiable BOOLEAN, location_codes VARCHAR[], level_code VARCHAR, deadline DATE, posted_date DATE, "
        "skill_tags VARCHAR[], description VARCHAR, requirements VARCHAR, benefits VARCHAR, is_active BOOLEAN, "
        "updated_ts TIMESTAMP",
        jobs,
        out,
    )
    write(
        con,
        "job_skills",
        "job_uid VARCHAR, skill_id VARCHAR, surface_form VARCHAR, field VARCHAR, span_start INTEGER",
        [s for _, sk, _ in items for s in sk],
        out,
    )
    write(
        con,
        "job_benefits",
        "job_uid VARCHAR, benefit_group VARCHAR, field VARCHAR, sentence_index INTEGER, sentence_text VARCHAR",
        [b for _, _, bs in items for b in bs],
        out,
    )
    write(
        con,
        "dim_skill",
        "skill_id VARCHAR, label VARCHAR, aliases VARCHAR[]",
        [{"skill_id": s, "label": label, "aliases": al} for s, label, al in SKILLS],
        out,
    )
    write(
        con,
        "mart_company_aspect_sentiment",
        "company_key VARCHAR, company_name VARCHAR, aspect VARCHAR, sentence_count BIGINT, positive_share DOUBLE, "
        "negative_share DOUBLE, neutral_share DOUBLE",
        aspects(sorted({j["company_name"] for j in jobs}), rng),
        out,
    )
    return {"job_postings": len(jobs), "active": sum(j["is_active"] for j in jobs)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "sample_gold")
    ap.add_argument("--fixtures", type=Path, help="mặc định: fixture job_posting.v1 trong joblens-contracts")
    args = ap.parse_args()
    stats = build(args.out, args.fixtures)
    print(f"{stats['job_postings']} tin ({stats['active']} đang mở) → {args.out}")


if __name__ == "__main__":
    main()
