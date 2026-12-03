from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.core.audit import record
from app.core.clock import next_midnight
from app.core.dependencies import get_current_admin
from app.core.ratings import attach_ratings
from app.core.uploads import delete_uploaded_image
from app.models.food import Food
from app.models.user import User
from app.schemas.common import Page, PageParams, paginate
from app.schemas.food_schema import FoodCreate, FoodResponse, FoodSoldOutUpdate, FoodUpdate
from app.models.order import OrderItem

router = APIRouter(
    prefix="/foods",
    tags=["Foods"],
)


@router.get("/", response_model=list[FoodResponse])
def get_foods(db: Session = Depends(get_db)):
    statement = select(Food).where(
        Food.is_available.is_(True)
    )

    foods = db.scalars(statement).all()

    return attach_ratings(db, foods)

@router.get("/admin/all", response_model=Page[FoodResponse])
def get_all_foods(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
    params: PageParams = Depends(),
    search: str | None = Query(None, max_length=100, description="Name or category"),
    category: str | None = Query(None, max_length=100),
    available: bool | None = Query(None, description="true / false; omit for all"),
):
    """Admin: one page of foods (available or not), newest first."""
    statement = select(Food).order_by(Food.id.desc())

    search = (search or "").strip()
    if search:
        pattern = f"%{search}%"
        statement = statement.where(
            or_(Food.name.ilike(pattern), Food.category.ilike(pattern))
        )

    if category:
        statement = statement.where(func.lower(Food.category) == category.strip().lower())

    if available is not None:
        statement = statement.where(Food.is_available.is_(available))

    page = paginate(db, statement, params)
    attach_ratings(db, page["items"])
    return page


@router.get("/admin/categories", response_model=list[str])
def get_food_categories(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Admin: distinct categories, for the filter dropdown."""
    return db.scalars(
        select(Food.category).distinct().order_by(Food.category)
    ).all()


@router.get("/admin/{food_id}", response_model=FoodResponse)
def get_food_admin(
    food_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Admin: a single food, including unavailable ones (for editing)."""
    food = db.get(Food, food_id)

    if food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found",
        )

    attach_ratings(db, [food])
    return food


@router.get("/{food_id}", response_model=FoodResponse)
def get_food(food_id: int, db: Session = Depends(get_db)):
    """A single available food, with its rating summary."""
    food = db.get(Food, food_id)

    if food is None or not food.is_available:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found",
        )

    attach_ratings(db, [food])
    return food

@router.post(
    "/",
    response_model=FoodResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_food(
    food_data: FoodCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    new_food = Food(**food_data.model_dump())

    db.add(new_food)
    db.flush()
    record(db, admin, "food.create", "food", new_food.id,
           f"Added {new_food.name} ({new_food.category}, {new_food.price} ETB)")
    db.commit()
    db.refresh(new_food)

    return new_food

@router.delete(
    "/{food_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_food(
    food_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    food = db.get(Food, food_id)

    if food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found",
        )

    # Check whether an existing order references this food.
    existing_order_item = db.scalar(
        select(OrderItem.id)
        .where(OrderItem.food_id == food_id)
        .limit(1)
    )

    if existing_order_item is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This food belongs to an existing order and cannot be "
                "deleted. Set is_available to false instead."
            ),
        )

    old_image_url = food.image_url

    try:
        record(db, admin, "food.delete", "food", food.id, f"Deleted {food.name}")
        db.delete(food)
        db.commit()
        # Only after the delete succeeded: remove its uploaded photo.
        delete_uploaded_image(old_image_url)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This food cannot be deleted because it is referenced "
                "by another record."
            ),
        )

@router.patch("/{food_id}", response_model=FoodResponse)

def update_food(
    food_id: int,
    food_data: FoodUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    food = db.get(Food, food_id)

    if food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found",
        )

    update_data = food_data.model_dump(exclude_unset=True)
    old_image_url = food.image_url
    changes = _describe_changes(food, update_data)

    for field, value in update_data.items():
        setattr(food, field, value)

    if changes:
        record(db, admin, "food.update", "food", food.id, f"{food.name}: {changes}")

    db.commit()
    db.refresh(food)

    # The photo was replaced or removed: delete the old uploaded file.
    if "image_url" in update_data and food.image_url != old_image_url:
        delete_uploaded_image(old_image_url)

    attach_ratings(db, [food])
    return food

_FIELD_LABELS = {
    "name": "name",
    "description": "description",
    "price": "price",
    "category": "category",
    "image_url": "photo",
    "is_available": "availability",
}


def _describe_changes(food: Food, update_data: dict) -> str:
    """Short summary of what an update changes, for the activity log."""
    parts = []
    for field, value in update_data.items():
        old = getattr(food, field)
        if old == value:
            continue
        if field == "is_available":
            parts.append("made available" if value else "made unavailable")
        elif field in ("price", "category", "name"):
            parts.append(f"{_FIELD_LABELS[field]} {old} → {value}")
        else:
            parts.append(f"{_FIELD_LABELS.get(field, field)} changed")
    return ", ".join(parts)


@router.put("/{food_id}/sold-out", response_model=FoodResponse)
def set_food_sold_out(
    food_id: int,
    update: FoodSoldOutUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """
    Admin: mark a food sold out for the rest of today (it comes back
    automatically at midnight, restaurant time), or back on sale now.
    """
    food = db.get(Food, food_id)
    if food is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food not found",
        )

    if update.sold_out:
        food.sold_out_until = next_midnight()
        record(db, admin, "food.sold_out", "food", food.id, f"{food.name} sold out for today")
    else:
        food.sold_out_until = None
        record(db, admin, "food.back_on_sale", "food", food.id, f"{food.name} back on sale")

    db.commit()
    db.refresh(food)
    attach_ratings(db, [food])
    return food
