from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.ratings import attach_ratings
from app.models.favorite import Favorite
from app.models.food import Food
from app.models.user import User
from app.schemas.food_schema import FoodResponse


router = APIRouter(prefix="/favorites", tags=["Favorites"])

CurrentUser = Annotated[User, Depends(get_current_user)]
DB = Annotated[Session, Depends(get_db)]


@router.get("/", response_model=list[FoodResponse])
def list_my_favorites(db: DB, current_user: CurrentUser):
    """The user's favourite foods, most recently added first.

    Includes foods that are currently unavailable (is_available=false), so
    the app can show them greyed out instead of silently dropping them.
    """
    foods = db.scalars(
        select(Food)
        .join(Favorite, Favorite.food_id == Food.id)
        .where(Favorite.user_id == current_user.id)
        .order_by(Favorite.created_at.desc())
    ).all()

    return attach_ratings(db, foods)


@router.put("/{food_id}", status_code=status.HTTP_204_NO_CONTENT)
def add_favorite(food_id: int, db: DB, current_user: CurrentUser):
    """Mark a food as a favourite. Doing it twice is harmless."""
    if db.get(Food, food_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found")

    db.execute(
        insert(Favorite)
        .values(user_id=current_user.id, food_id=food_id)
        .on_conflict_do_nothing(index_elements=["user_id", "food_id"])
    )
    db.commit()


@router.delete("/{food_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(food_id: int, db: DB, current_user: CurrentUser):
    """Remove a favourite. Removing one that isn't there is harmless."""
    favorite = db.get(Favorite, (current_user.id, food_id))
    if favorite is not None:
        db.delete(favorite)
        db.commit()
