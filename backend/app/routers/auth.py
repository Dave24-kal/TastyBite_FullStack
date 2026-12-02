from app.core.dependencies import get_current_user
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.email_service import send_password_reset_email
from app.core.security import (
    clear_reset_token,
    create_access_token,
    create_reset_token_for_user,
    hash_password,
    verify_password,
    verify_reset_token,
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
    message = {"message": "If that email exists, a reset link has been sent."}

    normalized_email = str(request_data.email).lower().strip()

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    # SECURITY: Always return success, even if the email doesn't exist.
    if user is None:
        return message

    try:
        token = create_reset_token_for_user(db, user.id)
    except SQLAlchemyError as e:
        db.rollback()
        print(f"❌ Could not store reset token: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not process the request. Please try again later."
        )

    # Never raises. If sending fails, the token is printed to the console
    # so the flow can still be tested.
    send_password_reset_email(user.email, token)

    return message


@router.post(
    "/reset-password",
    status_code=status.HTTP_200_OK
)
def reset_password(
    request_data: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    """
    Reset password using a valid, unexpired, single-use reset token.
    """
    user = verify_reset_token(db, request_data.token.strip())

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )

    try:
        user.password_hash = hash_password(request_data.new_password)
        # Clear the token in the same transaction as the password change,
        # so the token can never outlive a successful reset.
        clear_reset_token(db, user.id, commit=False)
        db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        print(f"❌ Could not reset password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not reset password. Please try again later."
        )

    return {
        "message": "Password has been reset successfully. You can now log in."
    }
