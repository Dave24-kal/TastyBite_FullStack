from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_admin
from app.models.user import User
from app.models.food import Food
from app.models.order import Order

router = APIRouter(
    prefix="/admin/dashboard",
    tags=["Admin Dashboard"],
)


@router.get("/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    # Count all orders
    total_orders = db.scalar(
        select(func.count()).select_from(Order)
    )

    # Count registered customers (exclude administrators)
    total_customers = db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.role == "customer")
    )

    # Count available foods
    available_foods = db.scalar(
        select(func.count())
        .select_from(Food)
        .where(Food.is_available == True)
    )

    # Count pending orders
    pending_orders = db.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.status == "pending")
    )

    # Money from delivered orders (cancelled or unfinished ones don't count).
    total_revenue = db.scalar(
        select(func.coalesce(func.sum(Order.total_amount), 0))
        .where(Order.status == "delivered")
    )

    return {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "total_customers": total_customers,
        "available_foods": available_foods,
        "pending_orders": pending_orders,
    }

@router.get("/alerts")
def get_order_alerts(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """
    Admin: polled every few seconds by the dashboard to notice new orders.
    latest_order_id grows whenever an order is placed.
    """
    return {
        "pending_orders": db.scalar(
            select(func.count()).select_from(Order).where(Order.status == "pending")
        ),
        "latest_order_id": db.scalar(select(func.max(Order.id))),
    }
