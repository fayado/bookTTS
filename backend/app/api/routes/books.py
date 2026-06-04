from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import AudioAsset, Book, Chapter, NarratorProfile
from app.db.session import get_db
from app.services.chapter_splitter import split_text_into_chapters
from app.services.file_parser import parse_txt_bytes, text_char_count
from app.services.storage import StorageService


router = APIRouter(prefix="/api", tags=["books"])
storage = StorageService()


class ChapterUpdatePayload(BaseModel):
    title: str | None = None
    content: str | None = None
    excluded: bool | None = None
    needs_review: bool | None = None


class MergeChaptersPayload(BaseModel):
    chapter_ids: list[int] = Field(min_length=2)
    title: str | None = None


class SplitChapterPayload(BaseModel):
    chapter_id: int
    split_index: int | None = None
    paragraph_index: int | None = None
    new_title_first: str | None = None
    new_title_second: str | None = None


class VoiceConfigPayload(BaseModel):
    voice_mode: str
    reference_text: str | None = None
    instruct_text: str | None = None


@router.get("/books")
def list_books(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    books = db.execute(select(Book).order_by(Book.id.desc())).scalars().all()
    result = []
    for book in books:
        chapter_count = db.execute(select(Chapter).where(Chapter.book_id == book.id)).scalars().all()
        result.append({
            "id": book.id,
            "title": book.title,
            "status": book.status,
            "chapter_count": len(chapter_count),
            "created_at": book.created_at.isoformat() if book.created_at else None,
        })
    return result


@router.post("/books")
async def create_book(
    title: str = Form(...),
    book_file: UploadFile = File(...),
    reference_audio: UploadFile | None = File(default=None),
    reference_text: str = Form(""),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    if not book_file.filename or not book_file.filename.lower().endswith(".txt"):
        raise HTTPException(status_code=400, detail="Only TXT uploads are supported")

    raw_bytes = await book_file.read()
    parsed = parse_txt_bytes(raw_bytes, book_file.filename)

    book = Book(title=title.strip(), source_filename=book_file.filename, status="draft")
    db.add(book)
    db.flush()

    source_path = storage.save_book_source(book.id, book_file.filename, raw_bytes)
    normalized_path = storage.save_normalized_text(book.id, parsed.text)
    book.source_text_path = str(source_path)
    book.normalized_text_path = str(normalized_path)

    drafts = split_text_into_chapters(parsed.text)
    for draft in drafts:
        snapshot_path = storage.save_chapter_snapshot(book.id, draft.position, draft.title, draft.content)
        db.add(
            Chapter(
                book_id=book.id,
                position=draft.position,
                title=draft.title,
                content=draft.content,
                char_count=draft.char_count,
                needs_review=draft.needs_review,
                split_confidence=draft.split_confidence,
                excluded=False,
                text_snapshot_path=str(snapshot_path),
            )
        )

    narrator = NarratorProfile(book_id=book.id, reference_text=reference_text.strip(), voice_mode="auto")
    if reference_audio is not None and reference_audio.filename:
        narrator.reference_audio_path = str(storage.save_reference_audio(book.id, reference_audio.filename, await reference_audio.read()))
        narrator.voice_mode = "clone"
    db.add(narrator)

    db.commit()
    db.refresh(book)
    return {"book_id": book.id, "chapter_count": len(drafts)}


@router.get("/books/{book_id}")
def get_book(book_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    statement = select(Book).where(Book.id == book_id).options(selectinload(Book.chapters), selectinload(Book.narrator_profile))
    book = db.execute(statement).scalar_one_or_none()
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    narrator = book.narrator_profile
    # Check which chapters have audio
    chapter_ids = [ch.id for ch in book.chapters]
    audio_chapter_ids: set[int] = set()
    if chapter_ids:
        assets = db.execute(
            select(AudioAsset.chapter_id).where(
                AudioAsset.chapter_id.in_(chapter_ids),
                AudioAsset.asset_type == "chapter_wav",
            )
        ).scalars().all()
        audio_chapter_ids = set(assets)

    return {
        "id": book.id,
        "title": book.title,
        "status": book.status,
        "chapter_count": len(book.chapters),
        "narrator": {
            "voice_mode": narrator.voice_mode,
            "reference_text": narrator.reference_text or "",
            "instruct_text": narrator.instruct_text or "",
            "reference_audio_path": narrator.reference_audio_path,
        } if narrator else None,
        "chapters": [
            {
                "id": chapter.id,
                "position": chapter.position,
                "title": chapter.title,
                "content": chapter.content,
                "char_count": chapter.char_count,
                "needs_review": chapter.needs_review,
                "excluded": chapter.excluded,
                "split_confidence": chapter.split_confidence,
                "has_audio": chapter.id in audio_chapter_ids,
            }
            for chapter in sorted(book.chapters, key=lambda item: item.position)
        ],
    }


@router.get("/books/{book_id}/chapters")
def get_book_chapters(book_id: int, db: Session = Depends(get_db)) -> list[dict[str, object]]:
    chapters = db.execute(select(Chapter).where(Chapter.book_id == book_id).order_by(Chapter.position)).scalars().all()
    return [
        {
            "id": chapter.id,
            "book_id": chapter.book_id,
            "position": chapter.position,
            "title": chapter.title,
            "content": chapter.content,
            "char_count": chapter.char_count,
            "needs_review": chapter.needs_review,
            "excluded": chapter.excluded,
            "split_confidence": chapter.split_confidence,
        }
        for chapter in chapters
    ]


@router.patch("/chapters/{chapter_id}")
def update_chapter(chapter_id: int, payload: ChapterUpdatePayload, db: Session = Depends(get_db)) -> dict[str, object]:
    chapter = db.get(Chapter, chapter_id)
    if chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found")

    if payload.title is not None:
        chapter.title = payload.title.strip() or chapter.title
    if payload.content is not None:
        chapter.content = payload.content.strip()
        chapter.char_count = text_char_count(chapter.content)
    if payload.excluded is not None:
        chapter.excluded = payload.excluded
    if payload.needs_review is not None:
        chapter.needs_review = payload.needs_review

    chapter.text_snapshot_path = str(storage.save_chapter_snapshot(chapter.book_id, chapter.position, chapter.title, chapter.content))
    db.commit()
    db.refresh(chapter)
    return {"chapter_id": chapter.id, "title": chapter.title, "char_count": chapter.char_count}


@router.post("/books/{book_id}/chapters/merge")
def merge_chapters(book_id: int, payload: MergeChaptersPayload, db: Session = Depends(get_db)) -> dict[str, object]:
    chapters = db.execute(
        select(Chapter).where(Chapter.book_id == book_id, Chapter.id.in_(payload.chapter_ids)).order_by(Chapter.position)
    ).scalars().all()
    if len(chapters) != len(payload.chapter_ids):
        raise HTTPException(status_code=404, detail="One or more chapters not found")

    first = chapters[0]
    merged_title = payload.title.strip() if payload.title else first.title
    merged_content = "\n\n".join(chapter.content for chapter in chapters).strip()
    first.title = merged_title
    first.content = merged_content
    first.char_count = text_char_count(merged_content)
    first.needs_review = True
    first.split_confidence = min(chapter.split_confidence for chapter in chapters)
    first.text_snapshot_path = str(storage.save_chapter_snapshot(first.book_id, first.position, first.title, first.content))

    for chapter in chapters[1:]:
        db.delete(chapter)

    remaining = db.execute(select(Chapter).where(Chapter.book_id == book_id).order_by(Chapter.position)).scalars().all()
    for index, chapter in enumerate([first] + [item for item in remaining if item.id != first.id], start=1):
        chapter.position = index
    db.commit()
    return {"chapter_id": first.id, "title": first.title}


@router.post("/books/{book_id}/chapters/split")
def split_chapter(book_id: int, payload: SplitChapterPayload, db: Session = Depends(get_db)) -> dict[str, object]:
    chapter = db.get(Chapter, payload.chapter_id)
    if chapter is None or chapter.book_id != book_id:
        raise HTTPException(status_code=404, detail="Chapter not found")

    parts = [part.strip() for part in chapter.content.split("\n\n") if part.strip()]
    if payload.paragraph_index is not None:
        split_at = payload.paragraph_index
        first_parts = parts[:split_at]
        second_parts = parts[split_at:]
    elif payload.split_index is not None:
        split_at = payload.split_index
        first_parts = [chapter.content[:split_at].strip()]
        second_parts = [chapter.content[split_at:].strip()]
    else:
        raise HTTPException(status_code=400, detail="split_index or paragraph_index is required")

    if not first_parts or not second_parts:
        raise HTTPException(status_code=400, detail="Split produced an empty chapter")

    chapter.content = "\n\n".join(first_parts).strip()
    chapter.title = payload.new_title_first or chapter.title
    chapter.char_count = text_char_count(chapter.content)
    chapter.needs_review = True
    chapter.split_confidence = min(chapter.split_confidence, 0.4)
    chapter.text_snapshot_path = str(storage.save_chapter_snapshot(chapter.book_id, chapter.position, chapter.title, chapter.content))

    new_chapter = Chapter(
        book_id=book_id,
        position=chapter.position + 1,
        title=payload.new_title_second or f"{chapter.title}（下）",
        content="\n\n".join(second_parts).strip(),
        char_count=text_char_count("\n\n".join(second_parts).strip()),
        needs_review=True,
        split_confidence=0.4,
        excluded=False,
    )
    db.add(new_chapter)
    db.flush()
    new_chapter.text_snapshot_path = str(storage.save_chapter_snapshot(new_chapter.book_id, new_chapter.position, new_chapter.title, new_chapter.content))

    chapters = db.execute(select(Chapter).where(Chapter.book_id == book_id).order_by(Chapter.position, Chapter.id)).scalars().all()
    ordered: list[Chapter] = []
    for item in chapters:
        ordered.append(item)
        if item.id == chapter.id and new_chapter not in ordered:
            ordered.append(new_chapter)
    deduped: list[Chapter] = []
    seen: set[int] = set()
    for item in ordered:
        if item.id in seen:
            continue
        seen.add(item.id)
        deduped.append(item)
    for index, item in enumerate(deduped, start=1):
        item.position = index

    db.commit()
    return {"chapter_id": chapter.id, "new_chapter_id": new_chapter.id}


@router.patch("/books/{book_id}/voice")
def update_voice_config(book_id: int, payload: VoiceConfigPayload, db: Session = Depends(get_db)) -> dict[str, object]:
    if payload.voice_mode not in ("clone", "design", "auto"):
        raise HTTPException(status_code=400, detail="voice_mode must be 'clone', 'design', or 'auto'")

    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    narrator = db.execute(select(NarratorProfile).where(NarratorProfile.book_id == book_id)).scalar_one_or_none()
    if narrator is None:
        narrator = NarratorProfile(book_id=book_id, voice_mode=payload.voice_mode)
        db.add(narrator)
    else:
        narrator.voice_mode = payload.voice_mode

    if payload.reference_text is not None:
        narrator.reference_text = payload.reference_text
    if payload.instruct_text is not None:
        narrator.instruct_text = payload.instruct_text

    db.commit()
    db.refresh(narrator)
    return {"voice_mode": narrator.voice_mode, "reference_text": narrator.reference_text, "instruct_text": narrator.instruct_text}


@router.post("/books/{book_id}/reference-audio")
async def upload_reference_audio(
    book_id: int,
    reference_audio: UploadFile = File(...),
    reference_text: str = Form(""),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")

    if not reference_audio.filename:
        raise HTTPException(status_code=400, detail="No audio file provided")

    audio_data = await reference_audio.read()
    audio_path = storage.save_reference_audio(book_id, reference_audio.filename, audio_data)

    narrator = db.execute(select(NarratorProfile).where(NarratorProfile.book_id == book_id)).scalar_one_or_none()
    if narrator is None:
        narrator = NarratorProfile(
            book_id=book_id,
            voice_mode="clone",
            reference_audio_path=str(audio_path),
            reference_text=reference_text.strip(),
        )
        db.add(narrator)
    else:
        narrator.reference_audio_path = str(audio_path)
        narrator.voice_mode = "clone"
        if reference_text.strip():
            narrator.reference_text = reference_text.strip()

    db.commit()
    db.refresh(narrator)
    return {"reference_audio_path": narrator.reference_audio_path, "voice_mode": narrator.voice_mode}


@router.delete("/books/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    storage.delete_book_data(book_id)
    db.delete(book)
    db.commit()
    return {"detail": "deleted"}
