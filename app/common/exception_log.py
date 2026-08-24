"""Standardized exception logging for controllers and services."""

from fastapi import Request

from app.common.logger import get_logger

logger = get_logger("exception_log")


def controller_exception_log(request: Request, exc: Exception) -> None:
    """Log an exception escaping a controller, with route context."""
    logger.error(
        "CONTROLLER ERROR | %s %s | %s: %s",
        request.method,
        request.url.path,
        type(exc).__name__,
        exc,
        exc_info=True,
    )


def service_exception_log(service_name: str, action: str, exc: Exception) -> None:
    """Log an exception raised inside a service function."""
    logger.error(
        "SERVICE ERROR | %s.%s | %s: %s",
        service_name,
        action,
        type(exc).__name__,
        exc,
        exc_info=True,
    )
