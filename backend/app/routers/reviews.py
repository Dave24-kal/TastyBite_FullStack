from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import exists, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.ratings import attach_ratings
from app.models.food import Food
from app.models.order import Order, OrderItem
from app.models.review import Review
from app.models.user import User
from app.schemas.review_schema import FoodReviewsResponse, ReviewCreate, ReviewResponse


router = APIRouter(tags=["Reviews"])

CurrentUser = Annotated[User, Depends(get_current_user)]
DB = Annotated[Session, Depends(get_db)]

MAX_REVIEWS_RETURNED = 50


def _public_name(full_name: str) -> str:
    """'Dawit Kebede Alemu' -> 'Dawit K.' (don't publish full names)."""
    parts = full_name.split()
    if not parts:
        return "Customer"
    if len(parts) == 1:
        return parts[0]
    return f"{parts[0]} {parts[1][0].upper()}."


def _to_response(review: Review) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        food_id=review.food_id,
        rating=review.rating,
        comment=review.comment,
        reviewer_name=_public_name(review.user.full_name),
        created_at=review.created_at,
        updated_at=review.updated_at,
    )


def _has_received_food(db: Session, user_id: int, food_id: int) -> bool:
    """True if the user has a delivered order that contained this food."""
    return db.scalar(
        select(
            exists()
            .where(Order.id == OrderItem.order_id)
            .where(Order.user_id == user_id)
            .where(Order.status == "delivered")
            .where(OrderItem.food_id == food_id)
        )
    )


@router.get("/foods/{food_id}/reviews", response_model=FoodReviewsResponse)
def list_food_reviews(food_id: int, db: DB):
    """Public: rating summary and the newest reviews of a food."""
    food = db.get(Food, food_id)
    if food is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found")

    attach_ratings(db, [food])

    reviews = db.scalars(
        select(Review)
        .options(selectinload(Review.user))
        .where(Review.food_id == food_id)
        .order_by(Review.updated_at.desc())
        .limit(MAX_REVIEWS_RETURNED)
    ).all()

    return FoodReviewsResponse(
        food_id=food_id,
        average_rating=food.average_rating,
        review_count=food.review_count,
        reviews=[_to_response(review) for review in reviews],
    )


@router.put("/foods/{food_id}/reviews", response_model=ReviewResponse)
def upsert_my_review(food_id: int, review_data: ReviewCreate, db: DB, current_user: CurrentUser):
    """
    Create or update the user's review of a food. Only customers who have
    received the food (a delivered order containing it) may review it.
    """
    if db.get(Food, food_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found")

    if not _has_received_food(db, current_user.id, food_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can review a meal after an order containing it is delivered.",
        )

    review = db.scalar(
        select(Review).where(Review.user_id == current_user.id, Review.food_id == food_id)
    )

    if review is None:
        review = Review(user_id=current_user.id, food_id=food_id)
        db.add(review)

    review.rating = review_data.rating
    review.comment = review_data.comment

    db.commit()
    db.refresh(review)
    return _to_response(review)


@router.delete("/foods/{food_id}/reviews", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_review(food_id: int, db: DB, current_user: CurrentUser):
    review = db.scalar(
        select(Review).where(Review.user_id == current_user.id, Review.food_id == food_id)
    )
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    db.delete(review)
    db.commit()


@router.get("/reviews/mine", response_model=list[ReviewResponse])
def list_my_reviews(db: DB, current_user: CurrentUser):
    """The user's own reviews (the app uses these to pre-fill the rating form)."""
    reviews = db.scalars(
        select(Review)
        .options(selectinload(Review.user))
        .where(Review.user_id == current_user.id)
        .order_by(Review.updated_at.desc())
    ).all()

    return [_to_response(review) for review in reviews]
