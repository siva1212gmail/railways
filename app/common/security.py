"""JWT + password primitives (bcrypt).

Login flows call create_access_token(data) with {"sub": user_id, "role": ...};
common/auth_helper.py decodes tokens via decode_access_token().
"""

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from app.config.settings import settings


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password with bcrypt (returns utf-8 string)."""
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(data: dict[str, Any]) -> str:
    """Encode a JWT containing the given claims plus an `exp` claim."""
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRY_MINUTES)
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode a JWT.

    Raises jwt.ExpiredSignatureError / jwt.InvalidTokenError — callers
    (auth_helper) translate these into 401 responses.
    """
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
