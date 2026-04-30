from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path
from typing import Iterable
from uuid import uuid4

from app.core.config import Settings, get_settings


_FILENAME_SAFE_RE = re.compile(r"[^\w\u4e00-\u9fff.-]+", re.UNICODE)


class StorageService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @staticmethod
    def safe_name(name: str) -> str:
        candidate = _FILENAME_SAFE_RE.sub("_", name).strip("._")
        return candidate or uuid4().hex

    def book_root(self, book_id: int) -> Path:
        return self.settings.data_root / "books" / str(book_id)

    def ensure_book_dirs(self, book_id: int) -> None:
        root = self.book_root(book_id)
        for relative in ["source", "chapters", "narrator", "audio/chapters", "exports"]:
            (root / relative).mkdir(parents=True, exist_ok=True)

    def save_bytes(self, path: Path, data: bytes) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def save_book_source(self, book_id: int, filename: str, data: bytes) -> Path:
        self.ensure_book_dirs(book_id)
        safe = self.safe_name(filename)
        return self.save_bytes(self.book_root(book_id) / "source" / safe, data)

    def save_normalized_text(self, book_id: int, text: str) -> Path:
        self.ensure_book_dirs(book_id)
        path = self.book_root(book_id) / "source" / "normalized.txt"
        path.write_text(text, encoding="utf-8")
        return path

    def save_reference_audio(self, book_id: int, filename: str, data: bytes) -> Path:
        self.ensure_book_dirs(book_id)
        suffix = Path(filename).suffix or ".wav"
        path = self.book_root(book_id) / "narrator" / f"reference{suffix}"
        return self.save_bytes(path, data)

    def save_chapter_snapshot(self, book_id: int, position: int, title: str, content: str) -> Path:
        self.ensure_book_dirs(book_id)
        safe_title = self.safe_name(title)[:80]
        path = self.book_root(book_id) / "chapters" / f"{position:04d}_{safe_title}.txt"
        path.write_text(content, encoding="utf-8")
        return path

    def chapter_audio_path(self, book_id: int, chapter_id: int, position: int) -> Path:
        self.ensure_book_dirs(book_id)
        return self.book_root(book_id) / "audio" / "chapters" / f"{position:04d}_{chapter_id}.wav"

    def build_book_zip(self, book_id: int, chapter_files: Iterable[tuple[str, Path]]) -> Path:
        self.ensure_book_dirs(book_id)
        zip_path = self.book_root(book_id) / "exports" / f"book_{book_id}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for arcname, file_path in chapter_files:
                if file_path.exists():
                    zf.write(file_path, arcname=arcname)
        return zip_path

    def delete_book_data(self, book_id: int) -> None:
        root = self.book_root(book_id)
        if root.exists():
            shutil.rmtree(root)
