import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.health import router as health_router
from app.core.config import Settings, get_settings
from app.db.session import create_database_engine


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
        description="Infraestrutura da API do Aprova.ia.",
        lifespan=lifespan,
    )
    app.state.settings = application_settings
    app.state.database_engine = engine
    app.add_middleware(
        CORSMiddleware,
        allow_origins=application_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "HEAD", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    app.include_router(health_router)
    return app


app = create_app()
