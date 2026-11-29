"""Client dịch vụ khai phá theo hợp đồng `mining.v1` (repo joblens, schemas/api/mining.v1.yaml).

- `HttpMiningClient`: gọi mining-service thật, timeout 3 giây (NFR-02).
- `DictionaryMiningClient`: đường lùi – trích kỹ năng bằng từ điển `gold.dim_skill` (label + aliases); không gợi ý
  được (RecommendationService chuyển sang đếm kỹ năng trùng).
- `FallbackMiningClient`: mẫu circuit breaker. Lỗi hoặc quá hạn → dùng đường lùi và "mở mạch" 30 giây, trong thời
  gian đó không gọi dịch vụ thật nữa (NFR-03). `mode` trả về cho biết đã dùng `model` hay `simple`.

Văn bản người dùng gửi chỉ đi qua bộ nhớ, không ghi log (ADR-app 0002).
"""

from __future__ import annotations

import re
import time
from typing import Protocol

import httpx

from api.domain.models import SkillCandidate
from api.repositories.base import SkillRepository


class MiningUnavailable(Exception):
    """Dịch vụ khai phá không dùng được (không cấu hình, lỗi, quá hạn, trả sai dạng)."""


class MiningClient(Protocol):
    def extract(self, text: str) -> list[SkillCandidate]: ...

    def recommend(self, skill_ids: list[str], wishes: list[str], k: int) -> list[dict]:
        """Danh sách item theo `RecommendResponse.items` của mining.v1; ném MiningUnavailable khi không dùng được."""


class HttpMiningClient:
    def __init__(self, base_url: str, timeout_s: float = 3.0, transport: httpx.BaseTransport | None = None) -> None:
        self._http = httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout_s, transport=transport)

    def _post(self, path: str, body: dict) -> dict:
        try:
            r = self._http.post(path, json=body)
        except httpx.HTTPError as e:  # gồm cả quá hạn
            raise MiningUnavailable(type(e).__name__) from None
        if r.status_code != 200:
            raise MiningUnavailable(f"HTTP {r.status_code}")
        return r.json()

    def extract(self, text: str) -> list[SkillCandidate]:
        body = self._post("/v1/skills:extract", {"text": text})
        out, seen = [], set()
        for s in body.get("skills", []):
            if s["skill_id"] not in seen:
                seen.add(s["skill_id"])
                out.append(SkillCandidate(skill_id=s["skill_id"], label=s["label"], surface_form=s["surface_form"]))
        return out

    def recommend(self, skill_ids: list[str], wishes: list[str], k: int) -> list[dict]:
        body: dict = {"skill_ids": skill_ids[:50], "k": k}
        if wishes:
            body["preferred_benefits"] = wishes
        return self._post("/v1/recommend", body).get("items", [])


class DictionaryMiningClient:
    def __init__(self, skills: SkillRepository) -> None:
        self._skills = skills
        self._patterns: list[tuple[re.Pattern, str, str]] | None = None

    def _compile(self) -> list[tuple[re.Pattern, str, str]]:
        if self._patterns is None:
            pats = []
            for s in self._skills.all_skills():
                for name in {s.label, *s.aliases}:
                    # ranh giới "từ" có tính các ký tự hay gặp trong tên kỹ năng: C++, C#, .NET, Node.js
                    rx = re.compile(rf"(?<![\w+#.]){re.escape(name)}(?![\w+#])", re.IGNORECASE)
                    pats.append((rx, s.skill_id, s.label))
            # cụm dài trước để "Spring Boot" thắng "Spring"
            self._patterns = sorted(pats, key=lambda p: -len(p[0].pattern))
        return self._patterns

    def extract(self, text: str) -> list[SkillCandidate]:
        found: dict[str, tuple[int, SkillCandidate]] = {}
        for rx, sid, label in self._compile():
            m = rx.search(text)
            if m and (sid not in found or m.start() < found[sid][0]):
                found[sid] = (m.start(), SkillCandidate(skill_id=sid, label=label, surface_form=m.group()))
        return [c for _, c in sorted(found.values(), key=lambda x: x[0])]

    def recommend(self, skill_ids: list[str], wishes: list[str], k: int) -> list[dict]:
        raise MiningUnavailable("từ điển không gợi ý được")


class FallbackMiningClient:
    def __init__(
        self,
        primary: MiningClient | None,
        fallback: DictionaryMiningClient,
        open_seconds: float = 30.0,
        clock=time.monotonic,
    ) -> None:
        self._primary = primary
        self._fallback = fallback
        self._open_seconds = open_seconds
        self._clock = clock
        self._open_until = 0.0

    @property
    def available(self) -> bool:
        return self._primary is not None and self._clock() >= self._open_until

    def _trip(self) -> None:
        self._open_until = self._clock() + self._open_seconds

    def extract(self, text: str) -> tuple[list[SkillCandidate], str]:
        if self.available:
            try:
                return self._primary.extract(text), "model"
            except MiningUnavailable:
                self._trip()
        return self._fallback.extract(text), "simple"

    def recommend(self, skill_ids: list[str], wishes: list[str], k: int) -> list[dict]:
        if not self.available:
            raise MiningUnavailable("mạch đang mở hoặc chưa cấu hình")
        try:
            return self._primary.recommend(skill_ids, wishes, k)
        except MiningUnavailable:
            self._trip()
            raise
