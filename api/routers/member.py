"""Boundary cho thành viên: hồ sơ kỹ năng và nguyện vọng (UC004), gợi ý (UC012). Cần token."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from api.deps import Container, container, current_user
from api.domain.models import ProfileSkill, Recommendation, SkillCandidate

router = APIRouter(prefix="/api")


class ExtractIn(BaseModel):
    # giới hạn kiểm ở service để thông điệp lỗi thống nhất; ở đây chỉ chặn body quá lớn
    text: str = Field(max_length=100_000)


class ExtractOut(BaseModel):
    candidates: list[SkillCandidate]
    mode: Literal["model", "simple"]


class SkillIn(BaseModel):
    skill_id: str
    source: str = "manual"


class SkillsIn(BaseModel):
    skills: list[SkillIn]


class SkillsOut(BaseModel):
    skills: list[ProfileSkill]


class PreferencesIO(BaseModel):
    benefit_groups: list[str]


class RecommendationsOut(BaseModel):
    items: list[Recommendation]
    mode: Literal["model", "simple"]


@router.post("/profile/skills/extract")
def extract_skills(
    body: ExtractIn, user_id: str = Depends(current_user), c: Container = Depends(container)
) -> ExtractOut:
    candidates, mode = c.profile.extract(body.text)
    return ExtractOut(candidates=candidates, mode=mode)


@router.get("/profile/skills")
def get_skills(user_id: str = Depends(current_user), c: Container = Depends(container)) -> SkillsOut:
    return SkillsOut(skills=c.profile.get_skills(user_id))


@router.put("/profile/skills")
def put_skills(body: SkillsIn, user_id: str = Depends(current_user), c: Container = Depends(container)) -> SkillsOut:
    return SkillsOut(skills=c.profile.save_skills(user_id, [(s.skill_id, s.source) for s in body.skills]))


@router.get("/profile/preferences")
def get_preferences(user_id: str = Depends(current_user), c: Container = Depends(container)) -> PreferencesIO:
    return PreferencesIO(benefit_groups=c.profile.get_preferences(user_id))


@router.put("/profile/preferences")
def put_preferences(
    body: PreferencesIO, user_id: str = Depends(current_user), c: Container = Depends(container)
) -> PreferencesIO:
    return PreferencesIO(benefit_groups=c.profile.save_preferences(user_id, body.benefit_groups))


@router.get("/recommendations")
def recommendations(
    k: int = 10,
    benefits: list[str] | None = Query(default=None, description="ghi đè nguyện vọng đã lưu để thử nhanh"),
    user_id: str = Depends(current_user),
    c: Container = Depends(container),
) -> RecommendationsOut:
    items, mode = c.recommendations.recommend(user_id, k, benefits)
    return RecommendationsOut(items=items, mode=mode)
