from __future__ import annotations

import re


SENTENCE_RE = re.compile(r"[^。！？!?；;]+[。！？!?；;]?|.+$", re.MULTILINE)


def split_chapter_into_segments(text: str, target_chars: int = 140, max_chars: int = 220) -> list[str]:
    paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
    segments: list[str] = []
    buffer = ""

    for paragraph in paragraphs:
        sentences = [item.strip() for item in SENTENCE_RE.findall(paragraph) if item.strip()]
        if not sentences:
            sentences = [paragraph]
        for sentence in sentences:
            if len(sentence) > max_chars:
                for start in range(0, len(sentence), max_chars):
                    segments.append(sentence[start : start + max_chars].strip())
                buffer = ""
                continue
            proposed = sentence if not buffer else f"{buffer}{sentence}"
            if buffer and len(proposed) > max_chars:
                segments.append(buffer.strip())
                buffer = sentence
            elif len(proposed) >= target_chars:
                segments.append(proposed.strip())
                buffer = ""
            else:
                buffer = proposed
        if buffer:
            segments.append(buffer.strip())
            buffer = ""

    if buffer:
        segments.append(buffer.strip())

    return [segment for segment in segments if segment]
