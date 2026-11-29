"""Kiểm thử API qua TestClient trên gold mẫu: đầu vào, quyền, mã lỗi, quy tắc nghiệp vụ, riêng tư."""

import logging

import pytest

from tests.conftest import register


def test_health_reports_adapters(client, offline_client):
    assert client.get("/api/health").json()["adapters"]["mining"] == "http"
    assert offline_client.get("/api/health").json()["adapters"] == {
        "jobs": "duckdb",
        "mining": "dictionary",
        "store": "memory",
    }


@pytest.mark.parametrize("q", ["", "   ", "x" * 201])
def test_search_rejects_bad_keyword(client, q):
    r = client.get("/api/jobs", params={"q": q})
    assert r.status_code == 400 and "error" in r.json()


def test_search_only_active_and_paginates(client, gold):
    body = client.get("/api/jobs", params={"q": "developer", "page_size": 5}).json()
    assert len(body["items"]) <= 5 and body["total"] >= len(body["items"])
    active = set(gold.active_job_skills()) | {j for j in gold.summaries([i["job_uid"] for i in body["items"]])}
    assert all(i["job_uid"] in active for i in body["items"])  # BR-01


def test_search_filters_by_benefit_and_rejects_unknown(client):
    body = client.get("/api/jobs", params=[("q", "a"), ("benefits", "thiet_bi"), ("benefits", "dao_tao")]).json()
    assert all({"thiet_bi", "dao_tao"} <= set(i["benefit_groups"]) for i in body["items"])  # BR-17
    assert client.get("/api/jobs", params=[("q", "java"), ("benefits", "khong_co")]).status_code == 400


def test_member_endpoints_need_token(client):
    for method, path in [
        ("GET", "/api/profile/skills"),
        ("GET", "/api/recommendations"),
        ("PUT", "/api/profile/preferences"),
    ]:
        r = client.request(method, path, json={"benefit_groups": []} if method == "PUT" else None)
        assert r.status_code == 401, path
    assert client.get("/api/profile/skills", headers={"Authorization": "Bearer sai"}).status_code == 401


def test_register_login_and_duplicate(client):
    register(client)
    r = client.post("/api/auth/register", json={"email": "MINH@example.invalid", "password": "matkhau123"})
    assert r.status_code == 409 and r.json()["error"] == "Email đã được đăng ký"
    assert (
        client.post("/api/auth/login", json={"email": "minh@example.invalid", "password": "matkhau123"}).status_code
        == 200
    )
    wrong = client.post("/api/auth/login", json={"email": "minh@example.invalid", "password": "sai-mat-khau"})
    nobody = client.post("/api/auth/login", json={"email": "ai@example.invalid", "password": "matkhau123"})
    assert wrong.status_code == nobody.status_code == 401
    assert wrong.json() == nobody.json()  # không lộ email nào đã đăng ký
    assert client.post("/api/auth/register", json={"email": "a@example.invalid", "password": "ngan"}).status_code == 400


def test_password_not_stored_plain(client, container):
    register(client, password="matkhau-rat-rieng")
    assert "matkhau-rat-rieng" not in str(container.users_store.dump())


def test_profile_skills_validation(client):
    h = register(client)
    assert (
        client.put("/api/profile/skills", json={"skills": [{"skill_id": "joblens:khong-co"}]}, headers=h).status_code
        == 400
    )
    many = [{"skill_id": f"joblens:x{i}"} for i in range(51)]
    assert client.put("/api/profile/skills", json={"skills": many}, headers=h).status_code == 400  # BR-08
    r = client.put(
        "/api/profile/skills", json={"skills": [{"skill_id": "joblens:java", "source": "manual"}]}, headers=h
    )
    assert r.json()["skills"] == [{"skill_id": "joblens:java", "label": "Java", "source": "manual"}]


@pytest.mark.parametrize(
    "groups",
    [["luong"], ["thiet_bi", "thiet_bi"], ["thiet_bi", "dao_tao", "phu_cap", "thang_tien", "can_bang_cuoc_song", "x"]],
)
def test_preferences_validation(client, groups):
    h = register(client)
    assert client.put("/api/profile/preferences", json={"benefit_groups": groups}, headers=h).status_code == 400


def test_extract_rejects_empty_and_too_long(client, mining):
    h = register(client)
    for text in ["", "a" * 20001]:
        r = client.post("/api/profile/skills/extract", json={"text": text}, headers=h)
        assert r.status_code == 400
        assert "aaaa" not in r.json()["error"]  # không lặp lại văn bản
    assert mining.calls["/v1/skills:extract"] == 0


def test_cv_text_not_logged_or_stored(client, container, caplog):
    caplog.set_level(logging.DEBUG)
    h = register(client)
    marker = "MARKER-CV-UNIT-42"
    cands = client.post("/api/profile/skills/extract", json={"text": f"{marker} Java và SQL"}, headers=h).json()
    client.put(
        "/api/profile/skills", json={"skills": [{"skill_id": c["skill_id"]} for c in cands["candidates"]]}, headers=h
    )
    assert marker not in caplog.text
    assert marker not in str(container.profiles_store.dump()) + str(container.users_store.dump())


def test_recommendations_need_profile(client):
    h = register(client)
    r = client.get("/api/recommendations", headers=h)
    assert r.status_code == 409 and r.json()["error"] == "Chưa có hồ sơ kỹ năng"


def test_job_detail_404_and_company_404(client):
    assert client.get("/api/jobs/" + "0" * 40).json() == {"error": "Không tìm thấy tin"}
    assert client.get("/api/companies/khong-co/aspects").status_code == 404


def test_company_aspects_hide_small_counts(client):
    body = client.get("/api/companies/x/aspects").json()
    assert body["aspects"] and all(
        not a["enough_data"] and a["positive_share"] is None for a in body["aspects"]
    )  # BR-04


@pytest.mark.parametrize("path", ["/api/trends/skills", "/api/recommendations/skill-gap", "/api/notifications"])
def test_p1_endpoints_return_501(client, path):
    assert client.get(path).status_code == 501
