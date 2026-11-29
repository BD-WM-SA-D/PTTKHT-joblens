"""Gold mẫu: tất định, đủ dữ liệu cho kịch bản chấp nhận."""

import duckdb

from api.domain.models import SearchQuery
from scripts.make_sample_gold import build


def test_build_is_deterministic(tmp_path, gold_dir):
    build(tmp_path)
    q = "SELECT job_uid, title, is_active FROM read_parquet('{}') ORDER BY job_uid"
    a = duckdb.sql(q.format((tmp_path / "job_postings.parquet").as_posix())).fetchall()
    b = duckdb.sql(q.format((gold_dir / "job_postings.parquet").as_posix())).fetchall()
    assert a == b


def test_acceptance_fixture_job_exists(gold):
    items, _ = gold.search(SearchQuery(q="Java Developer", location="HN", benefits=["can_bang_cuoc_song"]))
    assert any(i.company_name == "X" for i in items)
    assert sum(1 for s in gold.active_job_skills().values() if s & {"joblens:java", "joblens:sql"}) >= 10
