"""Entity của cổng (lớp E trong ECB). Dùng chung làm kiểu dữ liệu trả về của API."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

# Nhóm đãi ngộ theo bảng silver.job_benefits (contract nháp, joblens PR #2)
BENEFIT_GROUPS = (
    "luong",
    "thuong",
    "bao_hiem",
    "nghi_phep_team",
    "dao_tao",
    "phu_cap",
    "thiet_bi",
    "can_bang_cuoc_song",
    "thang_tien",
    "moi_truong_van_hoa",
    "phuc_loi_khac",
)
# Nhóm được chọn làm nguyện vọng (ADR-app 0003, BR-18)
WISH_GROUPS = ("can_bang_cuoc_song", "thiet_bi", "thang_tien", "phu_cap", "dao_tao")
MAX_WISHES = 5
MAX_PROFILE_SKILLS = 50
MIN_ASPECT_SENTENCES = 10  # BR-04


class Skill(BaseModel):
    skill_id: str
    label: str
    aliases: list[str] = Field(default_factory=list)


class BenefitEvidence(BaseModel):
    benefit_group: str
    evidence: str


class JobSummary(BaseModel):
    job_uid: str
    title: str
    company_name: str | None = None
    company_key: str | None = None
    source: str
    location_codes: list[str] = Field(default_factory=list)
    salary_text: str | None = None
    salary_min_vnd: int | None = None
    salary_max_vnd: int | None = None
    top_skills: list[str] = Field(default_factory=list)
    benefit_groups: list[str] = Field(default_factory=list)


class JobSkill(BaseModel):
    skill_id: str
    label: str
    matched: bool | None = None  # None khi không có hồ sơ


class JobBenefit(BenefitEvidence):
    wished: bool | None = None  # None khi không có nguyện vọng


class AspectScore(BaseModel):
    aspect: str
    sentence_count: int
    positive_share: float | None
    negative_share: float | None
    enough_data: bool


class CompanyAspects(BaseModel):
    company_key: str
    company_name: str | None = None
    aspects: list[AspectScore]


class JobDetail(JobSummary):
    url: str | None = None
    description: str | None = None
    requirements: str | None = None
    benefits_text: str | None = None
    deadline: date | None = None
    is_active: bool = True
    skills: list[JobSkill] = Field(default_factory=list)
    benefits: list[JobBenefit] = Field(default_factory=list)
    company_aspects: CompanyAspects | None = None


class SkillCandidate(BaseModel):
    skill_id: str
    label: str
    surface_form: str


class ProfileSkill(BaseModel):
    skill_id: str
    label: str
    source: str  # extracted | manual


class Recommendation(BaseModel):
    job: JobSummary
    score: float
    matched_skill_ids: list[str]
    missing_skill_ids: list[str]
    matched_benefits: list[BenefitEvidence] = Field(default_factory=list)


class User(BaseModel):
    user_id: str
    email: str
    password_hash: str
    role: str = "member"
    created_at: datetime


class SearchQuery(BaseModel):
    q: str
    location: str | None = None
    level: str | None = None
    skills: list[str] = Field(default_factory=list)
    benefits: list[str] = Field(default_factory=list)
    min_salary: int | None = None
    page: int = 1
    page_size: int = 20
