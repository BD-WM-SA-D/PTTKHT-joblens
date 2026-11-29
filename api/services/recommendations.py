"""UC012 – gợi ý việc làm (mẫu Strategy).

- ModelStrategy: gọi mining-service `POST /v1/recommend` kèm `preferred_benefits` (mining.v1 0.2.0).
- SkillOverlapStrategy (đường lùi, UC012 3a): đếm kỹ năng trùng giữa hồ sơ và tin đang mở; hòa thì tin có nhiều
  nguyện vọng khớp hơn đứng trước, rồi theo job_uid để kết quả ổn định. Chỉ tin có ≥ 1 kỹ năng khớp (BR-09).
"""

from __future__ import annotations

from api.clients.mining import FallbackMiningClient, MiningUnavailable
from api.domain.models import BenefitEvidence, Recommendation
from api.repositories.base import JobRepository, ProfileRepository
from api.services.errors import Conflict, InvalidInput
from api.services.profile import validate_wishes

MAX_K = 50


class SkillOverlapStrategy:
    def __init__(self, jobs: JobRepository) -> None:
        self._jobs = jobs

    def rank(self, skills: set[str], wishes: list[str], k: int) -> list[tuple[str, float, set[str], set[str]]]:
        index = self._jobs.active_job_skills()
        candidates = {uid: req & skills for uid, req in index.items() if req & skills}
        ben = self._jobs.benefits_of(list(candidates)) if wishes else {}
        order = sorted(
            candidates,
            key=lambda uid: (-len(candidates[uid]), -sum(w in ben.get(uid, {}) for w in wishes), uid),
        )
        return [(uid, float(len(candidates[uid])), candidates[uid], index[uid] - skills) for uid in order[:k]]


class RecommendationService:
    def __init__(self, mining: FallbackMiningClient, jobs: JobRepository, profiles: ProfileRepository) -> None:
        self._mining = mining
        self._jobs = jobs
        self._profiles = profiles
        self._overlap = SkillOverlapStrategy(jobs)

    def recommend(self, user_id: str, k: int = 10, wishes: list[str] | None = None) -> tuple[list[Recommendation], str]:
        if not 1 <= k <= MAX_K:
            raise InvalidInput(f"k từ 1 đến {MAX_K}")
        skills = [sid for sid, _ in self._profiles.get_skills(user_id)]
        if not skills:
            raise Conflict("Chưa có hồ sơ kỹ năng")  # UC012 2a: Web dẫn tới trang Hồ sơ
        if wishes is None:
            wishes = self._profiles.get_preferences(user_id)
        validate_wishes(wishes)

        try:
            items = self._mining.recommend(skills, wishes, k)
            ranked = [
                (
                    i["job_uid"],
                    float(i["score"]),
                    set(i["matched_skill_ids"]),
                    set(i["missing_skill_ids"]),
                    i.get("matched_benefits") or [],
                )
                for i in items
            ]
            mode = "model"
        except MiningUnavailable:
            ranked = [(*r, None) for r in self._overlap.rank(set(skills), wishes, k)]
            mode = "simple"

        uids = [r[0] for r in ranked]
        summaries = self._jobs.summaries(uids)  # bỏ tin đã đóng hoặc không còn trong lakehouse (BR-01)
        evidence = self._jobs.benefits_of(uids) if wishes else {}
        out = []
        for uid, score, matched, missing, model_benefits in ranked:
            if uid not in summaries:
                continue
            if model_benefits is not None:
                benefits = [BenefitEvidence(**b) for b in model_benefits]
            else:
                ev = evidence.get(uid, {})
                benefits = [BenefitEvidence(benefit_group=w, evidence=ev[w]) for w in wishes if w in ev]
            out.append(
                Recommendation(
                    job=summaries[uid],
                    score=round(score, 4),
                    matched_skill_ids=sorted(matched),
                    missing_skill_ids=sorted(missing),
                    matched_benefits=benefits,
                )
            )
        return out, mode
