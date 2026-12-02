import math
from typing import Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


T = TypeVar("T")

MAX_PAGE_SIZE = 100


class Page(BaseModel, Generic[T]):
    """One page of results plus what the UI needs to draw page controls."""

    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


class PageParams:
    """?page=1&page_size=20 query parameters (FastAPI dependency)."""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="1-based page number"),
        page_size: int = Query(20, ge=1, le=MAX_PAGE_SIZE),
    ):
        self.page = page
        self.page_size = page_size


def paginate(db: Session, statement: Select, params: PageParams, *, scalars: bool = True) -> dict:
    """
    Run `statement` for one page and count the full result.
    Returns a dict matching Page (items are ORM objects or rows).
    """
    total = db.scalar(
        select(func.count()).select_from(statement.order_by(None).subquery())
    ) or 0

    paged = statement.limit(params.page_size).offset((params.page - 1) * params.page_size)
    items = db.scalars(paged).all() if scalars else db.execute(paged).all()

    return {
        "items": items,
        "total": total,
        "page": params.page,
        "page_size": params.page_size,
        "pages": max(1, math.ceil(total / params.page_size)),
    }
