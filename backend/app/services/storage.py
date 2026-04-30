from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path
from typing import Iterable
from uuid import uuid4

from app.core.config import Settings, get_settings


# 文件名安全正则：保留中文、字母、数字、点、连字符和下划线，其余替换为下划线
_FILENAME_SAFE_RE = re.compile(r"[^\w一-鿿.-]+", re.UNICODE)


class StorageService:
    """
    文件存储服务，管理书籍相关的所有文件操作。

    目录结构：
    {data_root}/books/{book_id}/
        source/           — 原始上传文件 + normalized.txt（归一化文本）
        chapters/         — 章节文本快照（用于版本对比）
        narrator/         — 参考音频文件
        audio/chapters/   — TTS 合成生成的 WAV 音频
        exports/          — 整书打包下载的 ZIP 文件
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @staticmethod
    def safe_name(name: str) -> str:
        """
        将文件名转为安全字符串，保留中文和基本字符。

        替换不安全字符为下划线，去除首尾的点和下划线。
        如果结果为空（如全是特殊字符），则生成 UUID 作为文件名。
        """
        candidate = _FILENAME_SAFE_RE.sub("_", name).strip("._")
        return candidate or uuid4().hex

    def book_root(self, book_id: int) -> Path:
        """返回书籍的根目录路径：{data_root}/books/{book_id}/"""
        return self.settings.data_root / "books" / str(book_id)

    def ensure_book_dirs(self, book_id: int) -> None:
        """确保书籍的所有子目录都已创建。"""
        root = self.book_root(book_id)
        for relative in ["source", "chapters", "narrator", "audio/chapters", "exports"]:
            (root / relative).mkdir(parents=True, exist_ok=True)

    def save_bytes(self, path: Path, data: bytes) -> Path:
        """将二进制数据写入指定路径，自动创建父目录。"""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def save_book_source(self, book_id: int, filename: str, data: bytes) -> Path:
        """保存用户上传的原始 TXT 文件到 source/ 目录。"""
        self.ensure_book_dirs(book_id)
        safe = self.safe_name(filename)
        return self.save_bytes(self.book_root(book_id) / "source" / safe, data)

    def save_normalized_text(self, book_id: int, text: str) -> Path:
        """保存归一化后的文本到 source/normalized.txt（清理 BOM、空行等）。"""
        self.ensure_book_dirs(book_id)
        path = self.book_root(book_id) / "source" / "normalized.txt"
        path.write_text(text, encoding="utf-8")
        return path

    def save_reference_audio(self, book_id: int, filename: str, data: bytes) -> Path:
        """保存声音克隆模式下的参考音频文件到 narrator/ 目录。"""
        self.ensure_book_dirs(book_id)
        suffix = Path(filename).suffix or ".wav"
        path = self.book_root(book_id) / "narrator" / f"reference{suffix}"
        return self.save_bytes(path, data)

    def save_chapter_snapshot(self, book_id: int, position: int, title: str, content: str) -> Path:
        """
        保存章节文本快照到 chapters/ 目录。

        文件名格式：{position:04d}_{safe_title}.txt
        用于记录章节的编辑历史，便于版本对比和回滚。
        """
        self.ensure_book_dirs(book_id)
        safe_title = self.safe_name(title)[:80]
        path = self.book_root(book_id) / "chapters" / f"{position:04d}_{safe_title}.txt"
        path.write_text(content, encoding="utf-8")
        return path

    def chapter_audio_path(self, book_id: int, chapter_id: int, position: int) -> Path:
        """
        生成章节音频文件的存储路径。

        文件名格式：{position:04d}_{chapter_id}.wav
        位置编号在前确保文件按章节顺序排列。
        """
        self.ensure_book_dirs(book_id)
        return self.book_root(book_id) / "audio" / "chapters" / f"{position:04d}_{chapter_id}.wav"

    def build_book_zip(self, book_id: int, chapter_files: Iterable[tuple[str, Path]]) -> Path:
        """
        将多个章节音频文件打包为 ZIP，用于整书下载。

        Args:
            book_id: 书籍 ID
            chapter_files: (归档文件名, 实际文件路径) 的迭代器

        Returns:
            生成的 ZIP 文件路径
        """
        self.ensure_book_dirs(book_id)
        zip_path = self.book_root(book_id) / "exports" / f"book_{book_id}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for arcname, file_path in chapter_files:
                if file_path.exists():
                    zf.write(file_path, arcname=arcname)
        return zip_path

    def delete_book_data(self, book_id: int) -> None:
        """
        删除书籍的所有磁盘文件（整个书籍目录树）。

        通常在删除书籍数据库记录前调用，
        确保不会留下孤立的文件。
        """
        root = self.book_root(book_id)
        if root.exists():
            shutil.rmtree(root)
