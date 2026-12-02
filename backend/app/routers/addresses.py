from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.address import Address
from app.models.user import User
from app.schemas.address_schema import AddressCreate, AddressResponse, AddressUpdate


router = APIRouter(prefix="/addresses", tags=["Addresses"])

MAX_ADDRESSES_PER_USER = 10

CurrentUser = Annotated[User, Depends(get_current_user)]
DB = Annotated[Session, Depends(get_db)]


def _get_own_address(db: Session, user_id: int, address_id: int) -> Address:
    address = db.scalar(
        select(Address).where(Address.id == address_id, Address.user_id == user_id)
    )
    if address is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Address not found")
    return address


def _clear_other_defaults(db: Session, user_id: int, keep_id: int | None) -> None:
    statement = update(Address).where(Address.user_id == user_id)
    if keep_id is not None:
        statement = statement.where(Address.id != keep_id)
    db.execute(statement.values(is_default=False))


@router.get("/", response_model=list[AddressResponse])
def list_my_addresses(db: DB, current_user: CurrentUser):
    """The user's saved addresses, default first."""
    return db.scalars(
        select(Address)
        .where(Address.user_id == current_user.id)
        .order_by(Address.is_default.desc(), Address.created_at.desc())
    ).all()


@router.post("/", response_model=AddressResponse, status_code=status.HTTP_201_CREATED)
def create_address(address_data: AddressCreate, db: DB, current_user: CurrentUser):
    count = db.scalar(
        select(func.count()).select_from(Address).where(Address.user_id == current_user.id)
    )
    if count >= MAX_ADDRESSES_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You can save up to {MAX_ADDRESSES_PER_USER} addresses.",
        )

    address = Address(
        user_id=current_user.id,
        label=address_data.label,
        address=address_data.address,
        # The first saved address automatically becomes the default.
        is_default=address_data.is_default or count == 0,
    )
    db.add(address)
    db.flush()

    if address.is_default:
        _clear_other_defaults(db, current_user.id, keep_id=address.id)

    db.commit()
    db.refresh(address)
    return address


@router.patch("/{address_id}", response_model=AddressResponse)
def update_address(
    address_id: int, address_data: AddressUpdate, db: DB, current_user: CurrentUser
):
    address = _get_own_address(db, current_user.id, address_id)

    changes = address_data.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in changes.items():
        setattr(address, field, value)

    if changes.get("is_default"):
        _clear_other_defaults(db, current_user.id, keep_id=address.id)

    db.commit()
    db.refresh(address)
    return address


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(address_id: int, db: DB, current_user: CurrentUser):
    address = _get_own_address(db, current_user.id, address_id)
    was_default = address.is_default

    db.delete(address)
    db.flush()

    # Keep exactly one default: promote the most recent remaining address.
    if was_default:
        replacement = db.scalar(
            select(Address)
            .where(Address.user_id == current_user.id)
            .order_by(Address.created_at.desc())
            .limit(1)
        )
        if replacement is not None:
            replacement.is_default = True

    db.commit()
