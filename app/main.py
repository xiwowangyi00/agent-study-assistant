"""FastAPI 应用入口。"""
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.api.notebook import router as notebook_router
from app.api.profile import router as profile_router
from app.api.settings import router as settings_router
from app.api.thesis import router as thesis_router
from app.config import settings
from app.store.db import init_db

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def create_app() -> FastAPI:
    settings.ensure_dirs()
    init_db(settings.db_path)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        debug=settings.debug,
    )

    # 开发期允许本地前端跨域（阶段 7 收紧密闭配置）
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(chat_router, prefix=settings.api_prefix)
    app.include_router(profile_router, prefix=settings.api_prefix)
    app.include_router(documents_router, prefix=settings.api_prefix)
    app.include_router(notebook_router, prefix=settings.api_prefix)
    app.include_router(thesis_router, prefix=settings.api_prefix)
    app.include_router(settings_router, prefix=settings.api_prefix)

    # Web 前端（Claude Code 风格，阶段 7 草稿）：根路径静态托管
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")

    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=settings.debug,
    )
