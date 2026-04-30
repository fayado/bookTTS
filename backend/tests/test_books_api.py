import io
import wave

from app.db.models import Chapter, NarratorProfile
from app.db.session import session_scope


def make_wav_bytes() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(24000)
        wav_file.writeframes(b"\x00\x00" * 2400)
    return buffer.getvalue()


def test_update_split_merge_chapter_flow(client):
    response = client.post(
        "/api/books",
        data={"title": "测试小说"},
        files={
            "book_file": ("book.txt", "第1章 开始\n第一段。\n\n第二段。\n\n第2章 继续\n第三段。".encode("utf-8"), "text/plain"),
        },
    )
    assert response.status_code == 200
    book_id = response.json()["book_id"]

    chapters_response = client.get(f"/api/books/{book_id}/chapters")
    chapters = chapters_response.json()
    assert len(chapters) == 2

    first_id = chapters[0]["id"]
    second_id = chapters[1]["id"]

    update_response = client.patch(f"/api/chapters/{first_id}", json={"title": "第1章 修订", "content": "甲。\n\n乙。", "needs_review": False})
    assert update_response.status_code == 200
    assert update_response.json()["title"] == "第1章 修订"

    split_response = client.post(
        f"/api/books/{book_id}/chapters/split",
        json={"chapter_id": first_id, "paragraph_index": 1, "new_title_second": "第1章 修订（下）"},
    )
    assert split_response.status_code == 200

    chapters_after_split = client.get(f"/api/books/{book_id}/chapters").json()
    assert len(chapters_after_split) == 3
    assert chapters_after_split[1]["title"] == "第1章 修订（下）"

    merge_response = client.post(
        f"/api/books/{book_id}/chapters/merge",
        json={"chapter_ids": [first_id, split_response.json()["new_chapter_id"]], "title": "第1章 合并"},
    )
    assert merge_response.status_code == 200

    chapters_after_merge = client.get(f"/api/books/{book_id}/chapters").json()
    assert len(chapters_after_merge) == 2
    assert chapters_after_merge[0]["title"] == "第1章 合并"
    assert chapters_after_merge[1]["id"] == second_id


def test_create_job_in_auto_mode(client):
    response = client.post(
        "/api/books",
        data={"title": "自动模式小说"},
        files={"book_file": ("book.txt", "第1章\n正文".encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 200
    book_id = response.json()["book_id"]

    job_response = client.post(f"/api/books/{book_id}/jobs", json={})
    assert job_response.status_code == 200
    assert job_response.json()["status"] == "queued"


def test_create_job_clone_mode_requires_audio(client):
    response = client.post(
        "/api/books",
        data={"title": "克隆模式小说"},
        files={"book_file": ("book.txt", "第1章\n正文".encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 200
    book_id = response.json()["book_id"]

    client.patch(f"/api/books/{book_id}/voice", json={"voice_mode": "clone"})

    job_response = client.post(f"/api/books/{book_id}/jobs", json={})
    assert job_response.status_code == 400
    assert "reference audio" in job_response.text.lower()


def test_create_job_design_mode_requires_instruct(client):
    response = client.post(
        "/api/books",
        data={"title": "设计模式小说"},
        files={"book_file": ("book.txt", "第1章\n正文".encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 200
    book_id = response.json()["book_id"]

    client.patch(f"/api/books/{book_id}/voice", json={"voice_mode": "design"})

    job_response = client.post(f"/api/books/{book_id}/jobs", json={})
    assert job_response.status_code == 400
    assert "instruct text" in job_response.text.lower()


def test_voice_config_endpoints(client):
    response = client.post(
        "/api/books",
        data={"title": "语音配置测试"},
        files={"book_file": ("book.txt", "第1章\n正文".encode("utf-8"), "text/plain")},
    )
    book_id = response.json()["book_id"]

    resp = client.patch(
        f"/api/books/{book_id}/voice",
        json={"voice_mode": "design", "instruct_text": "female, young adult, high pitch"},
    )
    assert resp.status_code == 200
    assert resp.json()["voice_mode"] == "design"
    assert resp.json()["instruct_text"] == "female, young adult, high pitch"

    resp = client.patch(
        f"/api/books/{book_id}/voice",
        json={"voice_mode": "auto"},
    )
    assert resp.status_code == 200
    assert resp.json()["voice_mode"] == "auto"


def test_upload_reference_audio(client):
    response = client.post(
        "/api/books",
        data={"title": "参考音频测试"},
        files={"book_file": ("book.txt", "第1章\n正文".encode("utf-8"), "text/plain")},
    )
    book_id = response.json()["book_id"]

    resp = client.post(
        f"/api/books/{book_id}/reference-audio",
        files={"reference_audio": ("ref.wav", make_wav_bytes(), "audio/wav")},
        data={"reference_text": "参考文本"},
    )
    assert resp.status_code == 200
    assert resp.json()["voice_mode"] == "clone"


def test_create_job_with_selected_chapters_only(client):
    response = client.post(
        "/api/books",
        data={"title": "选择章节小说"},
        files={
            "book_file": (
                "book.txt",
                "第1章 开始\n第一段。\n\n第2章 继续\n第二段。\n\n第3章 结束\n第三段。".encode("utf-8"),
                "text/plain",
            ),
        },
    )
    assert response.status_code == 200
    book_id = response.json()["book_id"]

    chapters = client.get(f"/api/books/{book_id}/chapters").json()
    assert len(chapters) == 3

    selected_ids = [chapters[0]["id"], chapters[2]["id"]]
    job_response = client.post(f"/api/books/{book_id}/jobs", json={"chapter_ids": selected_ids})
    assert job_response.status_code == 200

    with session_scope() as session:
        from app.db.models import TTSJob

        job = session.get(TTSJob, job_response.json()["job_id"])
        assert job is not None
        assert job.selected_chapter_ids == selected_ids
        assert job.total_chapters == 2
