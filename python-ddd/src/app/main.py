from fastapi import FastAPI
from sqlalchemy import create_engine

from interfaces.api.health import make_health_router
from shared.config import get_settings


def create_app() -> FastAPI:
    """组合根：唯一的装配点，把基础设施实例注入各层。"""
    settings = get_settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    app = FastAPI(title=settings.project_name, debug=settings.debug)
    app.include_router(make_health_router(engine), prefix=f"/{settings.project_name}")
    return app


app = create_app()
