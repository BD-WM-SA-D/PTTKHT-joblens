"""Cổng JobLens – API (FastAPI).

    uv run python scripts/make_sample_gold.py        # lần đầu: sinh gold mẫu vào data/sample_gold/
    uv run uvicorn api.main:app --reload --no-access-log --port 8000
    # tài liệu API tự sinh: http://localhost:8000/docs

`--no-access-log`: không ghi log request (ADR-app 0002 – không log nội dung người dùng).
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from api.deps import Container, build_container
from api.routers import member, public, todo
from api.services.errors import AppError
from api.settings import Settings


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    app = FastAPI(title="JobLens API", version="0.1.0")
    app.state.container = container or build_container(settings or Settings.from_env())

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content={"error": exc.message})

    @app.exception_handler(RequestValidationError)
    async def _bad_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        # chỉ trả vị trí và loại lỗi, không lặp lại dữ liệu người dùng gửi (có thể là văn bản CV)
        msg = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['type']}" for e in exc.errors())
        return JSONResponse(status_code=400, content={"error": msg})

    @app.exception_handler(HTTPException)
    async def _http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": str(exc.detail)})

    app.include_router(public.router)
    app.include_router(member.router)
    app.include_router(todo.router)
    return app


def __getattr__(name: str):
    # `uvicorn api.main:app` cần biến app; tạo lười để import module (trong test) không đòi gold mẫu
    if name == "app":
        return create_app()
    raise AttributeError(name)
