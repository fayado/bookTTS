from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_text_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    normalized_text_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    chapters: Mapped[list["Chapter"]] = relationship(back_populates="book", cascade="all, delete-orphan", order_by="Chapter.position")
    narrator_profile: Mapped[Optional["NarratorProfile"]] = relationship(back_populates="book", cascade="all, delete-orphan", uselist=False)
    jobs: Mapped[list["TTSJob"]] = relationship(back_populates="book", cascade="all, delete-orphan", order_by="TTSJob.created_at")
    audio_assets: Mapped[list["AudioAsset"]] = relationship(back_populates="book", cascade="all, delete-orphan")


class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    excluded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    split_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    text_snapshot_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    book: Mapped[Book] = relationship(back_populates="chapters")
    audio_assets: Mapped[list["AudioAsset"]] = relationship(back_populates="chapter")


class NarratorProfile(Base):
    __tablename__ = "narrator_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    voice_mode: Mapped[str] = mapped_column(String(32), default="auto", nullable=False)
    reference_audio_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    reference_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    instruct_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    book: Mapped[Book] = relationship(back_populates="narrator_profile")


class TTSJob(Base):
    __tablename__ = "tts_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False, index=True)
    selected_chapter_ids: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)
    total_chapters: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_chapters: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_segments: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_segments: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_chapter_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    book: Mapped[Book] = relationship(back_populates="jobs")
    audio_assets: Mapped[list["AudioAsset"]] = relationship(back_populates="job")


class AudioAsset(Base):
    __tablename__ = "audio_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    chapter_id: Mapped[Optional[int]] = mapped_column(ForeignKey("chapters.id", ondelete="CASCADE"), nullable=True, index=True)
    job_id: Mapped[Optional[int]] = mapped_column(ForeignKey("tts_jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    asset_type: Mapped[str] = mapped_column(String(32), default="chapter_wav", nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)

    book: Mapped[Book] = relationship(back_populates="audio_assets")
    chapter: Mapped[Optional[Chapter]] = relationship(back_populates="audio_assets")
    job: Mapped[Optional[TTSJob]] = relationship(back_populates="audio_assets")
