from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.file_parser import text_char_count


PRIMARY_TITLE_RE = re.compile(r"^第[零一二三四五六七八九十百千万两〇\d]+[章节回卷部篇集].*$")
SPECIAL_TITLE_RE = re.compile(r"^(序章|序幕|楔子|引子|前言|后记|尾声|终章|番外).*$")


@dataclass(slots=True)
class ChapterDraft:
    position: int
    title: str
    content: str
    needs_review: bool
    split_confidence: float
    match_type: str

    @property
    def char_count(self) -> int:
        return text_char_count(self.content)


def split_text_into_chapters(text: str, fallback_target_chars: int = 4000) -> list[ChapterDraft]:
    lines = [line.strip() for line in text.split("\n")]
    title_indexes = [idx for idx, line in enumerate(lines) if is_title_line(line)]

    if title_indexes:
        return _split_by_titles(lines, title_indexes)
    return _split_by_fallback(text, fallback_target_chars)


def is_title_line(line: str) -> bool:
    if not line or len(line) > 80:
        return False
    return bool(PRIMARY_TITLE_RE.match(line) or SPECIAL_TITLE_RE.match(line))


def _split_by_titles(lines: list[str], title_indexes: list[int]) -> list[ChapterDraft]:
    chapters: list[ChapterDraft] = []
    first_title_index = title_indexes[0]
    if first_title_index > 0:
        preface = "\n".join(part for part in lines[:first_title_index] if part).strip()
        if preface:
            chapters.append(
                ChapterDraft(
                    position=1,
                    title="开篇",
                    content=preface,
                    needs_review=True,
                    split_confidence=0.45,
                    match_type="preface",
                )
            )

    for offset, start_idx in enumerate(title_indexes):
        next_idx = title_indexes[offset + 1] if offset + 1 < len(title_indexes) else len(lines)
        title = lines[start_idx]
        body_lines = [line for line in lines[start_idx + 1 : next_idx] if line]
        content = "\n\n".join(body_lines).strip()
        if not content:
            continue
        match_type = "special" if SPECIAL_TITLE_RE.match(title) else "chapter"
        confidence = 0.97 if match_type == "chapter" else 0.93
        chapters.append(
            ChapterDraft(
                position=len(chapters) + 1,
                title=title,
                content=content,
                needs_review=False,
                split_confidence=confidence,
                match_type=match_type,
            )
        )

    if not chapters:
        return _split_by_fallback("\n".join(lines), 4000)

    for index, chapter in enumerate(chapters, start=1):
        chapter.position = index
    return chapters


def _split_by_fallback(text: str, target_chars: int) -> list[ChapterDraft]:
    paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
    chapters: list[ChapterDraft] = []
    chunk: list[str] = []
    running_chars = 0

    for paragraph in paragraphs:
        chunk.append(paragraph)
        running_chars += text_char_count(paragraph)
        if running_chars >= target_chars:
            chapters.append(_build_fallback_chapter(len(chapters) + 1, chunk))
            chunk = []
            running_chars = 0

    if chunk:
        chapters.append(_build_fallback_chapter(len(chapters) + 1, chunk))

    if not chapters:
        chapters.append(_build_fallback_chapter(1, [text.strip()]))
    return chapters


def _build_fallback_chapter(position: int, paragraphs: list[str]) -> ChapterDraft:
    return ChapterDraft(
        position=position,
        title=f"第{position}章（待校对）",
        content="\n\n".join(paragraphs).strip(),
        needs_review=True,
        split_confidence=0.35,
        match_type="fallback",
    )
