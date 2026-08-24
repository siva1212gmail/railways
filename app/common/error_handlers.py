"""Global exception handlers — every error leaves as the standard envelope.

RequestValidationError is caught here globally, so NO module ever needs
per-endpoint validation error handling (RULES.md §4).
"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.common.constants import (
    AUTH_FAILURE_CODE,
    FAILURE_CODE,
    FAILURE_MESSAGE,
    INTERNAL_SERVER_ERROR_MESSAGE,
    UNAUTHORIZED_MESSAGE,
    VALIDATION_ERROR_MESSAGE,
)
from app.common.logger import get_logger
from app.common.response_helper import build_response

logger = get_logger("error_handlers")


def _sanitized_validation_errors(exc: RequestValidationError) -> list[dict]:
    """Flatten pydantic errors into plain JSON-safe dicts (field/message/type)."""
    return [
        {
            "field": ".".join(str(part) for part in error.get("loc", [])),
            "message": error.get("msg"),
            "type": error.get("type"),
        }
        for error in exc.errors()
    ]


def register_error_handlers(app: FastAPI) -> None:
    """Install global handlers so no route can return a non-envelope error."""

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = _sanitized_validation_errors(exc)
        logger.warning("VALIDATION ERROR | %s %s | %s", request.method, request.url.path, errors)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=build_response(FAILURE_CODE, VALIDATION_ERROR_MESSAGE, {"errors": errors}),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        is_auth_failure = exc.status_code == status.HTTP_401_UNAUTHORIZED
        code = AUTH_FAILURE_CODE if is_auth_failure else FAILURE_CODE
        default_message = UNAUTHORIZED_MESSAGE if is_auth_failure else FAILURE_MESSAGE
        message = str(exc.detail) if exc.detail else default_message
        log_fn = logger.error if exc.status_code >= 500 else logger.warning
        log_fn("HTTP %s | %s %s | %s", exc.status_code, request.method, request.url.path, message)
        return JSONResponse(status_code=exc.status_code, content=build_response(code, message, {}))

    @app.exception_handler(Exception)
    async def handle_unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "UNHANDLED EXCEPTION | %s %s | %s: %s",
            request.method,
            request.url.path,
            type(exc).__name__,
            exc,
            exc_info=True,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=build_response(FAILURE_CODE, INTERNAL_SERVER_ERROR_MESSAGE, {}),
        )
