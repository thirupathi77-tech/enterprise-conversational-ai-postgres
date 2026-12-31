"""FastAPI application entry point."""
from fastapi import FastAPI

from app.api.routes import router
from app.config import Settings
from app.core.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    configure_logging(settings.log_level)
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.state.settings = settings
    app.include_router(router)
    return app


app = create_app()
