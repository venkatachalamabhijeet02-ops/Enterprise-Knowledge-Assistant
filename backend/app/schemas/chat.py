from __future__ import annotations

"""
Pydantic schemas for RAG chat API (Phase 5–6).
"""

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class CitationResponse(BaseModel):
    """A source chunk cited in an assistant answer."""

    document_id: uuid.UUID
    original_filename: str
    chunk_index: int
    text: str
    score: float
    page_number: Optional[int] = None


class ChatMessageResponse(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    citations: Optional[List[CitationResponse]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionSummary(BaseModel):
    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = {"from_attributes": True}


class ChatSessionDetail(BaseModel):
    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessageResponse]

    model_config = {"from_attributes": True}


class CreateSessionRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=255)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=10)


class SendMessageResponse(BaseModel):
    session_id: uuid.UUID
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
