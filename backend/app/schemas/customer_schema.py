from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr


class CustomerSummary(BaseModel):
    """A customer as the admin sees them, with order statistics."""

    id: int
    full_name: str
    email: EmailStr
    phone: str | None
    is_active: bool
    sign_in_method: Literal["password", "google", "google+password"]
    created_at: datetime
    order_count: int
    # Total of delivered and in-progress orders (cancelled ones excluded).
    total_spent: Decimal
    last_order_at: datetime | None


class CustomerStatusUpdate(BaseModel):
    is_active: bool
