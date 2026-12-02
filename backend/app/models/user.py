from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
)

    full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
)

    # Nullable: users who sign up with Google have no phone until they add one.
    phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        unique= True
)

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
)
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="customer",
        server_default="customer"
)    
       
    # Nullable: Google-only accounts have no password (they can set one via
    # "Forgot password").
    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
)

    # Admins can disable a customer account; disabled users can't sign in
    # or use an existing token.
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    # Google's stable account ID (the ID token's "sub" claim).
    google_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        unique=True,
    )

    reset_token: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    
    reset_token_expires: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
)

    @property
    def has_password(self) -> bool:
        """False for Google-only accounts that never set a password."""
        return self.password_hash is not None
