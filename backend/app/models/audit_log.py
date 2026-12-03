from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.user import Base


class AuditLog(Base):
    """One change made by an administrator (who, what, when)."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)

    # NULL if that admin's account was later deleted.
    admin_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # e.g. "order.status", "food.update", "customer.disable"
    action: Mapped[str] = mapped_column(String(50), nullable=False)

    # What was changed: "order", "food", "customer", "review", "rider",
    # "admin" or "category", and its id when it has one.
    entity_type: Mapped[str] = mapped_column(String(30), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    # Human-readable summary, e.g. "Status pending → confirmed".
    details: Mapped[str] = mapped_column(Text, nullable=False, default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )

    admin: Mapped["User | None"] = relationship("User", lazy="selectin")
