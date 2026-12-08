from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from controllers import api_router
from core.config import get_settings
from core.healthz import router as healthz_router

# 与 make dev / uvicorn 默认端口一致；改端口时同步 Makefile
DOCS_PORT = 8000


def create_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        docs_url = f"http://127.0.0.1:{DOCS_PORT}/docs"
        # 启动即在控制台提示 API 文档地址（flush：重定向/后台场景下也要立即可见）
        print(f"{settings.project_name} API 文档: {docs_url}", flush=True)
        yield

    app = FastAPI(title=settings.project_name, debug=settings.debug, lifespan=lifespan)
    app.include_router(healthz_router, prefix=f"/{settings.project_name}")
    app.include_router(api_router, prefix=f"/{settings.project_name}")
    return app


app = create_app()
