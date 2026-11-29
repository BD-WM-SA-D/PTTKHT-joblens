"""UC001 (tìm kiếm), UC011 (chi tiết tin), UC005 (đánh giá công ty)."""

from __future__ import annotations

from api.domain.models import BENEFIT_GROUPS, CompanyAspects, JobDetail, JobSummary, SearchQuery
from api.repositories.base import CompanyRepository, JobRepository, ProfileRepository
from api.services.errors import InvalidInput, NotFound

MAX_PAGE_SIZE = 50


class JobService:
    def __init__(self, jobs: JobRepository, companies: CompanyRepository, profiles: ProfileRepository) -> None:
        self._jobs = jobs
        self._companies = companies
        self._profiles = profiles

    def search(self, query: SearchQuery) -> tuple[list[JobSummary], int]:
        if not 1 <= len(query.q.strip()) <= 200:
            raise InvalidInput("Từ khóa cần từ 1 đến 200 ký tự")
        unknown = set(query.benefits) - set(BENEFIT_GROUPS)
        if unknown:
            raise InvalidInput(f"Nhóm đãi ngộ không hợp lệ: {', '.join(sorted(unknown))}")
        if query.page < 1 or not 1 <= query.page_size <= MAX_PAGE_SIZE:
            raise InvalidInput(f"page ≥ 1, page_size từ 1 đến {MAX_PAGE_SIZE}")
        return self._jobs.search(query)

    def detail(self, job_uid: str, user_id: str | None = None) -> JobDetail:
        job = self._jobs.get(job_uid)
        if job is None:
            raise NotFound("Không tìm thấy tin")
        if user_id:
            have = {sid for sid, _ in self._profiles.get_skills(user_id)}
            if have:
                for s in job.skills:
                    s.matched = s.skill_id in have
            wishes = set(self._profiles.get_preferences(user_id))
            if wishes:
                for b in job.benefits:
                    b.wished = b.benefit_group in wishes
        if job.company_key:
            aspects = self._companies.aspects(job.company_key)
            # UC011 4a: không khía cạnh nào đủ 10 câu → "Chưa đủ dữ liệu đánh giá" (company_aspects = None)
            if aspects and any(a.enough_data for a in aspects.aspects):
                job.company_aspects = aspects
        return job

    def company_aspects(self, company_key: str) -> CompanyAspects:
        aspects = self._companies.aspects(company_key)
        if aspects is None:
            raise NotFound("Không tìm thấy công ty")
        return aspects
