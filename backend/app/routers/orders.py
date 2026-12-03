from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.audit import record
from app.core.dependencies import get_current_admin, get_current_user

from app.models.food import Food
from app.models.rider import Rider

from app.models.order import Order, OrderItem
from app.models.user import User
from app.schemas.common import Page, PageParams, paginate
from app.schemas.order_schema import (
    OrderCreate,
    OrderResponse,
    OrderRiderUpdate,
    OrderStatus,
    OrderStatusUpdate,
)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "/",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order(
    order_data: OrderCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    total_amount = Decimal("0.00")
    order_items = []

    for item_data in order_data.items:
        food = db.scalar(
            select(Food).where(Food.id == item_data.food_id)
        )

        if food is None or not food.is_available:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Food item {item_data.food_id} is unavailable",
            )

        if food.is_sold_out:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{food.name} is sold out for today. Please remove it from your cart.",
            )

        unit_price = Decimal(str(food.price))
        quantity = item_data.quantity

        total_amount += unit_price * quantity

        order_items.append(
            OrderItem(
                food_id=food.id,
                quantity=quantity,
                unit_price=unit_price,
            )
        )

    order = Order(
        user_id=current_user.id,
        customer_name=order_data.customer_name,
        customer_phone=order_data.customer_phone,
        delivery_address=order_data.delivery_address,
        payment_method=order_data.payment_method,
        total_amount=total_amount,
        status="pending",
        items=order_items,
    )

    try:
        db.add(order)
        db.commit()
        db.refresh(order)

        # Load the food relationships required by OrderResponse.
        db.refresh(order, attribute_names=["items"])

        order = db.scalar(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.food)
            )
            .where(Order.id == order.id)
        )

        return order

    except Exception:
        db.rollback()
        raise


@router.get(
    "/my-orders",
    response_model=list[OrderResponse],
)
def get_my_orders(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    orders = db.scalars(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.food)
        )
        .where(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc())
    ).all()

    return orders


@router.get(
    "/",
    response_model=Page[OrderResponse],
)
def get_all_orders(
    db: Annotated[Session, Depends(get_db)],
    current_admin: Annotated[User, Depends(get_current_admin)],
    params: Annotated[PageParams, Depends()],
    status_filter: Annotated[
        OrderStatus | None,
        Query(alias="status", description="Only orders with this status"),
    ] = None,
    search: Annotated[
        str | None,
        Query(max_length=100, description="Order ID, customer name or phone"),
    ] = None,
    user_id: Annotated[
        int | None,
        Query(description="Only this customer's orders"),
    ] = None,
):
    """Admin: one page of orders, newest first, with optional filters."""
    statement = (
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.food)
        )
        .order_by(Order.created_at.desc(), Order.id.desc())
    )

    if status_filter is not None:
        statement = statement.where(Order.status == status_filter)

    if user_id is not None:
        statement = statement.where(Order.user_id == user_id)

    search = (search or "").strip().lstrip("#")
    if search:
        pattern = f"%{search}%"
        conditions = [
            Order.customer_name.ilike(pattern),
            Order.customer_phone.ilike(pattern),
        ]
        if search.isdigit():
            conditions.append(Order.id == int(search))
        statement = statement.where(or_(*conditions))

    return paginate(db, statement, params)


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
)
def get_order(
    order_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_admin: Annotated[User, Depends(get_current_admin)],
):
    """Admin: a single order with its items."""
    order = db.scalar(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food))
        .where(Order.id == order_id)
    )

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    return order


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
)
def update_order_status(
    order_id: int,
    status_data: OrderStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_admin: Annotated[User, Depends(get_current_admin)],
):
    # Find the order and load its items and related food.
    order = db.scalar(
        select(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.food)
        )
        .where(Order.id == order_id)
    )

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    # Define which status changes are allowed.
    # IMPORTANT: This dictionary must be outside the "if order is None" block.
    allowed_transitions = {
        "pending": {"confirmed", "cancelled"},
        "confirmed": {"preparing", "cancelled"},
        "preparing": {"ready", "cancelled"},
        "ready": {"delivered"},
        "delivered": set(),
        "cancelled": set(),
    }

    new_status = status_data.status

    # Prevent updating an order to its current status.
    if new_status == order.status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Order is already {order.status}",
        )

    # Check whether the requested transition is allowed.
    allowed_next_statuses = allowed_transitions.get(order.status, set())

    if new_status not in allowed_next_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot change order status from "
                f"'{order.status}' to '{new_status}'"
            ),
        )

    # Save the new status to the database.
    record(db, current_admin, "order.status", "order", order.id,
           f"Status {order.status} → {new_status}")
    order.status = new_status

    try:
        db.commit()
        db.refresh(order)

        # Reload relationships for the response.
        order = db.scalar(
            select(Order)
            .options(
                selectinload(Order.items).selectinload(OrderItem.food)
            )
            .where(Order.id == order_id)
        )

        return order

    except Exception:
        db.rollback()
        raise


@router.post(
    "/{order_id}/cancel",
    response_model=OrderResponse,
)
def cancel_my_order(
    order_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Let a customer cancel their own order while it is still pending.
    Once the restaurant confirms it, only an admin can cancel it.
    """
    order = db.scalar(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food))
        .where(Order.id == order_id, Order.user_id == current_user.id)
        # Lock the row so a concurrent admin status change can't interleave.
        .with_for_update(of=Order)
    )

    # 404 (not 403) for other users' orders, so order IDs can't be probed.
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    if order.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"This order is already {order.status} and can no longer "
                "be cancelled. Please contact the restaurant."
            ),
        )

    order.status = "cancelled"
    db.commit()

    return db.scalar(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food))
        .where(Order.id == order_id)
    )


FINAL_STATUSES = {"delivered", "cancelled"}


@router.put(
    "/{order_id}/rider",
    response_model=OrderResponse,
)
def assign_rider(
    order_id: int,
    rider_data: OrderRiderUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_admin: Annotated[User, Depends(get_current_admin)],
):
    """Admin: assign a delivery rider to an order, or unassign (rider_id null)."""
    order = db.get(Order, order_id)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    if order.status in FINAL_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This order is already {order.status}; its rider can't be changed.",
        )

    previous = order.rider.full_name if order.rider else None

    if rider_data.rider_id is None:
        order.rider_id = None
        details = f"Rider {previous} unassigned" if previous else "No rider"
    else:
        rider = db.get(Rider, rider_data.rider_id)
        if rider is None or not rider.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Choose an active rider.",
            )
        order.rider_id = rider.id
        details = (
            f"Rider {previous} → {rider.full_name}" if previous
            else f"Rider {rider.full_name} assigned"
        )

    record(db, current_admin, "order.rider", "order", order.id, details)
    db.commit()

    return db.scalar(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food))
        .where(Order.id == order_id)
        .execution_options(populate_existing=True)
    )
