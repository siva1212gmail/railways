"""Reusable decorators — role-based authorization layered ON TOP of authentication.

Authentication (get_current_user) proves WHO the user is; this decorator
checks WHAT their token's `role` claim allows. Two separate mechanisms.
"""

from functools import wraps

from fastapi import HTTPException, status

from app.common.constants import FORBIDDEN_MESSAGE, UNAUTHORIZED_MESSAGE
from app.common.logger import get_logger

logger = get_logger("decorators")


def require_role(*allowed_roles: str):
    """Authorize the current user's role before the endpoint body runs.

    The endpoint MUST also declare the auth dependency:

        @router.get("/admin-only")
        @require_role("admin")
        async def admin_only(current_user: dict = Depends(get_current_user)):
            ...
    """

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get("current_user")
            if not current_user:
                # require_role used without the get_current_user dependency
                raise HTTPException(status.HTTP_401_UNAUTHORIZED, UNAUTHORIZED_MESSAGE)
            role = current_user.get("role")
            if allowed_roles and role not in allowed_roles:
                logger.warning(
                    "Role '%s' denied for %s (requires one of: %s)",
                    role,
                    func.__name__,
                    ", ".join(allowed_roles),
                )
                raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN_MESSAGE)
            return await func(*args, **kwargs)

        return wrapper

    return decorator
