from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AudioAsset, Book, Chapter, NarratorProfile, TTSJob
from app.db.session import get_db
from app.services.storage import StorageService


router = APIRouter(prefix="/api", tags=["jobs"])
storage = StorageService()


class CreateJobPayload(BaseModel):
    chapter_ids: list[int] | None = None


@router.post("/books/{book_id}/jobs")
def create_job(book_id: int, payload: CreateJobPayload, db: Session = Depends(get_db)) -> dict[str, object]:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    narrator = db.execute(select(NarratorProfile).where(NarratorProfile.book_id == book_id)).scalar_one_or_none()
    if narrator is None:
        raise HTTPException(status_code=400, detail="Narrator profile not found")

    # Validate voice mode requirements
    if narrator.voice_mode == "clone" and not narrator.reference_audio_path:
        raise HTTPException(status_code=400, detail="Voice Cloning mode requires a reference audio file")
    if narrator.voice_mode == "design" and not narrator.instruct_text:
        raise HTTPException(status_code=400, detail="Voice Design mode requires an instruct text description")

    chapters = db.execute(
        select(Chapter).where(Chapter.book_id == book_id, Chapter.excluded.is_(False)).order_by(Chapter.position)
    ).scalars().all()
    if payload.chapter_ids:
        wanted = set(payload.chapter_ids)
        chapters = [chapter for chapter in chapters if chapter.id in wanted]
    if not chapters:
        raise HTTPException(status_code=400, detail="No chapters selected for synthesis")

    job = TTSJob(
        book_id=book_id,
        status="queued",
        selected_chapter_ids=[chapter.id for chapter in chapters],
        total_chapters=len(chapters),
        completed_chapters=0,
        total_segments=0,
        completed_segments=0,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return {"job_id": job.id, "status": job.status}


@router.get("/jobs")
def list_jobs(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    jobs = db.execute(select(TTSJob).order_by(TTSJob.id.desc())).scalars().all()
    result = []
    for job in jobs:
        book = db.get(Book, job.book_id)
        result.append({
            "job": {
                "id": job.id,
                "book_id": job.book_id,
                "status": job.status,
                "selected_chapter_ids": job.selected_chapter_ids,
                "total_chapters": job.total_chapters,
                "completed_chapters": job.completed_chapters,
                "total_segments": job.total_segments,
                "completed_segments": job.completed_segments,
                "current_chapter_id": job.current_chapter_id,
                "error_message": job.error_message,
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "finished_at": job.finished_at.isoformat() if job.finished_at else None,
            },
            "book": {"id": book.id, "title": book.title} if book else {"id": 0, "title": "Unknown"},
        })
    return result


@router.get("/jobs/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    job = db.get(TTSJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "id": job.id,
        "book_id": job.book_id,
        "status": job.status,
        "selected_chapter_ids": job.selected_chapter_ids,
        "total_chapters": job.total_chapters,
        "completed_chapters": job.completed_chapters,
        "total_segments": job.total_segments,
        "completed_segments": job.completed_segments,
        "current_chapter_id": job.current_chapter_id,
        "error_message": job.error_message,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
    }


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    job = db.get(TTSJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status in {"completed", "failed", "canceled"}:
        return {"status": job.status}
    job.status = "cancel_requested" if job.status == "running" else "canceled"
    if job.status == "canceled":
        job.finished_at = datetime.now(UTC)
    db.commit()
    return {"status": job.status}


@router.get("/jobs/{job_id}/events")
def stream_job_events(job_id: int, db: Session = Depends(get_db)) -> StreamingResponse:
    def event_stream():
        while True:
            local = db.get(TTSJob, job_id)
            if local is None:
                yield "event: error\ndata: {\"detail\": \"Job not found\"}\n\n"
                break
            payload = json.dumps(
                {
                    "job_id": local.id,
                    "status": local.status,
                    "completed_chapters": local.completed_chapters,
                    "total_chapters": local.total_chapters,
                    "completed_segments": local.completed_segments,
                    "total_segments": local.total_segments,
                    "current_chapter_id": local.current_chapter_id,
                    "error_message": local.error_message,
                },
                ensure_ascii=False,
            )
            yield f"event: progress\ndata: {payload}\n\n"
            db.expire_all()
            if local.status in {"completed", "failed", "canceled"}:
                break
            time.sleep(1)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/chapters/{chapter_id}/audio")
def get_chapter_audio(chapter_id: int, db: Session = Depends(get_db)) -> FileResponse:
    asset = db.execute(
        select(AudioAsset).where(AudioAsset.chapter_id == chapter_id, AudioAsset.asset_type == "chapter_wav").order_by(AudioAsset.created_at.desc())
    ).scalar_one_or_none()
    if asset is None or not Path(asset.file_path).exists():
        raise HTTPException(status_code=404, detail="Audio not found")
    return FileResponse(asset.file_path, media_type="audio/wav", filename=Path(asset.file_path).name)


@router.get("/books/{book_id}/download")
def download_book_zip(book_id: int, db: Session = Depends(get_db)) -> FileResponse:
    chapters = db.execute(select(Chapter).where(Chapter.book_id == book_id).order_by(Chapter.position)).scalars().all()
    files: list[tuple[str, Path]] = []
    for chapter in chapters:
        asset = db.execute(
            select(AudioAsset).where(AudioAsset.chapter_id == chapter.id, AudioAsset.asset_type == "chapter_wav").order_by(AudioAsset.created_at.desc())
        ).scalar_one_or_none()
        if asset and Path(asset.file_path).exists():
            files.append((f"{chapter.position:04d}_{chapter.title}.wav", Path(asset.file_path)))
    if not files:
        raise HTTPException(status_code=404, detail="No generated audio found")
    zip_path = storage.build_book_zip(book_id, files)
    return FileResponse(zip_path, media_type="application/zip", filename=zip_path.name)


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    job = db.get(TTSJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status == "running":
        raise HTTPException(status_code=400, detail="Cannot delete a running job, cancel it first")
    assets = db.execute(select(AudioAsset).where(AudioAsset.job_id == job_id)).scalars().all()
    for asset in assets:
        p = Path(asset.file_path)
        if p.exists():
            p.unlink()
        db.delete(asset)
    db.delete(job)
    db.commit()
    return {"detail": "deleted"}
