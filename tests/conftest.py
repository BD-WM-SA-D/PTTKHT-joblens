"""Fixture dùng chung: gold mẫu sinh vào thư mục tạm, mining-service giả, ứng dụng ráp sẵn.

Không cần Trino, Kafka, PostgreSQL hay mining-service thật (NFR-07).
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from api.clients.mining import DictionaryMiningClient, HttpMiningClient
from api.deps import Container, build_container
from api.main import create_app
from api.repositories.duckdb_gold import DuckDbGold
from api.settings import Settings
from scripts.make_sample_gold import build

TEST_JWT_KEY = "k" * 32  # khóa giả chỉ dùng trong test; đủ 32 byte để PyJWT không cảnh báo


@pytest.fixture(scope="session")
def gold_dir(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("sample_gold")
    build(out)
    return out


class FakeMiningService:
    """Bản giả của mining-service theo hợp đồng mining.v1 0.2.0, chạy trong bộ nhớ qua httpx.MockTransport.

    `down = True` giả lập dịch vụ tắt (lỗi kết nối) để thử đường lùi.
    """

    def __init__(self, gold: DuckDbGold) -> None:
        self.down = False
        self.calls: Counter[str] = Counter()
        self._gold = gold
        self._dict = DictionaryMiningClient(gold)

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.down:
            raise httpx.ConnectError("mining-service tắt", request=request)
        self.calls[request.url.path] += 1
        body = json.loads(request.content)
        if request.url.path == "/v1/skills:extract":
            skills = [
                {**c.model_dump(), "start": 0, "end": 0, "confidence": 0.8} for c in self._dict.extract(body["text"])
            ]
            return httpx.Response(200, json={"skills": skills, "model_version": "fake"})
        if request.url.path == "/v1/recommend":
            index = self._gold.active_job_skills()
            profile, wishes = set(body["skill_ids"]), body.get("preferred_benefits", [])
            ben = self._gold.benefits_of(list(index))
            items = []
            for uid, req in index.items():
                if req & profile:
                    have = ben.get(uid, {})
                    share = sum(w in have for w in wishes) / len(wishes) if wishes else 0.0
                    items.append(
                        {
                            "job_uid": uid,
                            "score": len(req & profile) + 0.3 * share,
                            "matched_skill_ids": sorted(req & profile),
                            "missing_skill_ids": sorted(req - profile),
                            "matched_benefits": [
                                {"benefit_group": w, "evidence": have[w]} for w in wishes if w in have
                            ],
                        }
                    )
            items.sort(key=lambda i: (-i["score"], i["job_uid"]))
            return httpx.Response(
                200, json={"items": items[: body.get("k", 10)], "strategy": "stub", "model_version": "fake"}
            )
        return httpx.Response(404, json={"error": "không có"})


@pytest.fixture
def gold(gold_dir) -> DuckDbGold:
    return DuckDbGold(gold_dir)


@pytest.fixture
def mining(gold) -> FakeMiningService:
    return FakeMiningService(gold)


@pytest.fixture
def container(gold_dir, gold, mining) -> Container:
    primary = HttpMiningClient("http://mining.test", transport=httpx.MockTransport(mining.handler))
    return build_container(
        Settings(gold_dir=gold_dir, jwt_secret=TEST_JWT_KEY),
        gold=gold,
        mining_primary=primary,
    )


@pytest.fixture
def client(container) -> TestClient:
    return TestClient(create_app(container=container))


@pytest.fixture
def offline_client(gold_dir, gold) -> TestClient:
    """Ứng dụng không cấu hình mining-service: đường lùi từ đầu (như chạy local không có JOBLENS_MINING_URL)."""
    c = build_container(Settings(gold_dir=gold_dir, jwt_secret=TEST_JWT_KEY), gold=gold)
    return TestClient(create_app(container=c))


def register(client: TestClient, email: str = "minh@example.invalid", password: str = "matkhau123") -> dict:
    r = client.post("/api/auth/register", json={"email": email, "password": password})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
