"""Standard response envelope builder — the ONLY way controllers/services respond.

Shape: {"code": "SUCCESS" | "FAILURE" | "AUTH_FAILURE", "message": "...", "data": {}}
Never return raw dicts from a controller or service.
"""

from typing import Any

from app.common.constants import FAILURE_CODE, SUCCESS_CODE, SUCCESS_MESSAGE


def build_response(code: str, message: str, data: Any = None) -> dict:
    """Return the standard response envelope."""
    return {"code": code, "message": message, "data": data if data is not None else {}}


def success_response(message: str = SUCCESS_MESSAGE, data: Any = None) -> dict:
    """Convenience wrapper for SUCCESS_CODE responses."""
    return build_response(SUCCESS_CODE, message, data)


def failure_response(message: str, data: Any = None) -> dict:
    """Convenience wrapper for FAILURE_CODE responses."""
    return build_response(FAILURE_CODE, message, data)
