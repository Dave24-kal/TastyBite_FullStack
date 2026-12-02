from app.core.dependencies import get_current_user
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password
)
from app.models.user import User
from app.schemas.user import (
    TokenResponse,
    UserCreate,
    UserResponse, 
    UserLogin,
    ForgotPasswordRequest,
    ResetPasswordRequest
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    email = str(user_data.email).lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )
    
    existing_phone = db.scalar(
        select(User).where(User.phone == user_data.phone)
    )

    if existing_phone:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Phone number already registered"
        )

    new_user = User(
        full_name=user_data.full_name,
        phone=user_data.phone,
        email=email,
        password_hash=hash_password(user_data.password)
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or phone number already registered"
    )

    return new_user


@router.post("/login", response_model=TokenResponse)

def login(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    normalized_email = str(user_data.email).lower().strip()

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if user is None or not verify_password(
        user_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }

@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),
):
    return current_user



@router.post(
    "/forgot-password",
    status_code=status.HTTP_200_OK
)
def forgot_password(
    request_data: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Request a password reset email.
    
    Returns the same response whether the email exists or not
    (security best practice to avoid account enumeration).
    """
    from app.core.security import create_reset_token_for_user
    from app.core.email_service import send_password_reset_email
    
    normalized_email = str(request_data.email).lower().strip()
    
    # Find user by email
    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )
    
    # SECURITY: Always return success, even if email doesn't exist
    # This prevents attackers from discovering which emails are registered
    if user is None:
        return {
            "message": "If that email exists, a reset link has been sent."
        }
    
    # Generate and store reset token
    token = create_reset_token_for_user(user, db)
    
    # Send password reset email
    email_sent = send_password_reset_email(user.email, token)
    
    if not email_sent:
        # DEVELOPMENT MODE: Print token to console if email fails
        print(f"\n{'='*60}")
        print(f"PASSWORD RESET TOKEN (EMAIL NOT SENT)")
        print(f"{'='*60}")
        print(f"Email: {user.email}")
        print(f"Token: {token}")
        print(f"Expires in: 30 minutes")
        print(f"{'='*60}\n")
    
    return {
        "message": "If that email exists, a reset link has been sent."
    }


@router.post(
    "/reset-password",
    status_code=status.HTTP_200_OK
)
def reset_password(
    request_data: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Reset password using a valid reset token.
    
    The token must be valid and not expired.
    """
    from app.core.security import (
        verify_reset_token,
        clear_reset_token,
        hash_password
    )
    
    # Verify the token and get the user
    user = verify_reset_token(request_data.token, db)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    # Hash the new password
    new_password_hash = hash_password(request_data.new_password)
    
    # Update user's password
    user.password_hash = new_password_hash
    
    # Clear the reset token (single-use)
    clear_reset_token(user, db)
    
    return {
        "message": "Password has been reset successfully. You can now log in."
    }
