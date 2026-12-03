from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import record
from app.core.database import get_db
from app.core.dependencies import get_current_admin
from app.core.security import hash_password
from app.models.user import User
from app.schemas.user import validate_password_strength


router = APIRouter(prefix="/admin/admins", tags=["Admin Accounts"])

DB = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(get_current_admin)]


class AdminAccount(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    is_active: bool
    created_at: datetime
    is_you: bool


class AdminCreate(BaseModel):
    """
    Add an administrator. If the email already has an account it is promoted
    (name and password are ignored); otherwise a new account is created and
    full_name and password are required.
    """

    email: EmailStr
    full_name: str | None = Field(default=None, min_length=3, max_length=100)
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str | None) -> str | None:
        return None if value is None else validate_password_strength(value)


class AdminUpdate(BaseModel):
    # false = can't sign in; true = re-enabled.
    is_active: bool | None = None
    # true = no longer an admin (becomes a regular customer account).
    remove_admin: bool = False


def _to_account(user: User, me: User) -> AdminAccount:
    return AdminAccount(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        is_active=user.is_active,
        created_at=user.created_at,
        is_you=user.id == me.id,
    )


def _active_admin_count(db: Session) -> int:
    return db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.role == "admin", User.is_active.is_(True))
    ) or 0


@router.get("/", response_model=list[AdminAccount])
def list_admins(db: DB, admin: Admin):
    """Admin: all administrator accounts, active first."""
    admins = db.scalars(
        select(User)
        .where(User.role == "admin")
        .order_by(User.is_active.desc(), User.full_name)
    ).all()
    return [_to_account(user, admin) for user in admins]


@router.post("/", response_model=AdminAccount, status_code=status.HTTP_201_CREATED)
def add_admin(data: AdminCreate, db: DB, admin: Admin):
    """Admin: create a new administrator, or promote an existing account."""
    email = str(data.email).lower().strip()
    user = db.scalar(select(User).where(User.email == email))

    if user is not None:
        if user.role == "admin":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This account is already an administrator.",
            )
        user.role = "admin"
        user.is_active = True
        db.flush()
        record(db, admin, "admin.promote", "admin", user.id,
               f"Made {user.full_name} ({user.email}) an administrator")
    else:
        if not data.full_name or not data.password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No account uses this email. Enter a full name and password to create one.",
            )
        user = User(
            full_name=data.full_name.strip(),
            email=email,
            password_hash=hash_password(data.password),
            role="admin",
        )
        db.add(user)
        db.flush()
        record(db, admin, "admin.create", "admin", user.id,
               f"Created administrator {user.full_name} ({user.email})")

    db.commit()
    db.refresh(user)
    return _to_account(user, admin)


@router.patch("/{admin_id}", response_model=AdminAccount)
def update_admin(admin_id: int, data: AdminUpdate, db: DB, admin: Admin):
    """Admin: disable / re-enable another administrator, or remove their admin role."""
    user = db.get(User, admin_id)

    if user is None or user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Administrator not found",
        )

    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You can't disable or remove your own administrator account.",
        )

    takes_away_access = data.remove_admin or data.is_active is False
    if takes_away_access and user.is_active and _active_admin_count(db) <= 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one active administrator is required.",
        )

    if data.remove_admin:
        user.role = "customer"
        record(db, admin, "admin.remove", "admin", user.id,
               f"Removed administrator role from {user.full_name} ({user.email})")
    elif data.is_active is not None and data.is_active != user.is_active:
        user.is_active = data.is_active
        record(db, admin, "admin.enable" if data.is_active else "admin.disable", "admin", user.id,
               f"{'Re-enabled' if data.is_active else 'Disabled'} administrator "
               f"{user.full_name} ({user.email})")

    db.commit()
    db.refresh(user)
    return _to_account(user, admin)
