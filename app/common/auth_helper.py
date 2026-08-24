"""Authentication dependency — decodes JWTs issued by common/security.py.

Protected routes add `current_user: dict = Depends(get_current_user)`;
public routes simply OMIT the dependency (auth is opt-in per route).
"""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.common.logger import get_logger
from app.common.security import decode_access_token

logger = get_logger("auth_helper")

# HTTPBearer -> /docs "Authorize" dialog shows a simple PASTE-YOUR-TOKEN box
# (the raw JWT from POST /auth/login goes here as-is, no "Bearer " prefix).
bearer_scheme = HTTPBearer(
    auto_error=False,
    description="JWT from POST /api/v1/auth/login (data.access_token) — paste WITHOUT the 'Bearer ' prefix",
)

_UNAUTHORIZED_HEADERS = {"WWW-Authenticate": "Bearer"}


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """Return the decoded JWT payload ({"sub": user_id, "role": ...}) or raise 401."""
    if credentials is None or not credentials.credentials:
        logger.warning("Rejected request without Authorization header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers=_UNAUTHORIZED_HEADERS,
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        logger.warning("Rejected expired token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers=_UNAUTHORIZED_HEADERS,
        ) from exc
    except jwt.InvalidTokenError as exc:
        logger.warning("Rejected invalid token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers=_UNAUTHORIZED_HEADERS,
        ) from exc

    if not payload.get("sub"):
        logger.warning("Rejected token without subject claim")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload missing subject",
            headers=_UNAUTHORIZED_HEADERS,
        )

    return payload
