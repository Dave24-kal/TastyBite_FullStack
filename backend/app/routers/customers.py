from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.audit import record
from app.core.dependencies import get_current_admin

from app.models.order import Order
from app.models.user import User
from app.schemas.common import Page, PageParams, paginate
from app.schemas.customer_schema import CustomerStatusUpdate, CustomerSummary


router = APIRouter(prefix="/admin/customers", tags=["Admin Customers"])

DB = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(get_current_admin)]


def _order_stats_subquery():
    """Per-user order count, money spent (not counting cancelled orders)
    and the date of their latest order."""
    return (
        select(
            Order.user_id.label("user_id"),
            func.count(Order.id).label("order_count"),
            func.coalesce(
                func.sum(
                    case((Order.status != "cancelled", Order.total_amount), else_=0)
                ),
                0,
            ).label("total_spent"),
            func.max(Order.created_at).label("last_order_at"),
        )
        .group_by(Order.user_id)
        .subquery()
    )


def _customer_statement():
    stats = _order_stats_subquery()
    return (
        select(
            User,
            func.coalesce(stats.c.order_count, 0).label("order_count"),
            func.coalesce(stats.c.total_spent, 0).label("total_spent"),
            stats.c.last_order_at.label("last_order_at"),
        )
        .outerjoin(stats, stats.c.user_id == User.id)
        .where(User.role == "customer")
    )


def _to_summary(user: User, order_count, total_spent, last_order_at) -> CustomerSummary:
    if user.google_id and user.password_hash:
        method = "google+password"
    elif user.google_id:
        method = "google"
    else:
        method = "password"

    return CustomerSummary(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        is_active=user.is_active,
        sign_in_method=method,
        created_at=user.created_at,
        order_count=order_count,
        total_spent=Decimal(total_spent),
        last_order_at=last_order_at,
    )


@router.get("/", response_model=Page[CustomerSummary])
def list_customers(
    db: DB,
    admin: Admin,
    params: Annotated[PageParams, Depends()],
    search: Annotated[
        str | None, Query(max_length=100, description="Name, email or phone")
    ] = None,
    account_status: Annotated[
        Literal["active", "disabled"] | None, Query(alias="status")
    ] = None,
    sort: Annotated[
        Literal["newest", "most_orders", "top_spenders"], Query()
    ] = "newest",
):
    """Admin: one page of customers with their order statistics."""
    statement = _customer_statement()

    search = (search or "").strip()
    if search:
        pattern = f"%{search}%"
        statement = statement.where(
            or_(
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
                User.phone.ilike(pattern),
            )
        )

    if account_status is not None:
        statement = statement.where(User.is_active.is_(account_status == "active"))

    columns = statement.selected_columns
    order_columns = {
        "newest": [User.created_at.desc()],
        "most_orders": [columns.order_count.desc(), User.created_at.desc()],
        "top_spenders": [columns.total_spent.desc(), User.created_at.desc()],
    }[sort]
    statement = statement.order_by(*order_columns, User.id.desc())

    page = paginate(db, statement, params, scalars=False)
    page["items"] = [_to_summary(*row) for row in page["items"]]
    return page


def _get_customer_row(db: Session, customer_id: int):
    row = db.execute(_customer_statement().where(User.id == customer_id)).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found",
        )
    return row


@router.get("/{customer_id}", response_model=CustomerSummary)
def get_customer(customer_id: int, db: DB, admin: Admin):
    """Admin: one customer. Their orders: GET /orders/?user_id=<id>."""
    return _to_summary(*_get_customer_row(db, customer_id))


@router.patch("/{customer_id}", response_model=CustomerSummary)
def update_customer_status(
    customer_id: int, update: CustomerStatusUpdate, db: DB, admin: Admin
):
    """
    Admin: disable or re-enable a customer account. A disabled customer
    can't sign in, and their existing session stops working immediately.
    Their order history is kept.
    """
    user, *_ = _get_customer_row(db, customer_id)  # 404s for admins too

    if user.is_active != update.is_active:
        record(
            db, admin,
            "customer.enable" if update.is_active else "customer.disable",
            "customer", user.id,
            f"{'Re-enabled' if update.is_active else 'Disabled'} {user.full_name} ({user.email})",
        )

    user.is_active = update.is_active
    db.commit()

    return _to_summary(*_get_customer_row(db, customer_id))
