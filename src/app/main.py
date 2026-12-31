"""FastAPI application entry point."""
import os, signal, threading, time
from fastapi import FastAPI, Request

from app.api.routes import router
from app.config import Settings
from app.core.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    configure_logging(settings.log_level)
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.state.settings = settings
    app.include_router(router)
    app.state.last_activity=time.monotonic()
    @app.middleware("http")
    async def track_activity(request: Request, call_next):
        if request.url.path=="/ask": app.state.last_activity=time.monotonic()
        return await call_next(request)
    idle=float(os.getenv("IDLE_SHUTDOWN_MINUTES","5"))
    if idle>0:
        def watchdog():
            while True:
                time.sleep(30)
                if time.monotonic()-app.state.last_activity>=idle*60:
                    os.kill(os.getpid(),signal.SIGTERM); return
        threading.Thread(target=watchdog,daemon=True,name="idle-watchdog").start()
    return app


app = create_app()
