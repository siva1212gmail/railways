"""Auth request/response DTOs."""

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """POST /auth/login body."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class LoginResponse(BaseModel):
    """Token payload returned on successful login."""

    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str
