from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import case, func, select, update
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import get_current_admin
from app.models.food import Food
from app.models.user import User


router = APIRouter(prefix="/admin/categories", tags=["Admin Categories"])

DB = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(get_current_admin)]


class CategorySummary(BaseModel):
    name: str
    food_count: int
    available_count: int


class CategoryRename(BaseModel):
    from_name: str = Field(min_length=1, max_length=100)
    to_name: str = Field(min_length=2, max_length=100)

    @field_validator("from_name", "to_name")
    @classmethod
    def strip(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Category name cannot be empty")
        return value


class CategoryRenameResult(BaseModel):
    updated_foods: int
    merged: bool


@router.get("/", response_model=list[CategorySummary])
def list_categories(db: DB, admin: Admin):
    """Admin: every category in use, with how many foods it has."""
    rows = db.execute(
        select(
            Food.category,
            func.count(Food.id),
            func.sum(case((Food.is_available.is_(True), 1), else_=0)),
        )
        .group_by(Food.category)
        .order_by(func.lower(Food.category))
    ).all()

    return [
        CategorySummary(name=name, food_count=count, available_count=available or 0)
        for name, count, available in rows
    ]


@router.post("/rename", response_model=CategoryRenameResult)
def rename_category(data: CategoryRename, db: DB, admin: Admin):
    """
    Admin: rename a category on every food in it. Renaming to a category that
    already exists merges the two. Matching ignores case, so this also fixes
    "pizza" vs "Pizza".
    """
    if data.from_name == data.to_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The new name is the same as the old one.",
        )

    merged = db.scalar(
        select(func.count())
        .select_from(Food)
        .where(
            func.lower(Food.category) == data.to_name.lower(),
            func.lower(Food.category) != data.from_name.lower(),
        )
    ) > 0

    result = db.execute(
        update(Food)
        .where(func.lower(Food.category) == data.from_name.lower())
        .values(category=data.to_name)
    )

    if result.rowcount == 0:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No foods are in that category.",
        )

    record(
        db, admin, "category.merge" if merged else "category.rename", "category", None,
        f"{'Merged' if merged else 'Renamed'} category {data.from_name} → {data.to_name} "
        f"({result.rowcount} {'food' if result.rowcount == 1 else 'foods'})",
    )
    db.commit()

    return CategoryRenameResult(updated_foods=result.rowcount, merged=merged)
