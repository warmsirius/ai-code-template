from fastapi import FastAPI

from core.config import get_settings
from core.healthz import router as healthz_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.project_name, debug=settings.debug)
    app.include_router(healthz_router, prefix=f"/{settings.project_name}")
    return app


app = create_app()
