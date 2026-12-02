import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# Ethiopian mobile number: 09XXXXXXXX or +2519XXXXXXXX (also 9XXXXXXXX).
ETHIOPIAN_PHONE_PATTERN = r"(\+251|0)?9\d{8}"


def validate_ethiopian_phone(value: str) -> str:
    value = value.strip()

    if not re.fullmatch(ETHIOPIAN_PHONE_PATTERN, value):
        raise ValueError("Invalid Ethiopian phone number (use 09XXXXXXXX or +2519XXXXXXXX)")

    return value


def validate_password_strength(value: str) -> str:
    if not any(char.isupper() for char in value):
        raise ValueError("Password must contain an uppercase letter")

    if not any(char.islower() for char in value):
        raise ValueError("Password must contain a lowercase letter")

    if not any(char.isdigit() for char in value):
        raise ValueError("Password must contain a number")

    if not any(not char.isalnum() for char in value):
        raise ValueError("Password must contain a special character")

    return value


class UserCreate(BaseModel):
    full_name: str = Field(min_length=3, max_length=100)
    phone: str = Field(min_length=9, max_length=13)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return validate_ethiopian_phone(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    phone: str | None = None
    email: EmailStr
    role: str
    # False for Google-only accounts, so the app shows "Set password"
    # instead of "Change password".
    has_password: bool = True


class UserUpdate(BaseModel):
    """Fields a user may change on their own profile. Omitted = unchanged."""

    full_name: str | None = Field(default=None, min_length=3, max_length=100)
    phone: str | None = Field(default=None, min_length=9, max_length=13)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return value

        value = value.strip()
        if len(value) < 3:
            raise ValueError("Full name must be at least 3 characters")

        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        return None if value is None else validate_ethiopian_phone(value)


class ChangePasswordRequest(BaseModel):
    # Not needed when a Google-only account sets its first password.
    current_password: str | None = None
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class GoogleAuthRequest(BaseModel):
    # The Google ID token (a JWT) the app received from Google sign-in.
    id_token: str = Field(min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
