"""Kho CSDL ứng dụng trong bộ nhớ: dùng khi chưa có JOBLENS_DATABASE_URL (chạy local, test). Mất khi tắt.

Cùng giao diện với bản PostgreSQL sẽ làm ở việc C2, C3 (bảng trong docs/thiet-ke/csdl.md). Không bao giờ lưu
văn bản CV: giao diện chỉ nhận danh sách skill_id (ADR-app 0002).
"""

from __future__ import annotations

import threading

from api.domain.models import User
from api.repositories.base import DuplicateEmail


class InMemoryUserRepository:
    def __init__(self) -> None:
        self._by_email: dict[str, User] = {}
        self._lock = threading.Lock()

    def add(self, user: User) -> None:
        key = user.email.lower()
        with self._lock:
            if key in self._by_email:
                raise DuplicateEmail(user.email)
            self._by_email[key] = user

    def by_email(self, email: str) -> User | None:
        return self._by_email.get(email.lower())

    def dump(self) -> list[dict]:
        """Toàn bộ dữ liệu dạng bảng (dùng trong test kiểm tra mật khẩu không lưu dạng gốc)."""
        return [u.model_dump() for u in self._by_email.values()]


class InMemoryProfileRepository:
    def __init__(self) -> None:
        self._skills: dict[str, list[tuple[str, str]]] = {}
        self._prefs: dict[str, list[str]] = {}
        self._lock = threading.Lock()

    def get_skills(self, user_id: str) -> list[tuple[str, str]]:
        return list(self._skills.get(user_id, []))

    def save_skills(self, user_id: str, skills: list[tuple[str, str]]) -> None:
        with self._lock:
            self._skills[user_id] = list(skills)

    def get_preferences(self, user_id: str) -> list[str]:
        return list(self._prefs.get(user_id, []))

    def save_preferences(self, user_id: str, groups: list[str]) -> None:
        with self._lock:
            self._prefs[user_id] = list(groups)

    def dump(self) -> dict:
        return {"profile_skill": dict(self._skills), "profile_preference": dict(self._prefs)}
