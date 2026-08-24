"""Application entrypoint — FastAPI instance, middleware, error handlers, routers.

Layering reminder (see RULES.md): controllers -> services -> models.
Register one router block per module below; never add business logic here.
"""

from fastapi import FastAPI

from app.common.api_config import APIPrefix
from app.common.constants import SUCCESS_CODE, SUCCESS_MESSAGE
from app.common.error_handlers import register_error_handlers
from app.common.middleware import register_middleware
from app.common.response_helper import build_response
from app.config.settings import settings
from app.modules.assignment.controller.assignment_controller import router as assignment_router
from app.modules.auth.controller.auth_controller import router as auth_router
from app.modules.doctor.controller.doctor_controller import router as doctor_router
from app.modules.patient.controller.patient_controller import router as patient_router
from app.modules.user.controller.user_controller import router as user_router


def create_app() -> FastAPI:
    """Build the FastAPI application with global handlers and middleware."""
    application = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        debug=settings.DEBUG,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    # Global exception handlers — every error leaves as the standard envelope
    register_error_handlers(application)

    # CORS + request-id + request logging
    register_middleware(application)

    # ---------------------------------------------------------------------
    # Module routers — ONE include per module (checklist: PROJECT.md)
    # ---------------------------------------------------------------------
    application.include_router(auth_router, prefix=APIPrefix.AUTH, tags=["Auth"])
    application.include_router(user_router, prefix=APIPrefix.USER, tags=["User"])
    application.include_router(doctor_router, prefix=APIPrefix.DOCTOR, tags=["Doctor"])
    application.include_router(patient_router, prefix=APIPrefix.PATIENT, tags=["Patient"])
    application.include_router(assignment_router, prefix=APIPrefix.ASSIGNMENT, tags=["Assignment"])

    return application


app = create_app()


@app.get(f"{APIPrefix.BASE}/health", tags=["Health"])  # PUBLIC
async def health_check() -> dict:
    """Liveness probe used by docker-compose / load balancers."""
    return build_response(
        SUCCESS_CODE,
        SUCCESS_MESSAGE,
        {"status": "healthy", "environment": settings.ENVIRONMENT},
    )
