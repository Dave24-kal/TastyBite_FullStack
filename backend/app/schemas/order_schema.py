from datetime import datetime
from typing import Literal
from decimal import Decimal

from pydantic import AliasPath, BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import validate_ethiopian_phone

# Cash on delivery is the only option until an online payment provider
# (e.g. Telebirr or Chapa) is integrated.
PaymentMethod = Literal["cash_on_delivery"]


class OrderItemCreate(BaseModel):
    food_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=3, max_length=100)
    customer_phone: str = Field(min_length=9, max_length=13)
    delivery_address: str = Field(min_length=5, max_length=500)
    payment_method: PaymentMethod = "cash_on_delivery"
    items: list[OrderItemCreate] = Field(min_length=1)

    @field_validator("customer_name", "delivery_address")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty")
        return value

    @field_validator("customer_phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return validate_ethiopian_phone(value)


class OrderItemResponse(BaseModel):
    id: int
    food_id: int

    food_name: str = Field(
        validation_alias=AliasPath("food", "name")
    )
    food_image_url: str | None = Field(
        validation_alias=AliasPath("food", "image_url")
    )

    quantity: int
    unit_price: Decimal

    model_config = ConfigDict(from_attributes=True)

class RiderBrief(BaseModel):
    id: int
    full_name: str
    phone: str

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: int
    user_id: int
    customer_name: str
    customer_phone: str
    delivery_address: str
    total_amount: Decimal
    payment_method: str
    status: str
    created_at: datetime
    # The delivery rider, once an admin has assigned one.
    rider: RiderBrief | None = None
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)

OrderStatus = Literal[
    "pending",
    "confirmed",
    "preparing",
    "ready",
    "delivered",
    "cancelled",
]


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderRiderUpdate(BaseModel):
    # null = unassign.
    rider_id: int | None