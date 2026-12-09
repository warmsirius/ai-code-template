import logging
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from application.use_cases.sample_item_use_cases import SampleItemUseCases
from infrastructure.persistence.sample_item_repository import (
    SqlAlchemySampleItemRepository,
)
from interfaces.api.health import make_health_router
from interfaces.api.sample_item import make_sample_item_router
from interfaces.errors import register_error_handlers
from interfaces.request_logging import RequestLoggingMiddleware
from shared.config import get_settings
from shared.logs import setup_logging

# 与 make dev / uvicorn 默认端口一致；改端口时同步 Makefile
DOCS_PORT = 8000

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """组合根：唯一的装配点，把基础设施实例注入各层。"""
    settings = get_settings()
    setup_logging(settings.log_level)
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        docs_url = f"http://127.0.0.1:{DOCS_PORT}/docs"
        logger.info("%s API 文档: %s", settings.project_name, docs_url)
        yield

    def get_db() -> Iterator[Session]:
        """请求级会话：请求成功提交、异常回滚（请求即事务）。"""
        db = session_factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def get_sample_item_use_cases(
        db: Annotated[Session, Depends(get_db)],
    ) -> SampleItemUseCases:
        return SampleItemUseCases(SqlAlchemySampleItemRepository(db))

    app = FastAPI(title=settings.project_name, debug=settings.debug, lifespan=lifespan)
    app.add_middleware(RequestLoggingMiddleware)
    # CORS 最后注册 = 最外层：预检请求不进内部中间件；生产来源走环境变量注入
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(make_health_router(engine), prefix=f"/{settings.project_name}")
    app.include_router(
        make_sample_item_router(get_sample_item_use_cases),
        prefix=f"/{settings.project_name}",
    )
    return app


app = create_app()
