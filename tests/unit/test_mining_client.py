"""Client dịch vụ khai phá: từ điển, gọi HTTP, circuit breaker (NFR-03)."""

import httpx
import pytest

from api.clients.mining import DictionaryMiningClient, FallbackMiningClient, HttpMiningClient, MiningUnavailable
from api.domain.models import Skill


class FakeSkills:
    def all_skills(self):
        return [
            Skill(skill_id="joblens:spring", label="Spring"),
            Skill(skill_id="joblens:spring-boot", label="Spring Boot"),
            Skill(skill_id="joblens:csharp", label="C#"),
            Skill(skill_id="joblens:dotnet", label=".NET"),
            Skill(skill_id="joblens:java", label="Java"),
            Skill(skill_id="joblens:javascript", label="JavaScript", aliases=["JS"]),
        ]


def test_dictionary_handles_symbols_and_longest_match():
    got = DictionaryMiningClient(FakeSkills()).extract("Dùng C#, .NET và Spring Boot; biết js")
    ids = [c.skill_id for c in got]
    # "Spring" cũng là tiền tố của "Spring Boot" nên vẫn được đề xuất; người dùng bỏ chọn được (UC004 bước 5)
    assert [i for i in ids if i != "joblens:spring"] == [
        "joblens:csharp",
        "joblens:dotnet",
        "joblens:spring-boot",
        "joblens:javascript",
    ]


def test_dictionary_does_not_match_inside_words():
    got = DictionaryMiningClient(FakeSkills()).extract("JavaScript developer")
    assert [c.skill_id for c in got] == ["joblens:javascript"]  # không ra "Java"


def _http(handler) -> HttpMiningClient:
    return HttpMiningClient("http://m.test", transport=httpx.MockTransport(handler))


def test_http_recommend_sends_preferences():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["body"] = req.content
        return httpx.Response(200, json={"items": [], "strategy": "stub", "model_version": "x"})

    _http(handler).recommend(["joblens:java"], ["thiet_bi"], 10)
    assert b'"preferred_benefits":["thiet_bi"]' in seen["body"].replace(b" ", b"")


def test_http_errors_become_unavailable():
    with pytest.raises(MiningUnavailable):
        _http(lambda req: httpx.Response(500, json={"error": "x"})).extract("Java")

    def timeout(req):
        raise httpx.ReadTimeout("chậm", request=req)

    with pytest.raises(MiningUnavailable):
        _http(timeout).extract("Java")


def test_fallback_opens_circuit_then_retries_later():
    now = [0.0]
    calls = []

    def handler(req):
        calls.append(1)
        raise httpx.ConnectError("tắt", request=req)

    fb = FallbackMiningClient(
        _http(handler), DictionaryMiningClient(FakeSkills()), open_seconds=30, clock=lambda: now[0]
    )
    cands, mode = fb.extract("Java")
    assert mode == "simple" and [c.label for c in cands] == ["Java"]
    fb.extract("Java")
    assert len(calls) == 1  # mạch mở: không gọi lại dịch vụ trong 30 giây
    now[0] = 31
    fb.extract("Java")
    assert len(calls) == 2


def test_fallback_without_primary_is_simple():
    fb = FallbackMiningClient(None, DictionaryMiningClient(FakeSkills()))
    assert fb.extract("Java")[1] == "simple"
    with pytest.raises(MiningUnavailable):
        fb.recommend(["joblens:java"], [], 10)
