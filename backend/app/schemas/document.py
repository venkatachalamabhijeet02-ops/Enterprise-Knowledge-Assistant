from __future__ import annotations

"""
Pydantic schemas for document API responses.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    """Document metadata returned to clients (no file bytes)."""

    id: uuid.UUID
    user_id: uuid.UUID
    original_filename: str
    file_size: int
    content_type: str
    index_status: str
    chunk_count: int
    index_error: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentSearchRequest(BaseModel):
    """Semantic search over indexed document chunks (Phase 4)."""

    query: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=5, ge=1, le=20)


class DocumentSearchHit(BaseModel):
    """One matching chunk from vector search."""

    document_id: uuid.UUID
    original_filename: str
    chunk_index: int
    text: str
    score: float
    page_number: Optional[int] = None
