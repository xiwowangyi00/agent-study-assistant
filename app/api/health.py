"""健康检查路由。"""
from fastapi import APIRouter

from app import __version__
from app.config import settings

router = APIRouter()


@router.get("/health")
def health():
    """阶段 0 验收端点：返回服务状态与模块开关。"""
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": __version__,
        "modules": {
            "course": settings.module_course,
            "homework": settings.module_homework,
            "thesis": settings.module_thesis,
        },
    }
