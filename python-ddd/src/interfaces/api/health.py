from fastapi import APIRouter, HTTPException
from sqlalchemy import Engine, text


def make_health_router(engine: Engine) -> APIRouter:
    """健康探针路由：engine 由组合根注入，接口层不自建依赖。"""

    router = APIRouter()

    @router.get("/healthz")
    def healthz() -> dict[str, str]:
        """存活探针：进程能响应即 200，不查依赖。"""
        return {"status": "ok"}

    @router.get("/readyz")
    def readyz() -> dict[str, str]:
        """就绪探针：验证数据库可达；部署后用它确认迁移生效。"""
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:
            raise HTTPException(
                status_code=503, detail="database unavailable"
            ) from None
        return {"status": "ready"}

    return router
