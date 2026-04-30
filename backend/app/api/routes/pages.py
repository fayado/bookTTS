from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.db.models import AudioAsset, Book, Chapter, NarratorProfile, TTSJob
from app.db.session import get_db


router = APIRouter(include_in_schema=False)


@lru_cache(maxsize=1)
def _templates() -> Jinja2Templates:
    return Jinja2Templates(directory=str(get_settings().templates_dir))


def serialize_chapter(chapter: Chapter) -> dict[str, object]:
    return {
        "id": chapter.id,
        "position": chapter.position,
        "title": chapter.title,
        "char_count": chapter.char_count,
        "needs_review": chapter.needs_review,
        "excluded": chapter.excluded,
        "split_confidence": chapter.split_confidence,
        "content": chapter.content,
    }


@router.get("/", response_class=HTMLResponse)
def home_page(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    books = db.execute(
        select(Book).options(selectinload(Book.chapters)).order_by(Book.created_at.desc()).limit(5)
    ).scalars().all()
    recent_books = [
        {
            "id": book.id,
            "title": book.title,
            "status": book.status,
            "chapter_count": len(book.chapters),
            "created_at": book.created_at.strftime("%Y-%m-%d %H:%M"),
        }
        for book in books
    ]

    jobs = db.execute(
        select(TTSJob).order_by(TTSJob.created_at.desc()).limit(5)
    ).scalars().all()
    recent_jobs = []
    for job in jobs:
        book = db.get(Book, job.book_id)
        recent_jobs.append({
            "id": job.id,
            "book_id": job.book_id,
            "book_title": book.title if book else "未知",
            "status": job.status,
            "completed_chapters": job.completed_chapters,
            "total_chapters": job.total_chapters,
            "created_at": job.created_at.strftime("%Y-%m-%d %H:%M") if job.created_at else "",
        })

    return _templates().TemplateResponse(request, "home.html", {
        "recent_books": recent_books,
        "recent_jobs": recent_jobs,
    })


@router.get("/books", response_class=HTMLResponse)
def book_list_page(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    books = db.execute(select(Book).options(selectinload(Book.chapters)).order_by(Book.created_at.desc())).scalars().all()
    book_data = [
        {
            "id": book.id,
            "title": book.title,
            "status": book.status,
            "chapter_count": len(book.chapters),
            "created_at": book.created_at.strftime("%Y-%m-%d %H:%M"),
        }
        for book in books
    ]
    return _templates().TemplateResponse(request, "book_list.html", {"books": book_data})


@router.get("/books/{book_id}", response_class=HTMLResponse)
def book_detail_page(
    book_id: int,
    request: Request,
    db: Session = Depends(get_db),
    page: int = 1,
) -> HTMLResponse:
    statement = select(Book).where(Book.id == book_id).options(
        selectinload(Book.chapters), selectinload(Book.jobs), selectinload(Book.narrator_profile)
    )
    book = db.execute(statement).scalar_one_or_none()
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    sorted_chapters = sorted(book.chapters, key=lambda item: item.position)
    total_chapters = len(sorted_chapters)
    page_size = 20
    total_pages = max(1, (total_chapters + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))
    start = (page - 1) * page_size
    end = start + page_size
    page_chapters = sorted_chapters[start:end]

    chapters = [serialize_chapter(chapter) for chapter in page_chapters]

    # 查询当前页章节的音频资源，用于显示播放按钮
    chapter_ids = [ch.id for ch in page_chapters]
    audio_assets = db.execute(
        select(AudioAsset).where(
            AudioAsset.chapter_id.in_(chapter_ids),
            AudioAsset.asset_type == "chapter_wav",
        )
    ).scalars().all()
    # 每个章节取最新的一条音频记录
    audio_map: dict[int, AudioAsset] = {}
    for asset in audio_assets:
        cid = asset.chapter_id
        if cid is None:
            continue
        if cid not in audio_map or asset.created_at > audio_map[cid].created_at:
            audio_map[cid] = asset

    # 给每个 chapter 附加音频信息
    for ch in chapters:
        asset = audio_map.get(ch["id"])  # type: ignore[call-overload]
        ch["has_audio"] = asset is not None and Path(asset.file_path).exists()
        ch["audio_duration"] = round(asset.duration_seconds, 1) if asset and asset.duration_seconds else None

    jobs = [
        {
            "id": job.id,
            "status": job.status,
            "completed_chapters": job.completed_chapters,
            "total_chapters": job.total_chapters,
            "completed_segments": job.completed_segments,
            "total_segments": job.total_segments,
        }
        for job in sorted(book.jobs, key=lambda item: item.created_at, reverse=True)
    ]
    narrator = book.narrator_profile
    return _templates().TemplateResponse(request, "book_detail.html", {
        "book": book,
        "chapters": chapters,
        "jobs": jobs,
        "narrator": narrator,
        "page": page,
        "page_size": page_size,
        "total_chapters": total_chapters,
        "total_pages": total_pages,
    })


@router.get("/jobs", response_class=HTMLResponse)
def job_list_page(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    jobs = db.execute(select(TTSJob).order_by(TTSJob.created_at.desc())).scalars().all()
    items = []
    for job in jobs:
        book = db.get(Book, job.book_id)
        if book is not None:
            items.append({"job": job, "book": book})
    return _templates().TemplateResponse(request, "job_list.html", {"jobs": items})


@router.get("/jobs/{job_id}", response_class=HTMLResponse)
def job_detail_page(job_id: int, request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    job = db.get(TTSJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    book = db.get(Book, job.book_id)
    return _templates().TemplateResponse(request, "job_detail.html", {"job": job, "book": book})
