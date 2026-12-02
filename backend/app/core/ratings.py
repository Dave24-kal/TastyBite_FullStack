from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.food import Food
from app.models.review import Review


def attach_ratings(db: Session, foods: Sequence[Food]) -> Sequence[Food]:
    """
    Set average_rating and review_count on each Food (plain attributes read
    by FoodResponse), using one aggregate query for the whole list.
    """
    food_ids = [food.id for food in foods]
    if not food_ids:
        return foods

    rows = db.execute(
        select(Review.food_id, func.avg(Review.rating), func.count(Review.id))
        .where(Review.food_id.in_(food_ids))
        .group_by(Review.food_id)
    ).all()
    summary = {food_id: (avg, count) for food_id, avg, count in rows}

    for food in foods:
        avg, count = summary.get(food.id, (None, 0))
        food.average_rating = round(float(avg), 1) if avg is not None else None
        food.review_count = count

    return foods
