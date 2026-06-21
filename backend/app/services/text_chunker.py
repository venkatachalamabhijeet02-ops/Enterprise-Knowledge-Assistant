"""
Split long text into overlapping chunks for embedding (Phase 4).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from app.core.config import get_settings

settings = get_settings()


@dataclass
class TextChunk:
    """One chunk ready for embedding and storage."""

    text: str
    chunk_index: int
    page_number: Optional[int] = None


def chunk_pages(
    pages: List[tuple[int, str]],
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[TextChunk]:
    """
    Chunk page texts while preserving page_number on each chunk.
    pages: list of (page_number, text) tuples.
    """
    size = chunk_size or settings.chunk_size
    overlap = chunk_overlap or settings.chunk_overlap
    if overlap >= size:
        overlap = max(0, size // 5)

    chunks: List[TextChunk] = []
    chunk_index = 0

    for page_number, page_text in pages:
        start = 0
        text_len = len(page_text)

        while start < text_len:
            end = min(start + size, text_len)
            piece = page_text[start:end].strip()
            if piece:
                chunks.append(
                    TextChunk(
                        text=piece,
                        chunk_index=chunk_index,
                        page_number=page_number,
                    )
                )
                chunk_index += 1

            if end >= text_len:
                break
            start = end - overlap

    return chunks
