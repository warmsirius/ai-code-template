"""请求日志中间件（接口层）：每个请求一行结构化访问日志，并注入 X-Request-ID。

req_id 通过 contextvar 贯穿本请求内所有日志行（含业务代码），可按请求串联排查。
query 不入日志，避免带出敏感参数。
"""

import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from shared.logs import REQUEST_ID

logger = logging.getLogger("app.request")


def _client(request: Request) -> str:
    return request.client.host if request.client else "-"


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        req_id = uuid.uuid4().hex[:12]
        token = REQUEST_ID.set(req_id)
        start = time.perf_counter()
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = req_id
            logger.info(
                "%s %s status=%d dur_ms=%.1f client=%s",
                request.method,
                request.url.path,
                response.status_code,
                (time.perf_counter() - start) * 1000,
                _client(request),
            )
        except Exception:
            logger.warning(
                "%s %s status=500 dur_ms=%.1f client=%s",
                request.method,
                request.url.path,
                (time.perf_counter() - start) * 1000,
                _client(request),
            )
            raise
        finally:
            REQUEST_ID.reset(token)
        return response
