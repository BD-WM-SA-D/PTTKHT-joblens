"""Endpoint của UC P1 chưa làm: trả 501 để Web và tài liệu API thấy đủ danh sách (docs/thiet-ke/api.md)."""

from __future__ import annotations

from fastapi import APIRouter

from api.services.errors import AppError

router = APIRouter(prefix="/api")


class NotImplementedYet(AppError):
    status = 501


def _todo(task: str):
    def handler() -> None:
        raise NotImplementedYet(f"Chưa làm – việc {task} trong docs/ke-hoach.md")

    return handler


for method, path, task in [
    ("GET", "/recommendations/skill-gap", "C5 (UC013)"),
    ("GET", "/trends/skills", "C4 (UC002)"),
    ("POST", "/alerts", "C5 (UC006)"),
    ("PATCH", "/alerts/{subscription_id}", "C5 (UC006)"),
    ("DELETE", "/alerts/{subscription_id}", "C5 (UC006)"),
    ("GET", "/notifications", "C5 (UC006)"),
    ("PATCH", "/notifications/{notification_id}", "C5 (UC006)"),
    ("GET", "/admin/data-status", "C5 (UC009)"),
]:
    router.add_api_route(path, _todo(task), methods=[method], status_code=501, include_in_schema=True)
