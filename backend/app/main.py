from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import books, jobs, settings as settings_router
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

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["tauri://localhost", "https://tauri.localhost", "http://localhost", "http://127.0.0.1"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(books.router)
    app.include_router(jobs.router)
    app.include_router(settings_router.router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
