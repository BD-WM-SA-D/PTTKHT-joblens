"""UC010 – đăng ký, đăng nhập. Mật khẩu băm argon2id, token JWT HS256 hạn 24 giờ (NFR-05)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from api.domain.models import User
from api.repositories.base import DuplicateEmail, UserRepository
from api.services.errors import Conflict, InvalidInput, Unauthorized

MIN_PASSWORD = 8
LOGIN_FAILED = "Email hoặc mật khẩu không đúng"  # một câu chung, không lộ email nào đã đăng ký


class AuthService:
    def __init__(self, users: UserRepository, secret: str, token_hours: int = 24) -> None:
        self._users = users
        self._secret = secret
        self._hours = token_hours
        self._hasher = PasswordHasher()

    def _token(self, user: User) -> str:
        now = datetime.now(UTC)
        payload = {"sub": user.user_id, "role": user.role, "iat": now, "exp": now + timedelta(hours=self._hours)}
        return jwt.encode(payload, self._secret, algorithm="HS256")

    def register(self, email: str, password: str) -> tuple[User, str]:
        if len(password) < MIN_PASSWORD:
            raise InvalidInput(f"Mật khẩu cần ít nhất {MIN_PASSWORD} ký tự")
        user = User(
            user_id=str(uuid.uuid4()),
            email=email.strip(),
            password_hash=self._hasher.hash(password),
            created_at=datetime.now(UTC),
        )
        try:
            self._users.add(user)
        except DuplicateEmail:
            raise Conflict("Email đã được đăng ký") from None
        return user, self._token(user)

    def login(self, email: str, password: str) -> str:
        user = self._users.by_email(email.strip())
        if user is None:
            raise Unauthorized(LOGIN_FAILED)
        try:
            self._hasher.verify(user.password_hash, password)
        except VerificationError:
            raise Unauthorized(LOGIN_FAILED) from None
        return self._token(user)

    def user_id_from_token(self, token: str) -> str:
        try:
            return jwt.decode(token, self._secret, algorithms=["HS256"])["sub"]
        except jwt.PyJWTError:
            raise Unauthorized("Phiên đăng nhập không hợp lệ hoặc đã hết hạn") from None
