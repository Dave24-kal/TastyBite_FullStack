import csv
import io
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import Date, case, cast, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.clock import RESTAURANT_TZ, restaurant_today, start_of_day
from app.core.config import RESTAURANT_TIMEZONE
from app.core.database import get_db
from app.core.dependencies import get_current_admin
from app.models.food import Food
from app.models.order import Order, OrderItem
from app.models.user import User


router = APIRouter(prefix="/admin/reports", tags=["Admin Reports"])

DB = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(get_current_admin)]
Days = Annotated[int, Query(ge=1, le=365, description="How many days back, including today")]


class DayStats(BaseModel):
    date: date
    # Orders placed that day, not counting cancelled ones.
    orders: int
    # Money from orders placed that day that have been delivered.
    revenue: Decimal


class TopFood(BaseModel):
    food_id: int
    name: str
    quantity: int
    revenue: Decimal


class SalesTotals(BaseModel):
    orders: int
    delivered_orders: int
    cancelled_orders: int
    revenue: Decimal
    average_order_value: Decimal


class SalesReport(BaseModel):
    start_date: date
    end_date: date
    days: list[DayStats]
    totals: SalesTotals
    top_foods: list[TopFood]


def _period(days: int) -> tuple[date, date]:
    end = restaurant_today()
    return end - timedelta(days=days - 1), end


def _local_date():
    """The order's date on the restaurant's clock (SQL expression)."""
    return cast(func.timezone(RESTAURANT_TIMEZONE, Order.created_at), Date)


@router.get("/sales", response_model=SalesReport)
def sales_report(db: DB, admin: Admin, days: Days = 30, top: Annotated[int, Query(ge=1, le=50)] = 10):
    """
    Admin: orders and revenue per day, totals, and best-selling foods for
    the last `days` days (restaurant time). Revenue counts delivered orders
    only; best-sellers count every order that wasn't cancelled.
    """
    start, end = _period(days)
    since = start_of_day(start)
    not_cancelled = Order.status != "cancelled"
    delivered_amount = case((Order.status == "delivered", Order.total_amount), else_=0)

    rows = db.execute(
        select(
            _local_date().label("day"),
            func.sum(case((not_cancelled, 1), else_=0)),
            func.coalesce(func.sum(delivered_amount), 0),
        )
        .where(Order.created_at >= since)
        .group_by("day")
    ).all()
    by_day = {day: (orders or 0, Decimal(revenue)) for day, orders, revenue in rows}

    series = [
        DayStats(date=day, orders=by_day.get(day, (0, 0))[0], revenue=by_day.get(day, (0, Decimal(0)))[1])
        for day in (start + timedelta(days=i) for i in range(days))
    ]

    counts = db.execute(
        select(
            func.sum(case((not_cancelled, 1), else_=0)),
            func.sum(case((Order.status == "delivered", 1), else_=0)),
            func.sum(case((Order.status == "cancelled", 1), else_=0)),
            func.coalesce(func.sum(delivered_amount), 0),
        ).where(Order.created_at >= since)
    ).one()
    orders, delivered, cancelled, revenue = (counts[0] or 0, counts[1] or 0, counts[2] or 0, Decimal(counts[3]))

    top_rows = db.execute(
        select(
            Food.id,
            Food.name,
            func.sum(OrderItem.quantity).label("quantity"),
            func.sum(OrderItem.quantity * OrderItem.unit_price),
        )
        .join(OrderItem, OrderItem.food_id == Food.id)
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.created_at >= since, not_cancelled)
        .group_by(Food.id, Food.name)
        .order_by(func.sum(OrderItem.quantity).desc(), Food.name)
        .limit(top)
    ).all()

    return SalesReport(
        start_date=start,
        end_date=end,
        days=series,
        totals=SalesTotals(
            orders=orders,
            delivered_orders=delivered,
            cancelled_orders=cancelled,
            revenue=revenue,
            average_order_value=(revenue / delivered).quantize(Decimal("0.01")) if delivered else Decimal("0.00"),
        ),
        top_foods=[
            TopFood(food_id=food_id, name=name, quantity=quantity, revenue=Decimal(amount))
            for food_id, name, quantity, amount in top_rows
        ],
    )


@router.get("/orders.csv")
def export_orders_csv(db: DB, admin: Admin, days: Days = 30):
    """Admin: every order of the last `days` days as a CSV file (for Excel)."""
    start, end = _period(days)

    orders = db.scalars(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.food))
        .where(Order.created_at >= start_of_day(start))
        .order_by(Order.created_at, Order.id)
    ).all()

    buffer = io.StringIO()
    # BOM so Excel opens the UTF-8 file (Amharic names, "×") correctly.
    buffer.write("﻿")
    writer = csv.writer(buffer)
    writer.writerow([
        "Order ID", "Date", "Time", "Customer", "Phone", "Delivery address",
        "Items", "Total (ETB)", "Status", "Payment", "Rider",
    ])

    for order in orders:
        placed = order.created_at.astimezone(RESTAURANT_TZ)
        writer.writerow([
            order.id,
            placed.strftime("%Y-%m-%d"),
            placed.strftime("%H:%M"),
            order.customer_name,
            order.customer_phone,
            order.delivery_address,
            "; ".join(f"{item.quantity} × {item.food.name}" for item in order.items),
            f"{order.total_amount:.2f}",
            order.status,
            order.payment_method.replace("_", " "),
            order.rider.full_name if order.rider else "",
        ])

    filename = f"tastybite-orders-{start}-to-{end}.csv"
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
