"""Step definition (pytest-bdd) cho các file .feature P0. Chạy trên gold mẫu, mining-service giả (tests/conftest.py).

Mỗi bước gọi API cổng đúng như Web sẽ gọi; phần "màn hình ghi …" được kiểm qua dữ liệu API mà Web dựa vào để hiển
thị (ví dụ `mode: simple` → nhãn "chế độ đơn giản", 409 → dẫn tới trang Hồ sơ).
"""

from __future__ import annotations

import logging
import re
import time

import pytest
from pytest_bdd import given, parsers, then, when

from tests.conftest import register

CITY = {"Hà Nội": "HN", "Hồ Chí Minh": "HCM", "Đà Nẵng": "DN"}
MARK = {"đã có": True, "còn thiếu": False}


def quoted(text: str) -> list[str]:
    return re.findall(r'"([^"]+)"', text)


@pytest.fixture
def ctx() -> dict:
    return {}


def _ids_for(client, headers, labels: list[str]) -> list[str]:
    """Đổi nhãn kỹ năng → skill_id bằng chính bước trích của UC004 (như người dùng gõ tay)."""
    r = client.post("/api/profile/skills/extract", json={"text": ", ".join(labels)}, headers=headers).json()
    by_label = {c["label"]: c["skill_id"] for c in r["candidates"]}
    return [by_label[label] for label in labels]


def _find_job(client, title: str, needs: list[str]) -> str:
    items = client.get("/api/jobs", params={"q": title, "page_size": 50}).json()["items"]
    for i in items:
        if i["title"] == title and set(needs) <= set(i["top_skills"]):
            return i["job_uid"]
    raise AssertionError(f"gold mẫu không có tin {title!r} yêu cầu {needs}")


# ---------- chung ----------


@given("dịch vụ khai phá không chạy")
def mining_down(mining):
    mining.down = True


@given("dịch vụ tìm kiếm không chạy")
def search_down():
    # khung chưa gọi search-service (JOBLENS_SEARCH_URL chưa dùng): luôn tìm bằng gold mẫu – chính là đường lùi
    pass


@given("thành viên đã đăng nhập")
@given("thành viên đăng nhập chưa có hồ sơ kỹ năng")
def logged_in(client, ctx):
    ctx["h"] = register(client)


@given(parsers.re(r"thành viên (?:đăng nhập )?có hồ sơ kỹ năng (?P<labels>.+)"))
def with_profile(client, ctx, labels):
    ctx["h"] = register(client)
    ids = _ids_for(client, ctx["h"], quoted(labels))
    r = client.put("/api/profile/skills", json={"skills": [{"skill_id": i} for i in ids]}, headers=ctx["h"])
    assert r.status_code == 200
    ctx["profile_ids"] = ids


# ---------- UC001 ----------


@given(parsers.parse('gold mẫu có tin "{title}" của công ty "{company}" làm việc tại "{city}" và đang mở'))
def job_exists(client, ctx, title, company, city):
    items = client.get("/api/jobs", params={"q": title, "location": CITY[city], "page_size": 50}).json()["items"]
    match = [i for i in items if i["title"] == title and i["company_name"] == company]
    assert match
    ctx["job"] = match[0]


@given(parsers.parse('tin đó có đãi ngộ "{group}"'))
def job_has_benefit(ctx, group):
    assert group in ctx["job"]["benefit_groups"]


@when(parsers.parse('khách tìm "{q}" với bộ lọc địa điểm "{city}"'))
def search_city(client, ctx, q, city):
    ctx["resp"] = client.get("/api/jobs", params={"q": q, "location": CITY[city]})


@when(parsers.parse('khách tìm "{q}" với bộ lọc đãi ngộ "{group}"'))
def search_benefit(client, ctx, q, group):
    ctx["resp"] = client.get("/api/jobs", params={"q": q, "benefits": group})


@when(parsers.parse('khách tìm "{q}"'))
def search_plain(client, ctx, q):
    t0 = time.perf_counter()
    ctx["resp"] = client.get("/api/jobs", params={"q": q})
    ctx["elapsed"] = time.perf_counter() - t0


@when("khách tìm chuỗi rỗng")
def search_empty(client, ctx):
    ctx["resp"] = client.get("/api/jobs", params={"q": ""})


@then(parsers.parse('kết quả có tin "{title}" của công ty "{company}"'))
def result_has(ctx, title, company):
    assert any(i["title"] == title and i["company_name"] == company for i in ctx["resp"].json()["items"])


@then("mỗi kết quả ghi nguồn tin")
def each_has_source(ctx):
    assert all(i["source"] for i in ctx["resp"].json()["items"])


@then(parsers.parse('mọi kết quả đều có đãi ngộ "{group}"'))
def all_have_benefit(ctx, group):
    items = ctx["resp"].json()["items"]
    assert items and all(group in i["benefit_groups"] for i in items)


@then("hệ thống báo không tìm thấy và gợi ý bỏ bớt bộ lọc")
def no_result(ctx):
    assert ctx["resp"].status_code == 200 and ctx["resp"].json()["items"] == []


@then("vẫn có kết quả trong không quá 5 giây")
def result_fast(ctx):
    assert ctx["resp"].json()["items"] and ctx["elapsed"] <= 5


@then("hệ thống báo lỗi tại ô tìm kiếm và không gửi truy vấn")
def search_error(ctx):
    assert ctx["resp"].status_code == 400


# ---------- UC004 ----------


@when(parsers.parse('thành viên dán "{text}" và bấm "Trích kỹ năng"'))
def paste(client, ctx, text):
    ctx["resp"] = client.post("/api/profile/skills/extract", json={"text": text}, headers=ctx["h"])


@then(parsers.re(r"danh sách đề xuất gồm (?P<labels>.+)"))
def suggested(ctx, labels):
    got = [c["label"] for c in ctx["resp"].json()["candidates"]]
    assert set(quoted(labels)) <= set(got)


@then("mỗi kỹ năng có thể bỏ chọn")
def can_unselect(client, ctx):
    cands = ctx["resp"].json()["candidates"]
    keep = [{"skill_id": c["skill_id"], "source": "extracted"} for c in cands[1:]]  # bỏ chọn kỹ năng đầu
    saved = client.put("/api/profile/skills", json={"skills": keep}, headers=ctx["h"]).json()["skills"]
    assert [s["skill_id"] for s in saved] == [k["skill_id"] for k in keep]


@given(parsers.parse('thành viên dán văn bản có chuỗi đánh dấu "{marker}" và lưu hồ sơ'))
def paste_marker(client, ctx, caplog, marker):
    caplog.set_level(logging.DEBUG)
    ctx["marker"] = marker
    cands = client.post("/api/profile/skills/extract", json={"text": f"{marker}: Java, SQL"}, headers=ctx["h"]).json()
    ctx["chosen"] = [c["skill_id"] for c in cands["candidates"]]
    client.put("/api/profile/skills", json={"skills": [{"skill_id": s} for s in ctx["chosen"]]}, headers=ctx["h"])


@when("kiểm tra CSDL ứng dụng và log")
def inspect_store(container, ctx, caplog):
    ctx["dump"] = str(container.profiles_store.dump()) + str(container.users_store.dump()) + caplog.text


@then(parsers.parse('không tìm thấy chuỗi "{marker}"'))
def marker_absent(ctx, marker):
    assert marker not in ctx["dump"]


@then("hồ sơ chỉ chứa danh sách kỹ năng đã chọn")
def profile_is_choice(client, ctx):
    got = client.get("/api/profile/skills", headers=ctx["h"]).json()["skills"]
    assert [s["skill_id"] for s in got] == ctx["chosen"]


@then('màn hình ghi "chế độ đơn giản"')
def simple_mode(ctx):
    assert ctx["resp"].json()["mode"] == "simple"


@when(parsers.parse("thành viên dán văn bản dài {n:d} ký tự"))
def paste_long(client, ctx, n):
    ctx["resp"] = client.post("/api/profile/skills/extract", json={"text": "a" * n}, headers=ctx["h"])


@then("hệ thống báo lỗi và không gửi yêu cầu trích")
def long_rejected(ctx, mining):
    assert ctx["resp"].status_code == 400 and mining.calls["/v1/skills:extract"] == 0


# ---------- UC010 ----------


@given(parsers.parse('email "{email}" chưa đăng ký'))
def email_free(container, email):
    assert container.users_store.by_email(email) is None


@given(parsers.parse('email "{email}" đã đăng ký'))
def email_taken(client, ctx, email):
    register(client, email=email)
    ctx["email"] = email


@when(parsers.parse('khách đăng ký với email "{email}" và mật khẩu "{password}"'))
def do_register(client, ctx, email, password):
    ctx["resp"] = client.post("/api/auth/register", json={"email": email, "password": password})
    ctx["email"] = email


@when(parsers.parse('khách đăng ký lại với email "{email}"'))
def register_again(client, ctx, email):
    ctx["resp"] = client.post("/api/auth/register", json={"email": email, "password": "matkhau-khac-123"})


@when("khách đăng nhập với mật khẩu sai")
def wrong_password(client, ctx):
    ctx["resp"] = client.post("/api/auth/login", json={"email": ctx["email"], "password": "sai-mat-khau"})


@then(parsers.parse('tài khoản được tạo với vai trò "{role}"'))
def account_role(container, ctx, role):
    assert ctx["resp"].status_code == 201
    assert container.users_store.by_email(ctx["email"]).role == role


@then("khách được chuyển tới trang Hồ sơ kỹ năng")
def to_profile(client, ctx):
    # Web chuyển trang dựa vào token vừa nhận; token dùng được ngay cho trang Hồ sơ
    h = {"Authorization": f"Bearer {ctx['resp'].json()['access_token']}"}
    assert client.get("/api/profile/skills", headers=h).json() == {"skills": []}


@then(parsers.parse('hệ thống báo "{message}"'))
def error_message(ctx, message):
    assert ctx["resp"].json()["error"] == message


@given(parsers.parse('khách đã đăng ký với mật khẩu "{password}"'))
def registered_with(client, ctx, password):
    register(client, email="ha@example.invalid", password=password)


@when("kiểm tra bảng user_account")
def inspect_users(container, ctx):
    ctx["dump"] = container.users_store.dump()


@then(parsers.parse('không cột nào chứa "{password}"'))
def no_plain_password(ctx, password):
    assert all(password not in str(v) for row in ctx["dump"] for v in row.values())


# ---------- UC011 ----------


@given(parsers.parse('gold mẫu có tin "{title}" yêu cầu kỹ năng "{a}" và "{b}"'))
def job_with_skills(client, ctx, title, a, b):
    ctx["job_uid"] = _find_job(client, title, [a, b])


@when("khách mở chi tiết tin đó")
@when("khách mở chi tiết tin")
def open_detail(client, ctx):
    ctx["resp"] = client.get(f"/api/jobs/{ctx['job_uid']}")


@then(parsers.parse('thấy danh sách kỹ năng "{a}", "{b}"'))
def detail_skills(ctx, a, b):
    assert {a, b} <= {s["label"] for s in ctx["resp"].json()["skills"]}


@then("thấy lương đã chuẩn hóa và link tới trang gốc")
def detail_salary_link(ctx):
    d = ctx["resp"].json()
    assert d["salary_min_vnd"] and d["salary_max_vnd"] and d["url"].startswith("https://")


@when(parsers.parse('mở chi tiết tin yêu cầu "{a}" và "{b}"'))
def open_detail_member(client, ctx, a, b):
    uid = _find_job(client, "Java Developer", [a, b])
    ctx["resp"] = client.get(f"/api/jobs/{uid}", headers=ctx["h"])


@then(parsers.parse('"{label}" được đánh dấu "{mark}"'))
def skill_marked(ctx, label, mark):
    skills = {s["label"]: s["matched"] for s in ctx["resp"].json()["skills"]}
    assert skills[label] is MARK[mark]


@given("công ty của tin có ít hơn 10 câu review ở mọi khía cạnh")
def company_few_reviews(client, ctx):
    ctx["job_uid"] = _find_job(client, "Java Developer", ["Java", "Docker"])  # tin của công ty "X"
    key = client.get(f"/api/jobs/{ctx['job_uid']}").json()["company_key"]
    aspects = client.get(f"/api/companies/{key}/aspects").json()["aspects"]
    assert aspects and all(a["sentence_count"] < 10 for a in aspects)


@then('thấy "Chưa đủ dữ liệu đánh giá"')
def no_company_summary(ctx):
    assert ctx["resp"].json()["company_aspects"] is None  # Web hiển thị "Chưa đủ dữ liệu đánh giá"


@when("khách mở chi tiết một job_uid không có")
def open_missing(client, ctx):
    ctx["resp"] = client.get("/api/jobs/" + "f" * 40)


@then(parsers.parse('nhận trang 404 "{message}"'))
def not_found(ctx, message):
    assert ctx["resp"].status_code == 404 and ctx["resp"].json()["error"] == message


# ---------- UC012 ----------


@given(parsers.re(r"gold mẫu có ít nhất (?P<n>\d+) tin đang mở yêu cầu (?P<labels>.+)"))
def enough_jobs(gold, ctx, n, labels):
    ids = set(ctx["profile_ids"])
    assert sum(1 for s in gold.active_job_skills().values() if s & ids) >= int(n)


@given(parsers.parse('thành viên chọn nguyện vọng "{group}"'))
def choose_wish(client, ctx, group):
    r = client.put("/api/profile/preferences", json={"benefit_groups": [group]}, headers=ctx["h"])
    assert r.status_code == 200


@when("thành viên mở trang Gợi ý")
def open_reco(client, ctx):
    ctx["resp"] = client.get("/api/recommendations", params={"k": 10}, headers=ctx["h"])


@then(parsers.parse("thấy tối đa {n:d} tin đang mở"))
def at_most(gold, ctx, n):
    items = ctx["resp"].json()["items"]
    active = gold.summaries([i["job"]["job_uid"] for i in items])
    assert 0 < len(items) <= n and all(i["job"]["job_uid"] in active for i in items)


@then("mỗi tin ghi kỹ năng khớp và kỹ năng còn thiếu")
def each_reason(ctx):
    assert all(i["matched_skill_ids"] and "missing_skill_ids" in i for i in ctx["resp"].json()["items"])


@then("được dẫn tới trang Hồ sơ kỹ năng")
def to_profile_page(ctx):
    assert ctx["resp"].status_code == 409  # Web chuyển tới trang Hồ sơ khi nhận 409


@then(parsers.parse('tin đầu tiên có đãi ngộ "{group}" kèm câu trích từ tin'))
def first_has_wish(ctx, group):
    first = ctx["resp"].json()["items"][0]["matched_benefits"]
    assert any(b["benefit_group"] == group and b["evidence"] for b in first)


@then("mọi tin được gợi ý khớp ít nhất 1 kỹ năng")
def all_match_skill(ctx):
    assert all(i["matched_skill_ids"] for i in ctx["resp"].json()["items"])


@then(parsers.re(r'tin khớp cả "(?P<a>[^"]+)" và "(?P<b>[^"]+)" đứng trước tin chỉ khớp một kỹ năng'))
def both_first(ctx, a, b):
    counts = [len(i["matched_skill_ids"]) for i in ctx["resp"].json()["items"]]
    assert counts[0] == 2 and counts == sorted(counts, reverse=True)
