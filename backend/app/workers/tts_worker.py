from __future__ import annotations

import logging
import time
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import AudioAsset, Chapter, NarratorProfile, TTSJob
from app.db.session import session_scope
from app.services.storage import StorageService
from app.services.text_segmenter import split_chapter_into_segments
from app.services.tts_adapter import OmniVoiceAdapter


# 模块级日志记录器，用于记录 Worker 的运行状态和调试信息
LOGGER = logging.getLogger(__name__)


class TTSWorker:
    """
    TTS 任务处理器（Worker）。

    以轮询方式从数据库中取出待处理的 TTS 任务，逐章节合成音频，
    并将结果写入文件系统和数据库。支持任务取消和进度上报。

    典型用法：
    - 作为独立进程运行：TTSWorker().run_forever()
    - 集成到应用中：调用 run_once() 处理单个任务
    """

    def __init__(self, adapter: OmniVoiceAdapter | None = None) -> None:
        self.settings = get_settings()
        # 存储服务：负责管理音频文件的输出路径和文件系统操作
        self.storage = StorageService(self.settings)
        # TTS 适配器：封装 OmniVoice 模型的调用（可注入，便于测试）
        self.adapter = adapter or OmniVoiceAdapter(self.settings)

    def run_forever(self) -> None:
        """
        无限循环轮询并处理任务。

        每次循环调用 run_once() 尝试处理一个任务：
        - 如果有任务被处理，立即进入下一轮（不等待）
        - 如果没有待处理任务，休眠 worker_poll_seconds 秒后再查询
        """
        while True:
            handled = self.run_once()
            if not handled:
                time.sleep(self.settings.worker_poll_seconds)

    def run_once(self) -> bool:
        """
        尝试从队列中取出并处理一个任务。

        采用悲观锁模式：先在事务中将任务状态更新为 "running"，
        再在事务外执行耗时的合成操作，避免长时间占用数据库连接。

        Returns:
            True  - 成功取出并处理了一个任务（无论成功或失败）
            False - 队列中没有待处理的任务
        """
        with session_scope() as db:
            # 查询最早的待处理任务，按创建时间排序确保 FIFO 顺序
            job = db.execute(select(TTSJob).where(TTSJob.status == "queued").order_by(TTSJob.created_at)).scalar_one_or_none()
            if job is None:
                return False
            # 将任务标记为 "running"，防止其他 Worker 重复领取
            job.status = "running"
            job.started_at = datetime.now(UTC)
            db.flush()
            # 保存 job_id，后续在独立事务中使用
            # （因为合成过程耗时长，不能在整个过程中保持数据库会话）
            job_id = job.id

        LOGGER.info("Job %s: picked from queue, start processing", job_id)
        try:
            self._process_job(job_id)
            LOGGER.info("Job %s: finished successfully", job_id)
        except Exception as exc:
            LOGGER.exception("Job %s: failed", job_id)
            # 任务失败：更新状态为 "failed"，记录错误信息和结束时间
            with session_scope() as db:
                job = db.get(TTSJob, job_id)
                if job is not None:
                    job.status = "failed"
                    job.error_message = str(exc)
                    job.finished_at = datetime.now(UTC)
        return True

    def _process_job(self, job_id: int) -> None:
        """
        处理单个 TTS 任务的核心逻辑。

        流程：
        1. 从数据库加载任务关联的叙述者配置和章节列表
        2. 预计算总段落数（用于进度跟踪）
        3. 逐章节合成音频，每章完成后更新进度和音频资源记录
        4. 所有章节完成后将任务标记为 "completed"

        Args:
            job_id: 要处理的任务 ID

        Raises:
            RuntimeError: 任务或关联实体在数据库中不存在
        """
        with session_scope() as db:
            job = db.get(TTSJob, job_id)
            if job is None:
                raise RuntimeError("Job not found")
            # 获取叙述者配置（包含语音模式、参考音频等信息）
            narrator = db.execute(select(NarratorProfile).where(NarratorProfile.book_id == job.book_id)).scalar_one()
            chapter_ids = job.selected_chapter_ids or []
            # 按章节位置排序，确保合成顺序与书籍目录一致
            chapters = db.execute(select(Chapter).where(Chapter.id.in_(chapter_ids)).order_by(Chapter.position)).scalars().all()
            if not chapters:
                raise RuntimeError("Job has no chapters")

            # 从叙述者配置中提取语音合成参数
            voice_mode = narrator.voice_mode  # auto / clone / design
            ref_audio = narrator.reference_audio_path  # 声音克隆的参考音频路径
            ref_text = narrator.reference_text  # 参考音频对应的文本
            instruct = narrator.instruct_text or ""  # 语音设计的自然语言描述

            # 预计算所有章节的总段落数，用于前端进度展示
            total_segments = sum(
                len(split_chapter_into_segments(chapter.content, self.settings.segment_target_chars, self.settings.segment_max_chars))
                for chapter in chapters
            )
            job.total_segments = total_segments
            db.flush()

        LOGGER.info(
            "Job %s: voice_mode=%s, chapters=%d, total_segments=%d",
            job_id, voice_mode, len(chapters), total_segments,
        )

        # 逐章节处理
        for chapter in chapters:
            with session_scope() as db:
                job = db.get(TTSJob, job_id)
                if job is None:
                    raise RuntimeError("Job not found during processing")
                # 检查用户是否请求取消任务
                if job.status == "cancel_requested":
                    job.status = "canceled"
                    job.finished_at = datetime.now(UTC)
                    LOGGER.info("Job %s: canceled by user", job_id)
                    return
                # 记录当前正在处理的章节 ID，便于前端展示进度
                job.current_chapter_id = chapter.id
                db.flush()

            # 将章节内容按字符数分割为多个段落，每段独立合成
            # segment_target_chars: 目标段落字符数（影响合成质量和段落数量）
            # segment_max_chars: 段落最大字符数（防止超出模型输入限制）
            segments = split_chapter_into_segments(chapter.content, self.settings.segment_target_chars, self.settings.segment_max_chars)
            # 生成音频文件的存储路径（按 book_id/chapter_position 格式组织）
            output_path = self.storage.chapter_audio_path(chapter.book_id, chapter.id, chapter.position)
            LOGGER.info(
                "Job %s: synthesizing chapter %d (%s), segments=%d",
                job_id, chapter.position, chapter.title, len(segments),
            )

            # 进度回调函数：每完成一个段落时更新数据库中的已完成段落数
            def _on_segment_done(completed: int, total: int) -> None:
                with session_scope() as db:
                    j = db.get(TTSJob, job_id)
                    if j is not None:
                        j.completed_segments += 1
                        db.flush()
                LOGGER.info("Job %s: chapter %d segment %d/%d done", job_id, chapter.position, completed, total)

            # 调用 TTS 适配器执行实际的音频合成
            result = self.adapter.synthesize_segments_to_file(
                segments, output_path,
                voice_mode=voice_mode,
                ref_audio=ref_audio,
                ref_text=ref_text,
                instruct=instruct,
                on_segment_done=_on_segment_done,
            )

            # 合成完成后，更新数据库中的音频资源记录
            with session_scope() as db:
                job = db.get(TTSJob, job_id)
                fresh_chapter = db.get(Chapter, chapter.id)
                if job is None or fresh_chapter is None:
                    raise RuntimeError("Database entities disappeared")
                # 查询是否已存在该章节的音频资源记录
                asset = db.execute(
                    select(AudioAsset).where(AudioAsset.chapter_id == fresh_chapter.id, AudioAsset.asset_type == "chapter_wav")
                ).scalar_one_or_none()
                if asset is None:
                    # 首次合成：创建新的音频资源记录
                    asset = AudioAsset(
                        book_id=fresh_chapter.book_id,
                        chapter_id=fresh_chapter.id,
                        job_id=job.id,
                        asset_type="chapter_wav",
                        file_path=str(result.output_path),
                        duration_seconds=result.duration_seconds,
                    )
                    db.add(asset)
                else:
                    # 重新合成：更新已有记录的文件路径和时长
                    asset.file_path = str(result.output_path)
                    asset.duration_seconds = result.duration_seconds
                    asset.job_id = job.id
                # 更新任务进度：已完成章节数 +1，清除当前章节标记
                job.completed_chapters += 1
                job.current_chapter_id = None
                db.flush()
            LOGGER.info(
                "Job %s: chapter %d done, duration=%.1fs, output=%s",
                job_id, chapter.position, result.duration_seconds, output_path,
            )

        # 所有章节处理完毕，将任务标记为 "completed"
        with session_scope() as db:
            job = db.get(TTSJob, job_id)
            if job is None:
                return
            # 只有未被取消的任务才标记为完成（取消的任务已在循环中处理）
            if job.status != "canceled":
                job.status = "completed"
                job.finished_at = datetime.now(UTC)


# 入口点：可直接运行此文件启动 Worker 进程
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    from app.db.session import init_db
    # 初始化数据库表结构（如果尚未创建）
    init_db()
    # 启动无限轮询循环
    TTSWorker().run_forever()
