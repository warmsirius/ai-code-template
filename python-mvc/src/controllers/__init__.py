from fastapi import APIRouter

from controllers.sample import router as sample_router

# 业务路由聚合点：新增 controller 后在此 include，再由 app/main.py 统一挂载
api_router = APIRouter()
api_router.include_router(sample_router)
