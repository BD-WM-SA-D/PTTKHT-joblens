"""Đọc gold mẫu (Parquet sinh bởi scripts/make_sample_gold.py) bằng DuckDB – chạy local không cần Trino (NFR-07).

Tên bảng và cột giống contract trong repo joblens (silver.job_postings, silver.job_skills, silver.job_benefits,
gold.dim_skill, gold.mart_company_aspect_sentiment), nên `TrinoGold` (việc C6) dùng lại được phần lớn câu SQL.
"""

from __future__ import annotations

import threading
from pathlib import Path

import duckdb

from api.domain.models import (
    MIN_ASPECT_SENTENCES,
    AspectScore,
    CompanyAspects,
    JobBenefit,
    JobDetail,
    JobSkill,
    JobSummary,
    SearchQuery,
    Skill,
)

TABLES = ("job_postings", "job_skills", "job_benefits", "dim_skill", "mart_company_aspect_sentiment")
SUMMARY_COLS = (
    "job_uid, title, company_name, company_key, source, location_codes, salary_text, salary_min_vnd, salary_max_vnd"
)


class GoldNotFound(RuntimeError):
    pass


class DuckDbGold:
    """Cài đặt JobRepository, SkillRepository, CompanyRepository trên gold mẫu."""

    def __init__(self, gold_dir: Path) -> None:
        missing = [t for t in TABLES if not (gold_dir / f"{t}.parquet").exists()]
        if missing:
            raise GoldNotFound(
                f"Thiếu gold mẫu trong {gold_dir}: {', '.join(missing)}. "
                "Chạy: uv run python scripts/make_sample_gold.py"
            )
        self._con = duckdb.connect(":memory:")
        for t in TABLES:
            path = (gold_dir / f"{t}.parquet").as_posix().replace("'", "''")
            self._con.execute(f"CREATE VIEW {t} AS SELECT * FROM read_parquet('{path}')")
        self._lock = threading.Lock()

    def _rows(self, sql: str, params: list | None = None) -> list[dict]:
        with self._lock:  # một kết nối DuckDB dùng chung; khóa để an toàn khi nhiều request
            cur = self._con.execute(sql, params or [])
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]

    # ---------- JobRepository ----------

    def search(self, query: SearchQuery) -> tuple[list[JobSummary], int]:
        where, params = ["p.is_active"], []
        for token in query.q.lower().split():
            like = f"%{token}%"
            where.append(
                "(lower(p.title) LIKE ? OR lower(array_to_string(p.skill_tags, ' ')) LIKE ?"
                " OR lower(coalesce(p.description, '')) LIKE ?)"
            )
            params += [like, like, like]
        if query.location:
            where.append("list_contains(p.location_codes, ?)")
            params.append(query.location)
        if query.level:
            where.append("p.level_code = ?")
            params.append(query.level)
        if query.min_salary:
            where.append("p.salary_max_vnd >= ?")
            params.append(query.min_salary)
        for sid in query.skills:
            where.append("EXISTS (SELECT 1 FROM job_skills s WHERE s.job_uid = p.job_uid AND s.skill_id = ?)")
            params.append(sid)
        for group in query.benefits:  # BR-17: phải có mọi nhóm đã chọn
            where.append("EXISTS (SELECT 1 FROM job_benefits b WHERE b.job_uid = p.job_uid AND b.benefit_group = ?)")
            params.append(group)
        cond = " AND ".join(where)
        total = self._rows(f"SELECT count(*) AS n FROM job_postings p WHERE {cond}", params)[0]["n"]
        first = query.q.lower().split()[0] if query.q.split() else ""
        rows = self._rows(
            f"SELECT {SUMMARY_COLS} FROM job_postings p WHERE {cond} "
            "ORDER BY (lower(p.title) LIKE ?) DESC, p.posted_date DESC NULLS LAST, p.job_uid "
            "LIMIT ? OFFSET ?",
            [*params, f"%{first}%", query.page_size, (query.page - 1) * query.page_size],
        )
        return self._summaries_from_rows(rows), total

    def get(self, job_uid: str) -> JobDetail | None:
        rows = self._rows(
            f"SELECT {SUMMARY_COLS}, url, description, requirements, benefits, deadline, is_active "
            "FROM job_postings WHERE job_uid = ?",
            [job_uid],
        )
        if not rows:
            return None
        r = rows[0]
        summary = self._summaries_from_rows([r])[0]
        skills = self._rows(
            "SELECT DISTINCT s.skill_id, coalesce(d.label, s.surface_form) AS label FROM job_skills s "
            "LEFT JOIN dim_skill d USING (skill_id) WHERE s.job_uid = ? ORDER BY label",
            [job_uid],
        )
        return JobDetail(
            **summary.model_dump(),
            url=r["url"],
            description=r["description"],
            requirements=r["requirements"],
            benefits_text=r["benefits"],
            deadline=r["deadline"],
            is_active=r["is_active"],
            skills=[JobSkill(skill_id=s["skill_id"], label=s["label"]) for s in skills],
            benefits=[
                JobBenefit(benefit_group=g, evidence=e) for g, e in self.benefits_of([job_uid]).get(job_uid, {}).items()
            ],
        )

    def summaries(self, job_uids: list[str]) -> dict[str, JobSummary]:
        if not job_uids:
            return {}
        rows = self._rows(
            f"SELECT {SUMMARY_COLS} FROM job_postings WHERE is_active AND list_contains(?, job_uid)", [job_uids]
        )
        return {s.job_uid: s for s in self._summaries_from_rows(rows)}

    def active_job_skills(self) -> dict[str, set[str]]:
        rows = self._rows(
            "SELECT s.job_uid, list(DISTINCT s.skill_id) AS ids FROM job_skills s "
            "JOIN job_postings p USING (job_uid) WHERE p.is_active GROUP BY s.job_uid"
        )
        return {r["job_uid"]: set(r["ids"]) for r in rows}

    def benefits_of(self, job_uids: list[str]) -> dict[str, dict[str, str]]:
        if not job_uids:
            return {}
        rows = self._rows(
            "SELECT job_uid, benefit_group, "
            "arg_min(sentence_text, field || lpad(sentence_index::VARCHAR, 6, '0')) AS ev "
            "FROM job_benefits WHERE list_contains(?, job_uid) "
            "GROUP BY job_uid, benefit_group ORDER BY benefit_group",
            [job_uids],
        )
        out: dict[str, dict[str, str]] = {}
        for r in rows:
            out.setdefault(r["job_uid"], {})[r["benefit_group"]] = r["ev"]
        return out

    def _summaries_from_rows(self, rows: list[dict]) -> list[JobSummary]:
        uids = [r["job_uid"] for r in rows]
        if not uids:
            return []
        top = {
            r["job_uid"]: r["labels"]
            for r in self._rows(
                "SELECT s.job_uid, list(DISTINCT coalesce(d.label, s.surface_form) "
                "ORDER BY coalesce(d.label, s.surface_form)) AS labels "
                "FROM job_skills s LEFT JOIN dim_skill d USING (skill_id) "
                "WHERE list_contains(?, s.job_uid) GROUP BY s.job_uid",
                [uids],
            )
        }
        groups = {j: sorted(g) for j, g in self.benefits_of(uids).items()}
        return [
            JobSummary(
                **{k: r[k] for k in SUMMARY_COLS.replace(" ", "").split(",")},
                top_skills=(top.get(r["job_uid"]) or [])[:5],
                benefit_groups=groups.get(r["job_uid"], []),
            )
            for r in rows
        ]

    # ---------- SkillRepository ----------

    def all_skills(self) -> list[Skill]:
        return [Skill(**r) for r in self._rows("SELECT skill_id, label, aliases FROM dim_skill ORDER BY label")]

    def by_ids(self, skill_ids: list[str]) -> dict[str, Skill]:
        if not skill_ids:
            return {}
        rows = self._rows(
            "SELECT skill_id, label, aliases FROM dim_skill WHERE list_contains(?, skill_id)", [skill_ids]
        )
        return {r["skill_id"]: Skill(**r) for r in rows}

    # ---------- CompanyRepository ----------

    def aspects(self, company_key: str) -> CompanyAspects | None:
        rows = self._rows(
            "SELECT company_name, aspect, sentence_count, positive_share, negative_share "
            "FROM mart_company_aspect_sentiment WHERE company_key = ? ORDER BY aspect",
            [company_key],
        )
        if not rows:
            return None
        aspects = []
        for r in rows:
            ok = r["sentence_count"] >= MIN_ASPECT_SENTENCES
            aspects.append(
                AspectScore(
                    aspect=r["aspect"],
                    sentence_count=r["sentence_count"],
                    positive_share=r["positive_share"] if ok else None,
                    negative_share=r["negative_share"] if ok else None,
                    enough_data=ok,
                )
            )
        return CompanyAspects(company_key=company_key, company_name=rows[0]["company_name"], aspects=aspects)
