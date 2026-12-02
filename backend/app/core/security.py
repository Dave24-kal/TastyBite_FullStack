import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.core.config import (
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
)


# Password hashing configuration.
password_hash = PasswordHash.recommended()


# Hash a user's password before storing it in the database.
def hash_password(password: str) -> str:
    return password_hash.hash(password)


# Verify a submitted password against its stored hash.
def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


# Create a JWT access token for an authenticated user.
def create_access_token(user_id: int, email: str) -> str:

    # Get the current time in UTC.
    now = datetime.now(timezone.utc)

    # Calculate when the token should expire.
    expires_at = now + timedelta(
        minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    )

    # Store the user's identity and token timestamps in the payload.
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": expires_at,
    }

    # Sign the payload and return the encoded JWT.
    token = jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    return token


# ==============================================================================
# PASSWORD RESET TOKEN FUNCTIONS
# ==============================================================================

RESET_TOKEN_EXPIRE_MINUTES = 30


def generate_reset_token() -> str:
    """Return a cryptographically secure, URL-safe 64-character token."""
    # 48 random bytes -> 64 base64url characters.
    return secrets.token_urlsafe(48)


def _hash_reset_token(token: str) -> str:
    """
    Only the SHA-256 hash of a reset token is stored in the database, so a
    leaked database row cannot be used to reset someone's password.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_reset_token_for_user(db: Session, user_id: int) -> str:
    """
    Create a reset token for the user, valid for 30 minutes, replacing any
    previous one. Returns the plain token (to be emailed); stores its hash.
    """
    user = db.get(User, user_id)
    if user is None:
        raise ValueError(f"User {user_id} not found")

    token = generate_reset_token()

    user.reset_token = _hash_reset_token(token)
    user.reset_token_expires = datetime.now(timezone.utc) + timedelta(
        minutes=RESET_TOKEN_EXPIRE_MINUTES
    )
    db.commit()

    return token


def verify_reset_token(db: Session, token: str):
    """Return the user owning `token` if it exists and has not expired, else None."""
    if not token:
        return None

    user = db.scalar(
        select(User).where(User.reset_token == _hash_reset_token(token))
    )

    if user is None or user.reset_token_expires is None:
        return None

    expires = user.reset_token_expires
    # A TIMESTAMP (without time zone) column returns a naive datetime, and
    # comparing naive with aware datetimes raises TypeError. Treat it as UTC.
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) > expires:
        return None

    return user


def clear_reset_token(db: Session, user_id: int, commit: bool = True) -> None:
    """
    Invalidate the user's reset token so it can only be used once.
    Pass commit=False to commit it together with other changes (for example
    the new password) in a single transaction.
    """
    user = db.get(User, user_id)
    if user is None:
        return

    user.reset_token = None
    user.reset_token_expires = None

    if commit:
        db.commit()
