import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.corrections import router as corrections_router
from app.api.routes.health import router as health_router
from app.api.routes.users import router as users_router
from app.core.config import Settings, get_settings
from app.core.rate_limit import InFlightGuard, build_rate_limits
from app.db.session import create_database_engine
from app.grading.factory import build_pipeline
from app.services.email import build_email_sender


def create_app(settings: Settings | None = None) -> FastAPI:
    application_settings = settings or get_settings()
    engine = create_database_engine(application_settings.database_url)

    logging.basicConfig(level=application_settings.log_level)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            application.state.database_engine.dispose()

    app = FastAPI(
        title=application_settings.app_name,
        version=application_settings.app_version,
        description="API do Aprova.ia.",
        lifespan=lifespan,
    )
    app.state.settings = application_settings
    app.state.database_engine = engine
    app.state.rate_limits = build_rate_limits(
        application_settings.rate_limit_enabled,
        application_settings.grading_limit_per_hour,
        application_settings.grading_limit_per_day,
    )
    app.state.grading_pipeline = build_pipeline(application_settings)
    app.state.grading_in_flight = InFlightGuard()
    app.state.email_sender = build_email_sender(application_settings)

    @app.middleware("http")
    async def no_store_for_private_routes(request: Request, call_next) -> Response:  # noqa: ANN001
        response = await call_next(request)
        if request.url.path.startswith(("/auth/", "/users/", "/corrections")):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=application_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "HEAD", "OPTIONS", "POST", "PATCH"],
        allow_headers=["Content-Type"],
    )
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(users_router)
    app.include_router(corrections_router)
    return app


app = create_app()
