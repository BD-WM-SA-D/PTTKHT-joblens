"""UC004 – lập hồ sơ kỹ năng và nguyện vọng. Không lưu, không ghi log văn bản CV (ADR-app 0002, BR-06)."""

from __future__ import annotations

from api.clients.mining import FallbackMiningClient
from api.domain.models import MAX_PROFILE_SKILLS, MAX_WISHES, WISH_GROUPS, ProfileSkill, SkillCandidate
from api.repositories.base import ProfileRepository, SkillRepository
from api.services.errors import InvalidInput

MAX_TEXT = 20000
SOURCES = ("extracted", "manual")


class ProfileService:
    def __init__(self, mining: FallbackMiningClient, skills: SkillRepository, profiles: ProfileRepository) -> None:
        self._mining = mining
        self._skills = skills
        self._profiles = profiles

    def extract(self, text: str) -> tuple[list[SkillCandidate], str]:
        if not text.strip() or len(text) > MAX_TEXT:
            raise InvalidInput(f"Văn bản cần từ 1 đến {MAX_TEXT} ký tự")
        candidates, mode = self._mining.extract(text)
        # BR-07: chỉ đề xuất kỹ năng có trong danh mục (mining-service có thể trả mã joblens:<slug> lạ)
        known = self._skills.by_ids([c.skill_id for c in candidates])
        return [c for c in candidates if c.skill_id in known], mode

    def get_skills(self, user_id: str) -> list[ProfileSkill]:
        items = self._profiles.get_skills(user_id)
        labels = self._skills.by_ids([sid for sid, _ in items])
        return [
            ProfileSkill(skill_id=sid, label=labels[sid].label if sid in labels else sid, source=src)
            for sid, src in items
        ]

    def save_skills(self, user_id: str, items: list[tuple[str, str]]) -> list[ProfileSkill]:
        if len(items) > MAX_PROFILE_SKILLS:
            raise InvalidInput(f"Hồ sơ tối đa {MAX_PROFILE_SKILLS} kỹ năng")
        bad_src = {src for _, src in items} - set(SOURCES)
        if bad_src:
            raise InvalidInput("source chỉ nhận extracted hoặc manual")
        dedup = list(dict.fromkeys(items))
        ids = [sid for sid, _ in dedup]
        unknown = set(ids) - set(self._skills.by_ids(ids))
        if unknown:
            raise InvalidInput(f"Kỹ năng không có trong danh mục: {', '.join(sorted(unknown))}")
        self._profiles.save_skills(user_id, dedup)
        return self.get_skills(user_id)

    def get_preferences(self, user_id: str) -> list[str]:
        return self._profiles.get_preferences(user_id)

    def save_preferences(self, user_id: str, groups: list[str]) -> list[str]:
        validate_wishes(groups)
        self._profiles.save_preferences(user_id, groups)
        return groups


def validate_wishes(groups: list[str]) -> None:
    if len(groups) > MAX_WISHES:
        raise InvalidInput(f"Tối đa {MAX_WISHES} nguyện vọng")
    if len(set(groups)) != len(groups):
        raise InvalidInput("Nguyện vọng bị lặp")
    unknown = set(groups) - set(WISH_GROUPS)
    if unknown:
        raise InvalidInput(f"Nguyện vọng không hợp lệ: {', '.join(sorted(unknown))}")
