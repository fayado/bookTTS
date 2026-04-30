from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import books, jobs, pages
from app.core.config import get_settings
from app.db.session import init_db

# TTS Worker 的日志记录器，用于记录后台线程的启动状态
worker_logger = logging.getLogger("app.workers.tts_worker")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI 应用生命周期管理器。

    在应用启动时执行初始化操作：
    1. 加载配置并确保数据目录存在
    2. 初始化数据库（创建所有表）
    3. 启动 TTS Worker 后台守护线程

    在应用关闭时（yield 之后）自动退出。

    使用 lifespan 而非旧版的 @app.on_event("startup") 是 FastAPI 推荐的方式。
    """
    settings = get_settings()
    # 创建数据库表（如果尚未存在）
    init_db()

    # 延迟导入 TTSWorker，避免在模块加载时触发 OmniVoice 依赖
    from app.workers.tts_worker import TTSWorker

    worker = TTSWorker()
    # 以守护线程方式启动 Worker（daemon=True 表示主线程退出时自动终止）
    thread = threading.Thread(target=worker.run_forever, daemon=True, name="tts-worker")
    thread.start()
    worker_logger.info("TTS worker started in background thread")

    # yield 将控制权交还给 FastAPI，应用开始处理请求
    # 当应用关闭时，yield 之后的代码会执行（此处无需清理操作）


def create_app() -> FastAPI:
    """
    应用工厂函数，创建并配置 FastAPI 实例。

    配置内容：
    - 设置应用标题和生命周期管理器
    - 确保数据目录结构存在
    - 挂载静态文件目录（CSS、JS）
    - 注册三个路由模块（页面、书籍 API、任务 API）
    - 添加健康检查端点

    Returns:
        配置完成的 FastAPI 应用实例
    """
    app = FastAPI(title="BookTTS_XM", lifespan=lifespan)
    settings = get_settings()
    # 确保 data/、data/books/ 等目录存在
    settings.ensure_directories()

    # 挂载静态文件目录，使 /static/* 路径可访问 CSS 和 JS 文件
    app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")

    # 注册路由模块
    # pages: HTML 页面路由（首页、书籍列表、书籍详情、任务列表、任务详情）
    # books: 书籍和章节的 REST API（/api 前缀）
    # jobs: TTS 任务的 REST API（/api 前缀）
    app.include_router(pages.router)
    app.include_router(books.router)
    app.include_router(jobs.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        """健康检查端点，用于监控服务是否正常运行。"""
        return {"status": "ok"}

    return app


# 创建应用实例，uvicorn 通过 `app.main:app` 引用此对象
app = create_app()
