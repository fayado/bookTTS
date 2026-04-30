from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(slots=True)
class ParsedText:
    filename: str
    text: str
    encoding: str


def parse_txt_bytes(data: bytes, filename: str) -> ParsedText:
    encodings = ["utf-8-sig", "utf-16", "gb18030", "big5"]
    last_error: UnicodeDecodeError | None = None
    for encoding in encodings:
        try:
            return ParsedText(filename=filename, text=normalize_text(data.decode(encoding)), encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc
    if last_error is not None:
        raise last_error
    raise UnicodeDecodeError("utf-8", b"", 0, 1, "Unable to decode text")


def normalize_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("\ufeff", "")
    normalized = normalized.replace("\u3000", " ")
    normalized = re.sub(r"\t+", " ", normalized)
    normalized = re.sub(r"[ \u00A0]+\n", "\n", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    normalized = re.sub(r"(?m)^\s*第?\d+页\s*$", "", normalized)
    normalized = re.sub(r"(?m)^\s*www\.[^\s]+\s*$", "", normalized)
    return normalized.strip()


def text_char_count(text: str) -> int:
    return len(re.sub(r"\s+", "", text))
