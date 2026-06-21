"""
Extract plain text from PDF files (Phase 4).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from pypdf import PdfReader


@dataclass
class PageText:
    """Text extracted from one PDF page."""

    page_number: int
    text: str


def extract_text_from_pdf(file_path: Path) -> List[PageText]:
    """
    Read a PDF and return non-empty page texts.
    page_number is 1-based for human-friendly metadata.
    """
    reader = PdfReader(str(file_path))
    pages: List[PageText] = []

    for index, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(PageText(page_number=index + 1, text=text))

    return pages
