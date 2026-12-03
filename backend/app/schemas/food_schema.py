from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class FoodCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str = Field(min_length=5)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    category: str = Field(min_length=2, max_length=100)
    image_url: str | None = None
    is_available: bool = True

class FoodUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, min_length=5)
    price: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=10,
        decimal_places=2,
    )
    category: str | None = Field(default=None, min_length=2, max_length=100)
    image_url: str | None = None
    is_available: bool | None = None

class FoodSoldOutUpdate(BaseModel):
    # true = sold out for the rest of today; false = back on sale now.
    sold_out: bool


class FoodResponse(BaseModel):
    id: int
    name: str
    description: str
    price: Decimal
    category: str
    image_url: str | None
    is_available: bool
    # "Sold out today": shown on the menu but can't be ordered until
    # sold_out_until (the next midnight, restaurant time).
    is_sold_out: bool = False
    sold_out_until: datetime | None = None
    created_at: datetime
    # Filled in by app.core.ratings.attach_ratings (None = no reviews yet).
    average_rating: float | None = None
    review_count: int = 0

    model_config = ConfigDict(from_attributes=True)