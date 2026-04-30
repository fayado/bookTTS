from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _now() -> datetime:
    """返回当前 UTC 时间，用于 created_at 和 updated_at 字段的默认值。"""
    return datetime.now(UTC)


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类，所有 ORM 模型都继承此类。"""
    pass


class Book(Base):
    """
    书籍模型，代表用户上传的一本小说。

    关联关系：
    - chapters: 一对多，书籍的所有章节（删除书籍时级联删除）
    - narrator_profile: 一对一，语音配置（删除书籍时级联删除）
    - jobs: 一对多，书籍的所有 TTS 任务（删除书籍时级联删除）
    - audio_assets: 一对多，书籍的所有音频资产（删除书籍时级联删除）
    """
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_text_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    normalized_text_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    # cascade="all, delete-orphan" 表示删除 Book 时自动删除所有关联的子记录
    chapters: Mapped[list["Chapter"]] = relationship(back_populates="book", cascade="all, delete-orphan", order_by="Chapter.position")
    narrator_profile: Mapped[Optional["NarratorProfile"]] = relationship(back_populates="book", cascade="all, delete-orphan", uselist=False)
    jobs: Mapped[list["TTSJob"]] = relationship(back_populates="book", cascade="all, delete-orphan", order_by="TTSJob.created_at")
    audio_assets: Mapped[list["AudioAsset"]] = relationship(back_populates="book", cascade="all, delete-orphan")


class Chapter(Base):
    """
    章节模型，由 TXT 文本自动拆分生成。

    每个章节包含标题、正文内容、字数统计等信息。
    支持标记为"待校对"或"已排除"（排除后不会参与 TTS 合成）。
    """
    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # ondelete="CASCADE" 在数据库层面也启用级联删除（双重保险）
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
    """
    语音配置模型，每本书一个，配置 TTS 合成的语音参数。

    支持三种语音模式：
    - auto: 自动选择语音，无需额外配置
    - clone: 声音克隆，需要 reference_audio_path（参考音频文件）
    - design: 语音设计，需要 instruct_text（自然语言描述）
    """
    __tablename__ = "narrator_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # unique=True 确保每本书只有一个语音配置
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    voice_mode: Mapped[str] = mapped_column(String(32), default="auto", nullable=False)
    reference_audio_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    reference_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    instruct_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    book: Mapped[Book] = relationship(back_populates="narrator_profile")


class TTSJob(Base):
    """
    TTS 合成任务模型，代表一次批量语音合成请求。

    状态流转：queued -> running -> completed / failed
    用户可在 running 状态请求取消：running -> cancel_requested -> canceled
    """
    __tablename__ = "tts_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    # 索引 status 字段以加速 Worker 的轮询查询（WHERE status = 'queued'）
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False, index=True)
    # JSON 字段存储选中的章节 ID 列表，如 [1, 3, 5]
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
    """
    音频资产模型，记录已生成的 WAV 音频文件信息。

    每条记录对应一个章节的一次合成结果。
    删除关联的 chapter 时会级联删除此记录；
    删除关联的 job 时 job_id 会被置为 NULL（保留音频文件）。
    """
    __tablename__ = "audio_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    # ondelete="CASCADE": 删除章节时级联删除音频记录
    chapter_id: Mapped[Optional[int]] = mapped_column(ForeignKey("chapters.id", ondelete="CASCADE"), nullable=True, index=True)
    # ondelete="SET NULL": 删除任务时保留音频记录，仅置空 job_id
    job_id: Mapped[Optional[int]] = mapped_column(ForeignKey("tts_jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    asset_type: Mapped[str] = mapped_column(String(32), default="chapter_wav", nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, nullable=False)

    book: Mapped[Book] = relationship(back_populates="audio_assets")
    chapter: Mapped[Optional[Chapter]] = relationship(back_populates="audio_assets")
    job: Mapped[Optional[TTSJob]] = relationship(back_populates="audio_assets")
