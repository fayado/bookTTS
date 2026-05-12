from pathlib import Path

from app.db.models import AudioAsset, Book, Chapter, NarratorProfile, TTSJob
from app.db.session import session_scope
from app.services.tts_adapter import TTSResult
from app.workers.tts_worker import TTSWorker


class SuccessfulAdapter:
    def synthesize_segments_to_file(self, segments, output_path, voice_mode="auto", ref_audio=None, ref_text="", instruct="", pause_ms=250, on_segment_done=None):
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"RIFFdemo")
        if on_segment_done:
            for i in range(len(segments)):
                on_segment_done(i + 1, len(segments))
        return TTSResult(sample_rate=24000, duration_seconds=1.0, output_path=output)


class FailingAdapter(SuccessfulAdapter):
    def synthesize_segments_to_file(self, segments, output_path, voice_mode="auto", ref_audio=None, ref_text="", instruct="", pause_ms=250, on_segment_done=None):
        raise RuntimeError("boom")


def seed_job() -> int:
    with session_scope() as session:
        book = Book(title="任务测试", status="draft")
        session.add(book)
        session.flush()

        chapter = Chapter(
            book_id=book.id,
            position=1,
            title="第1章",
            content="第一句。第二句。",
            char_count=6,
            needs_review=False,
            excluded=False,
            split_confidence=0.9,
        )
        session.add(chapter)
        session.add(
            NarratorProfile(
                book_id=book.id,
                voice_mode="auto",
                reference_audio_path=None,
                reference_text="参考文本",
                instruct_text=None,
            )
        )
        session.flush()

        job = TTSJob(
            book_id=book.id,
            status="queued",
            selected_chapter_ids=[chapter.id],
            total_chapters=1,
            completed_chapters=0,
            total_segments=0,
            completed_segments=0,
        )
        session.add(job)
        session.flush()
        return job.id


def test_worker_completes_job(app_env):
    job_id = seed_job()
    worker = TTSWorker(adapter=SuccessfulAdapter())

    handled = worker.run_once()

    assert handled is True
    with session_scope() as session:
        job = session.get(TTSJob, job_id)
        assets = session.query(AudioAsset).filter(AudioAsset.job_id == job_id).all()
        assert job is not None
        assert job.status == "completed"
        assert job.completed_chapters == 1
        assert job.completed_segments >= 1
        assert len(assets) == 1


def test_worker_marks_failed_job(app_env):
    job_id = seed_job()
    worker = TTSWorker(adapter=FailingAdapter())

    handled = worker.run_once()

    assert handled is True
    with session_scope() as session:
        job = session.get(TTSJob, job_id)
        assert job is not None
        assert job.status == "failed"
        assert "boom" in (job.error_message or "")


def test_cancel_queued_job(client):
    response = client.post(
        "/api/books",
        data={"title": "取消测试"},
        files={
            "book_file": ("book.txt", "第1章\n正文".encode("utf-8"), "text/plain"),
        },
    )
    book_id = response.json()["book_id"]
    job_response = client.post(f"/api/books/{book_id}/jobs", json={})
    job_id = job_response.json()["job_id"]

    cancel_response = client.post(f"/api/jobs/{job_id}/cancel")
    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "canceled"


def test_cancel_running_job_sets_cancel_requested(app_env):
    with session_scope() as session:
        book = Book(title="运行中任务", status="draft")
        session.add(book)
        session.flush()
        job = TTSJob(
            book_id=book.id,
            status="running",
            selected_chapter_ids=[],
            total_chapters=1,
            completed_chapters=0,
            total_segments=0,
            completed_segments=0,
        )
        session.add(job)
        session.flush()
        job_id = job.id

    from app.main import create_app
    from fastapi.testclient import TestClient

    app = create_app()
    with TestClient(app) as client:
        cancel_response = client.post(f"/api/jobs/{job_id}/cancel")
        assert cancel_response.status_code == 200
        assert cancel_response.json()["status"] == "cancel_requested"
