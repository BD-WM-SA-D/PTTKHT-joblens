"""Cấu hình cổng, đọc từ biến môi trường JOBLENS_* (ADR 0001 D7). Biến nào trống thì dùng adapter chạy local.

| Biến | Có | Không có |
|---|---|---|
| JOBLENS_TRINO_URL | đọc lakehouse qua Trino (việc C6, chưa làm) | DuckDB đọc gold mẫu ở JOBLENS_SAMPLE_GOLD_DIR |
| JOBLENS_MINING_URL | gọi mining-service (timeout 3 giây) | trích bằng từ điển, gợi ý bằng đếm kỹ năng trùng |
| JOBLENS_DATABASE_URL | PostgreSQL (việc C2, chưa làm) | kho trong bộ nhớ |
| JOBLENS_JWT_SECRET | ký token bằng khóa này | khóa ngẫu nhiên mỗi lần chạy |
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _env(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or None


@dataclass(frozen=True)
class Settings:
    gold_dir: Path = ROOT / "data" / "sample_gold"
    trino_url: str | None = None
    mining_url: str | None = None
    mining_timeout_s: float = 3.0
    database_url: str | None = None
    jwt_secret: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    token_hours: int = 24

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            gold_dir=Path(_env("JOBLENS_SAMPLE_GOLD_DIR") or ROOT / "data" / "sample_gold"),
            trino_url=_env("JOBLENS_TRINO_URL"),
            mining_url=_env("JOBLENS_MINING_URL"),
            database_url=_env("JOBLENS_DATABASE_URL"),
            jwt_secret=_env("JOBLENS_JWT_SECRET") or secrets.token_urlsafe(32),
        )
