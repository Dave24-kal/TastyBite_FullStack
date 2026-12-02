from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _strip_required(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("This field cannot be empty")
    return value


class AddressCreate(BaseModel):
    label: str = Field(min_length=1, max_length=50)
    address: str = Field(min_length=5, max_length=500)
    is_default: bool = False

    @field_validator("label", "address")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return _strip_required(value)


class AddressUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=50)
    address: str | None = Field(default=None, min_length=5, max_length=500)
    is_default: bool | None = None

    @field_validator("label", "address")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return None if value is None else _strip_required(value)


class AddressResponse(BaseModel):
    id: int
    label: str
    address: str
    is_default: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
