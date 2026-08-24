"""User request/response DTOs — all validation happens here, never in controllers."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

_PHONE_ERROR = "phone must contain 7-15 digits (spaces/+/- allowed)"


def _validate_phone(value: Optional[str]) -> Optional[str]:
    """Shared business rule: a phone must contain 7-15 digits."""
    if value is None:
        return value
    digits = sum(char.isdigit() for char in value)
    if not 7 <= digits <= 15:
        raise ValueError(_PHONE_ERROR)
    return value.strip()


class SignupRequest(BaseModel):
    """POST /user/signup body."""

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=20)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: Optional[str]) -> Optional[str]:
        return _validate_phone(value)


class UserUpdateRequest(BaseModel):
    """PUT /user/update-user/{user_id} body — partial update of own profile."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: Optional[str]) -> Optional[str]:
        return _validate_phone(value)


class UserResponse(BaseModel):
    """User data as returned in envelopes — NEVER includes hashed_password."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    phone: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime
