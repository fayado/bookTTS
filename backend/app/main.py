from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import books, jobs, pages
from app.core.config import get_settings
from app.db.session import init_db

worker_logger = logging.getLogger("app.workers.tts_worker")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db()

    from app.workers.tts_worker import TTSWorker

    worker = TTSWorker()
    thread = threading.Thread(target=worker.run_forever, daemon=True, name="tts-worker")
    thread.start()
    worker_logger.info("TTS worker started in background thread")

    yield


def create_app() -> FastAPI:
    app = FastAPI(title="BookTTS_XM", lifespan=lifespan)
    settings = get_settings()
    settings.ensure_directories()

    app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")
    app.include_router(pages.router)
    app.include_router(books.router)
    app.include_router(jobs.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
