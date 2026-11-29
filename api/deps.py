"""Dependency injection: chọn adapter theo cấu hình rồi ráp service (chỉ file này biết adapter cụ thể nào được dùng).

Test thay adapter bằng cách tạo `Container` riêng rồi truyền vào `create_app(container=...)`.
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.clients.mining import DictionaryMiningClient, FallbackMiningClient, HttpMiningClient
from api.repositories.duckdb_gold import DuckDbGold
from api.repositories.memory_store import InMemoryProfileRepository, InMemoryUserRepository
from api.services.auth import AuthService
from api.services.errors import Unauthorized
from api.services.jobs import JobService
from api.services.profile import ProfileService
from api.services.recommendations import RecommendationService
from api.settings import Settings


@dataclass
class Container:
    adapters: dict[str, str]
    auth: AuthService
    jobs: JobService
    profile: ProfileService
    recommendations: RecommendationService
    # giữ tham chiếu kho để test kiểm tra nội dung (ví dụ CV không bị lưu)
    users_store: object
    profiles_store: object


def build_container(settings: Settings, gold: DuckDbGold | None = None, mining_primary=None) -> Container:
    if settings.trino_url:
        raise NotImplementedError("TrinoGold chưa làm (việc C6) – bỏ JOBLENS_TRINO_URL để dùng gold mẫu")
    if settings.database_url:
        raise NotImplementedError("Repository PostgreSQL chưa làm (việc C2, C3) – bỏ JOBLENS_DATABASE_URL")
    gold = gold or DuckDbGold(settings.gold_dir)
    users, profiles = InMemoryUserRepository(), InMemoryProfileRepository()
    if mining_primary is None and settings.mining_url:
        mining_primary = HttpMiningClient(settings.mining_url, settings.mining_timeout_s)
    mining = FallbackMiningClient(mining_primary, DictionaryMiningClient(gold))
    return Container(
        adapters={
            "jobs": "duckdb",
            "mining": "http" if mining_primary is not None else "dictionary",
            "store": "memory",
        },
        auth=AuthService(users, settings.jwt_secret, settings.token_hours),
        jobs=JobService(gold, gold, profiles),
        profile=ProfileService(mining, gold, profiles),
        recommendations=RecommendationService(mining, gold, profiles),
        users_store=users,
        profiles_store=profiles,
    )


def container(request: Request) -> Container:
    return request.app.state.container


_bearer = HTTPBearer(auto_error=False)


def optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer), c: Container = Depends(container)
) -> str | None:
    return c.auth.user_id_from_token(creds.credentials) if creds else None


def current_user(user_id: str | None = Depends(optional_user)) -> str:
    if user_id is None:
        raise Unauthorized("Cần đăng nhập")
    return user_id
