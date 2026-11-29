"""UC012: chiến lược mô hình (mining-service) và đường lùi đếm kỹ năng trùng."""

from api.services.recommendations import SkillOverlapStrategy
from tests.conftest import register


def _profile(client, skills, wishes=()):
    h = register(client)
    client.put("/api/profile/skills", json={"skills": [{"skill_id": s} for s in skills]}, headers=h)
    client.put("/api/profile/preferences", json={"benefit_groups": list(wishes)}, headers=h)
    return h


def test_model_mode_passes_wishes_and_evidence(client, mining):
    h = _profile(client, ["joblens:java"], ["can_bang_cuoc_song"])
    body = client.get("/api/recommendations", headers=h).json()
    assert body["mode"] == "model" and mining.calls["/v1/recommend"] == 1
    first = body["items"][0]
    assert first["matched_benefits"][0]["benefit_group"] == "can_bang_cuoc_song"
    assert all(i["matched_skill_ids"] for i in body["items"])  # BR-09


def test_fallback_when_mining_down(client, mining):
    mining.down = True
    h = _profile(client, ["joblens:java", "joblens:sql"])
    body = client.get("/api/recommendations", headers=h).json()
    assert body["mode"] == "simple"
    counts = [len(i["matched_skill_ids"]) for i in body["items"]]
    assert counts == sorted(counts, reverse=True) and counts[0] == 2


def test_override_wishes_by_query(client):
    h = _profile(client, ["joblens:java"])
    body = client.get("/api/recommendations", params={"benefits": "can_bang_cuoc_song"}, headers=h).json()
    assert body["items"][0]["matched_benefits"]
    assert client.get("/api/recommendations", params={"benefits": "luong"}, headers=h).status_code == 400


def test_overlap_tie_break_by_wishes():
    class Jobs:
        def active_job_skills(self):
            return {"a": {"java"}, "b": {"java"}, "c": {"python"}}

        def benefits_of(self, uids):
            return {"b": {"thiet_bi": "Cấp laptop"}}

    ranked = SkillOverlapStrategy(Jobs()).rank({"java"}, ["thiet_bi"], 10)
    assert [r[0] for r in ranked] == ["b", "a"]  # hòa 1 kỹ năng: tin có nguyện vọng lên trước; "c" không khớp → bỏ
