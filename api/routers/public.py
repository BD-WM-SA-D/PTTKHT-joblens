"""Boundary cho khách: sức khỏe, tài khoản (UC010), tìm kiếm (UC001), chi tiết tin (UC011), công ty (UC005)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from api.deps import Container, container, optional_user
from api.domain.models import CompanyAspects, JobDetail, JobSummary, SearchQuery

router = APIRouter(prefix="/api")


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+$")
    password: str = Field(min_length=1, max_length=200)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RegisterOut(TokenOut):
    user_id: str


class JobPage(BaseModel):
    items: list[JobSummary]
    page: int
    page_size: int
    total: int


@router.get("/health")
def health(c: Container = Depends(container)) -> dict:
    return {"status": "ok", "adapters": c.adapters}


@router.post("/auth/register", status_code=201)
def register(body: Credentials, c: Container = Depends(container)) -> RegisterOut:
    user, token = c.auth.register(body.email, body.password)
    return RegisterOut(user_id=user.user_id, access_token=token)


@router.post("/auth/login")
def login(body: Credentials, c: Container = Depends(container)) -> TokenOut:
    return TokenOut(access_token=c.auth.login(body.email, body.password))


@router.get("/jobs")
def search_jobs(
    q: str = Query(..., max_length=200),
    location: str | None = None,
    level: str | None = None,
    skills: list[str] = Query(default=[]),
    benefits: list[str] = Query(default=[]),
    min_salary: int | None = Query(default=None, ge=0),
    page: int = 1,
    page_size: int = 20,
    c: Container = Depends(container),
) -> JobPage:
    query = SearchQuery(
        q=q,
        location=location,
        level=level,
        skills=skills,
        benefits=benefits,
        min_salary=min_salary,
        page=page,
        page_size=page_size,
    )
    items, total = c.jobs.search(query)
    return JobPage(items=items, page=page, page_size=page_size, total=total)


@router.get("/jobs/{job_uid}")
def job_detail(
    job_uid: str, user_id: str | None = Depends(optional_user), c: Container = Depends(container)
) -> JobDetail:
    return c.jobs.detail(job_uid, user_id)


@router.get("/companies/{company_key}/aspects")
def company_aspects(company_key: str, c: Container = Depends(container)) -> CompanyAspects:
    return c.jobs.company_aspects(company_key)
