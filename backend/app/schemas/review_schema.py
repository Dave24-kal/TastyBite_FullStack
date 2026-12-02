from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)

    @field_validator("comment")
    @classmethod
    def blank_comment_is_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class ReviewResponse(BaseModel):
    id: int
    food_id: int
    rating: int
    comment: str | None
    # Shown publicly, so only first name + last initial ("Dawit K.").
    reviewer_name: str
    created_at: datetime
    updated_at: datetime


class FoodReviewsResponse(BaseModel):
    food_id: int
    average_rating: float | None
    review_count: int
    reviews: list[ReviewResponse]
