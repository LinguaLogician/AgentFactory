from __future__ import annotations

import hashlib
import re

from llmwiki.domain import Chunk, Document


def chunk_documents(
    documents: list[Document],
    chunk_chars: int,
    chunk_overlap: int,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for document in documents:
        chunks.extend(chunk_document(document, chunk_chars, chunk_overlap))
    return chunks


def chunk_document(document: Document, chunk_chars: int, chunk_overlap: int) -> list[Chunk]:
    text = _normalize_text(document.text)
    if not text:
        return []

    segments = _split_segments(text)
    chunks: list[Chunk] = []
    current: list[str] = []
    current_len = 0

    for segment in segments:
        segment_len = len(segment)
        if current and current_len + segment_len + 2 > chunk_chars:
            _append_chunk(chunks, document, "\n\n".join(current))
            overlap_text = chunks[-1].text[-chunk_overlap:] if chunk_overlap > 0 else ""
            current = [overlap_text, segment] if overlap_text else [segment]
            current_len = sum(len(item) for item in current)
        else:
            current.append(segment)
            current_len += segment_len + 2

    if current:
        _append_chunk(chunks, document, "\n\n".join(current))
    return chunks


def _append_chunk(chunks: list[Chunk], document: Document, text: str) -> None:
    cleaned = text.strip()
    if not cleaned:
        return

    content_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
    chunk_index = len(chunks)
    identity = f"{document.source_path.as_posix()}:{chunk_index}:{content_hash[:16]}"
    chunk_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
    chunks.append(
        Chunk(
            id=chunk_id,
            document_title=document.title,
            source_path=document.source_path,
            text=cleaned,
            chunk_index=chunk_index,
            content_hash=content_hash,
            metadata=document.metadata,
        )
    )


def _normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_segments(text: str) -> list[str]:
    parts = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    segments: list[str] = []
    for part in parts:
        if len(part) <= 1200:
            segments.append(part)
            continue
        segments.extend(_split_long_segment(part, 1200))
    return segments


def _split_long_segment(segment: str, max_chars: int) -> list[str]:
    pieces: list[str] = []
    start = 0
    while start < len(segment):
        end = min(start + max_chars, len(segment))
        pieces.append(segment[start:end].strip())
        start = end
    return [piece for piece in pieces if piece]
