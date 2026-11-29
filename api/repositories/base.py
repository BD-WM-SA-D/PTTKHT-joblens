"""Giao diện Repository (mẫu Repository + Adapter). Service chỉ phụ thuộc các giao diện này.

Bản cài đặt:
- Lakehouse (chỉ đọc): `duckdb_gold.DuckDbGold` đọc gold mẫu; `TrinoGold` khi có JOBLENS_TRINO_URL (việc C6).
- CSDL ứng dụng (ghi): `memory_store.*` khi chạy local; bản PostgreSQL khi có JOBLENS_DATABASE_URL (việc C2, C3).
"""

from __future__ import annotations

from typing import Protocol

from api.domain.models import CompanyAspects, JobDetail, JobSummary, SearchQuery, Skill, User


class JobRepository(Protocol):
    def search(self, query: SearchQuery) -> tuple[list[JobSummary], int]: ...

    def get(self, job_uid: str) -> JobDetail | None:
        """Chi tiết tin; các cờ matched/wished để None (service điền)."""

    def summaries(self, job_uids: list[str]) -> dict[str, JobSummary]:
        """Tóm tắt các tin **đang mở** trong danh sách; tin không có hoặc đã đóng bị bỏ."""

    def active_job_skills(self) -> dict[str, set[str]]:
        """job_uid → skill_id của mọi tin đang mở (đường lùi gợi ý)."""

    def benefits_of(self, job_uids: list[str]) -> dict[str, dict[str, str]]:
        """job_uid → {nhóm đãi ngộ → câu bằng chứng đầu tiên}."""


class SkillRepository(Protocol):
    def all_skills(self) -> list[Skill]: ...

    def by_ids(self, skill_ids: list[str]) -> dict[str, Skill]: ...


class CompanyRepository(Protocol):
    def aspects(self, company_key: str) -> CompanyAspects | None: ...


class UserRepository(Protocol):
    def add(self, user: User) -> None:
        """Ném `DuplicateEmail` nếu email đã có."""

    def by_email(self, email: str) -> User | None: ...


class ProfileRepository(Protocol):
    def get_skills(self, user_id: str) -> list[tuple[str, str]]:
        """[(skill_id, source)]; rỗng nếu chưa có hồ sơ."""

    def save_skills(self, user_id: str, skills: list[tuple[str, str]]) -> None: ...

    def get_preferences(self, user_id: str) -> list[str]: ...

    def save_preferences(self, user_id: str, groups: list[str]) -> None: ...


class DuplicateEmail(Exception):
    pass
