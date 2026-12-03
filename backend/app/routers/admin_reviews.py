from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.audit import record
from app.core.dependencies import get_current_admin

from app.models.food import Food
from app.models.review import Review
from app.models.user import User
from app.schemas.common import Page, PageParams, paginate


router = APIRouter(prefix="/admin/reviews", tags=["Admin Reviews"])

DB = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(get_current_admin)]


class AdminReviewResponse(BaseModel):
    """A review with the full reviewer details (admins only)."""

    id: int
    food_id: int
    food_name: str
    user_id: int
    reviewer_name: str
    reviewer_email: str
    rating: int
    comment: str | None
    created_at: datetime
    updated_at: datetime


def _to_response(review: Review) -> AdminReviewResponse:
    return AdminReviewResponse(
        id=review.id,
        food_id=review.food_id,
        food_name=review.food.name,
        user_id=review.user_id,
        reviewer_name=review.user.full_name,
        reviewer_email=review.user.email,
        rating=review.rating,
        comment=review.comment,
        created_at=review.created_at,
        updated_at=review.updated_at,
    )


@router.get("/", response_model=Page[AdminReviewResponse])
def list_reviews(
    db: DB,
    admin: Admin,
    params: Annotated[PageParams, Depends()],
    search: Annotated[
        str | None,
        Query(max_length=100, description="Food, reviewer or comment text"),
    ] = None,
    rating: Annotated[int | None, Query(ge=1, le=5)] = None,
    food_id: Annotated[int | None, Query()] = None,
):
    """Admin: one page of reviews, newest first, with optional filters."""
    statement = (
        select(Review)
        .join(Review.user)
        .join(Food, Food.id == Review.food_id)
        .options(selectinload(Review.user), selectinload(Review.food))
        .order_by(Review.updated_at.desc(), Review.id.desc())
    )

    search = (search or "").strip()
    if search:
        pattern = f"%{search}%"
        statement = statement.where(
            or_(
                Food.name.ilike(pattern),
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
                Review.comment.ilike(pattern),
            )
        )

    if rating is not None:
        statement = statement.where(Review.rating == rating)

    if food_id is not None:
        statement = statement.where(Review.food_id == food_id)

    page = paginate(db, statement, params)
    page["items"] = [_to_response(review) for review in page["items"]]
    return page


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review_id: int, db: DB, admin: Admin):
    """Admin: remove an inappropriate review."""
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found",
        )

    record(
        db, admin, "review.delete", "review", review.id,
        f"Deleted {review.user.full_name}'s {review.rating}-star review of "
        f"{review.food.name}" + (f': "{review.comment[:80]}"' if review.comment else ""),
    )
    db.delete(review)
    db.commit()
