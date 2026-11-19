from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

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

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session


def generate_reset_token() -> str:
    """
    Generate a secure random token for password reset.
    
    Uses secrets.token_urlsafe() which generates a cryptographically
    secure random token that is URL-safe (no special characters).
    
    Returns:
        A 64-character random string
    """
    return secrets.token_urlsafe(48)


def create_reset_token_for_user(user, db: Session) -> str:
    """
    Create and store a password reset token for a user.
    
    The token expires after 30 minutes. Any previous reset token
    is replaced with the new one.
    
    Args:
        user: The User model instance
        db: Database session
    
    Returns:
        The generated reset token (to be sent via email)
    """
    token = generate_reset_token()
    
    # Token expires in 30 minutes
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    
    # Store token and expiration in database
    user.reset_token = token
    user.reset_token_expires = expires
    
    db.commit()
    
    return token


def verify_reset_token(token: str, db: Session):
    """
    Verify a password reset token and return the user if valid.
    
    A token is valid if:
    1. It exists in the database
    2. It hasn't expired yet
    
    Args:
        token: The reset token to verify
        db: Database session
    
    Returns:
        User object if token is valid, None otherwise
    """
    from app.models.user import User
    
    # Find user with this token
    user = db.scalar(
        select(User).where(User.reset_token == token)
    )
    
    if user is None:
        return None
    
    # Check if token has expired
    if user.reset_token_expires is None:
        return None
    
    now = datetime.now(timezone.utc)
    
    if now > user.reset_token_expires:
        # Token has expired
        return None
    
    return user


def clear_reset_token(user, db: Session) -> None:
    """
    Clear the reset token after successful password reset.
    
    This ensures the token can only be used once.
    
    Args:
        user: The User model instance
        db: Database session
    """
    user.reset_token = None
    user.reset_token_expires = None
    db.commit()
