from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from application.use_cases.sample_item_use_cases import SampleItemUseCases
from infrastructure.persistence.sample_item_repository import (
    SqlAlchemySampleItemRepository,
)
from interfaces.api.health import make_health_router
from interfaces.api.sample_item import make_sample_item_router
from shared.config import get_settings

# 与 make dev / uvicorn 默认端口一致；改端口时同步 Makefile
DOCS_PORT = 8000


def create_app() -> FastAPI:
    """组合根：唯一的装配点，把基础设施实例注入各层。"""
    settings = get_settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        docs_url = f"http://127.0.0.1:{DOCS_PORT}/docs"
        # 启动即在控制台提示 API 文档地址（flush：重定向/后台场景下也要立即可见）
        print(f"{settings.project_name} API 文档: {docs_url}", flush=True)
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
    app.include_router(make_health_router(engine), prefix=f"/{settings.project_name}")
    app.include_router(
        make_sample_item_router(get_sample_item_use_cases),
        prefix=f"/{settings.project_name}",
    )
    return app


app = create_app()
