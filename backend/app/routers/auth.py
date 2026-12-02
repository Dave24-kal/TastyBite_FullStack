from app.core.dependencies import ensure_active, get_current_user
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import GOOGLE_CLIENT_IDS
from app.core.database import get_db
from app.core.email_service import send_password_reset_email, send_welcome_email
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
    ChangePasswordRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
    UserLogin,
    UserUpdate,
    ForgotPasswordRequest,
    GoogleAuthRequest,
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
    background_tasks: BackgroundTasks,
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

    # Sent after the response, so a slow mail server doesn't delay sign-up.
    background_tasks.add_task(send_welcome_email, new_user.email, new_user.full_name)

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

    # Google-only accounts have no password_hash; treat them like a wrong
    # password (they can sign in with Google or set one via "Forgot password").
    if user is None or user.password_hash is None or not verify_password(
        user_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    ensure_active(user)

    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }

@router.post("/google", response_model=TokenResponse)
def google_sign_in(
    request_data: GoogleAuthRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Sign in or create an account with Google.

    The app sends the ID token it got from Google. We verify its signature,
    issuer, expiry and audience with Google's public keys, then find or
    create the matching user and return our own JWT, exactly like /login.
    """
    if not GOOGLE_CLIENT_IDS:
        print("❌ Google sign-in attempted but GOOGLE_CLIENT_IDS is not set in .env")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured on the server"
        )

    try:
        claims = google_id_token.verify_oauth2_token(
            request_data.id_token,
            google_requests.Request(),
            audience=GOOGLE_CLIENT_IDS,
        )
    except Exception as e:
        # Bad signature, expired, wrong audience/issuer, or Google's key
        # endpoint unreachable.
        print(f"❌ Google ID token rejected: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google sign-in. Please try again."
        )

    is_new_account = False

    google_id = claims.get("sub")
    email = str(claims.get("email") or "").lower().strip()

    if not google_id or not email or claims.get("email_verified") is not True:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your Google account email is not verified."
        )

    try:
        user = db.scalar(select(User).where(User.google_id == google_id))

        if user is None:
            user = db.scalar(select(User).where(User.email == email))

            if user is not None:
                if user.google_id is not None:
                    # This email is linked to a different Google account.
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="This email is linked to another Google account."
                    )
                # Existing email/password account: link it to Google.
                # Safe because Google has verified the user owns this email.
                user.google_id = google_id
            else:
                full_name = (claims.get("name") or email.split("@")[0]).strip()
                user = User(
                    full_name=full_name[:100],
                    email=email,
                    google_id=google_id,
                    phone=None,
                    password_hash=None,
                )
                db.add(user)
                is_new_account = True

            db.commit()
            db.refresh(user)

    except HTTPException:
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists."
        )
    except SQLAlchemyError as e:
        db.rollback()
        print(f"❌ Google sign-in database error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not sign in. Please try again later."
        )

    ensure_active(user)

    if is_new_account:
        background_tasks.add_task(send_welcome_email, user.email, user.full_name)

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


@router.patch("/me", response_model=UserResponse)
def update_current_user(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the signed-in user's name and/or phone."""
    changes = update_data.model_dump(exclude_unset=True, exclude_none=True)

    new_phone = changes.get("phone")
    if new_phone is not None and new_phone != current_user.phone:
        taken = db.scalar(
            select(User.id).where(User.phone == new_phone, User.id != current_user.id)
        )
        if taken is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Phone number already registered"
            )

    for field, value in changes.items():
        setattr(current_user, field, value)

    try:
        db.commit()
        db.refresh(current_user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Phone number already registered"
        )

    return current_user


@router.post("/change-password", status_code=status.HTTP_200_OK)
def change_password(
    request_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Change the signed-in user's password.

    Accounts that already have a password must send current_password.
    Google-only accounts (no password yet) can set one without it.
    """
    if current_user.password_hash is not None:
        if not request_data.current_password or not verify_password(
            request_data.current_password, current_user.password_hash
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )

        if verify_password(request_data.new_password, current_user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from the current one"
            )

    current_user.password_hash = hash_password(request_data.new_password)
    # Any outstanding reset link is no longer needed.
    clear_reset_token(db, current_user.id, commit=False)
    db.commit()

    return {"message": "Password updated successfully."}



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
