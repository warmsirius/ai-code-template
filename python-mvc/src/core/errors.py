"""统一错误约定：业务代码抛 AppError（或子类），处理器统一转成错误响应。

所有错误响应同构：{"code": 机器可读码, "message": 人读信息, "detail": 附带细节}。
422 保留字段级错误在 detail；未捕获异常一律 500 + 记栈，不外泄内部信息。
注意：debug=True（dev）时框架对 500 优先返回调试页，统一结构只在 debug=False 生效。
"""

import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

# 常见状态码给语义化 code，其余统一 http_error
_HTTP_CODES = {404: "not_found", 405: "method_not_allowed"}


class AppError(Exception):
    """业务异常基类；子类覆写 status_code / code 表达语义（如 409 conflict）。"""

    status_code = 400
    code = "app_error"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code


def register_error_handlers(app: FastAPI) -> None:
    """在 app 工厂里调用一次，装上全部错误处理器。"""

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message, "detail": None},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        _: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": _HTTP_CODES.get(exc.status_code, "http_error"),
                "message": str(exc.detail),
                "detail": None,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "code": "validation_error",
                "message": "invalid request",
                "detail": jsonable_encoder(exc.errors()),
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled error")
        return JSONResponse(
            status_code=500,
            content={
                "code": "internal_error",
                "message": "internal server error",
                "detail": None,
            },
        )
