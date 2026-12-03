from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import get_current_admin
from app.models.order import Order
from app.models.rider import Rider
from app.models.user import User
from app.schemas.user import validate_ethiopian_phone


router = APIRouter(prefix="/admin/riders", tags=["Admin Riders"])

DB = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(get_current_admin)]

IN_PROGRESS = ("pending", "confirmed", "preparing", "ready")


class RiderCreate(BaseModel):
    full_name: str = Field(min_length=3, max_length=100)
    phone: str = Field(min_length=9, max_length=13)

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return validate_ethiopian_phone(value)


class RiderUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=3, max_length=100)
    phone: str | None = Field(default=None, min_length=9, max_length=13)
    is_active: bool | None = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        return None if value is None else validate_ethiopian_phone(value)


class RiderResponse(BaseModel):
    id: int
    full_name: str
    phone: str
    is_active: bool
    created_at: datetime
    # Assigned orders not yet delivered or cancelled.
    current_orders: int
    delivered_orders: int


def _stats(db: Session) -> dict[int, tuple[int, int]]:
    rows = db.execute(
        select(
            Order.rider_id,
            func.sum(case((Order.status.in_(IN_PROGRESS), 1), else_=0)),
            func.sum(case((Order.status == "delivered", 1), else_=0)),
        )
        .where(Order.rider_id.is_not(None))
        .group_by(Order.rider_id)
    ).all()
    return {rider_id: (current or 0, delivered or 0) for rider_id, current, delivered in rows}


def _to_response(rider: Rider, stats: dict[int, tuple[int, int]]) -> RiderResponse:
    current, delivered = stats.get(rider.id, (0, 0))
    return RiderResponse(
        id=rider.id,
        full_name=rider.full_name,
        phone=rider.phone,
        is_active=rider.is_active,
        created_at=rider.created_at,
        current_orders=current,
        delivered_orders=delivered,
    )


def _phone_taken() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Another rider already uses this phone number.",
    )


@router.get("/", response_model=list[RiderResponse])
def list_riders(db: DB, admin: Admin):
    """Admin: all riders (active first) with their delivery counts."""
    riders = db.scalars(
        select(Rider).order_by(Rider.is_active.desc(), Rider.full_name)
    ).all()
    stats = _stats(db)
    return [_to_response(rider, stats) for rider in riders]


@router.post("/", response_model=RiderResponse, status_code=status.HTTP_201_CREATED)
def create_rider(data: RiderCreate, db: DB, admin: Admin):
    rider = Rider(full_name=data.full_name, phone=data.phone)
    db.add(rider)

    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise _phone_taken() from None

    record(db, admin, "rider.create", "rider", rider.id,
           f"Added rider {rider.full_name} ({rider.phone})")
    db.commit()
    db.refresh(rider)
    return _to_response(rider, {})


@router.patch("/{rider_id}", response_model=RiderResponse)
def update_rider(rider_id: int, data: RiderUpdate, db: DB, admin: Admin):
    rider = db.get(Rider, rider_id)
    if rider is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rider not found")

    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    descriptions = []

    for field, value in changes.items():
        if getattr(rider, field) == value:
            continue
        if field == "is_active":
            descriptions.append("re-activated" if value else "deactivated")
        else:
            descriptions.append(f"{field.replace('_', ' ')} {getattr(rider, field)} → {value}")
        setattr(rider, field, value)

    if descriptions:
        record(db, admin, "rider.update", "rider", rider.id,
               f"{rider.full_name}: {', '.join(descriptions)}")

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _phone_taken() from None

    db.refresh(rider)
    return _to_response(rider, _stats(db))
