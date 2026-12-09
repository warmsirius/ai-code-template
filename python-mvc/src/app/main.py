import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from controllers import api_router
from core.config import get_settings
from core.errors import register_error_handlers
from core.healthz import router as healthz_router
from core.logs import setup_logging
from core.request_logging import RequestLoggingMiddleware

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # 应用进程拿不到 uvicorn 实际监听端口，只打相对路径避免误导
        # （make dev 默认地址即 http://127.0.0.1:8000/docs）
        logger.info("%s API 文档: /docs", settings.project_name)
        yield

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
    app.include_router(healthz_router, prefix=f"/{settings.project_name}")
    app.include_router(api_router, prefix=f"/{settings.project_name}")
    return app


app = create_app()
