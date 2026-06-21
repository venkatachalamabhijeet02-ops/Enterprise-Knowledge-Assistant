"""
RAG chat business logic — retrieve, generate, persist (Phase 5–6).
"""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.chat_repository import ChatRepository
from app.schemas.chat import (
    ChatMessageResponse,
    ChatSessionDetail,
    ChatSessionSummary,
    CitationResponse,
    SendMessageResponse,
)
from app.services.indexing_service import IndexingService
from app.services.llm_service import LLMService


def _truncate_title(text: str, max_len: int = 60) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1] + "…"


def _build_context(hits: List[CitationResponse]) -> str:
    if not hits:
        return "No relevant document excerpts were found."

    parts: List[str] = []
    for index, hit in enumerate(hits, start=1):
        page_info = f", page {hit.page_number}" if hit.page_number else ""
        parts.append(
            f"[Source {index}] {hit.original_filename}{page_info} "
            f"(chunk {hit.chunk_index + 1}, relevance {hit.score:.0%}):\n{hit.text}"
        )
    return "\n\n".join(parts)


def _message_to_response(message) -> ChatMessageResponse:
    citations = None
    if message.citations:
        citations = [CitationResponse(**item) for item in message.citations]
    return ChatMessageResponse(
        id=message.id,
        role=message.role,
        content=message.content,
        citations=citations,
        created_at=message.created_at,
    )


class ChatService:
    """Coordinates RAG retrieval, LLM answers, and chat history."""

    def __init__(self, db: Session) -> None:
        self.repo = ChatRepository(db)
        self.db = db
        self._indexing = None

    def _get_indexing(self) -> IndexingService:
        if self._indexing is None:
            self._indexing = IndexingService(self.db)
        return self._indexing

    def create_session(self, user: User, title: Optional[str] = None) -> ChatSessionSummary:
        session = self.repo.create_session(user.id, title=title or "New chat")
        return ChatSessionSummary(
            id=session.id,
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=0,
        )

    def list_sessions(self, user: User) -> List[ChatSessionSummary]:
        sessions = self.repo.list_sessions(user.id)
        return [
            ChatSessionSummary(
                id=session.id,
                title=session.title,
                created_at=session.created_at,
                updated_at=session.updated_at,
                message_count=self.repo.count_messages(session.id),
            )
            for session in sessions
        ]

    def get_session(self, user: User, session_id: uuid.UUID) -> ChatSessionDetail:
        session = self.repo.get_session_for_user(session_id, user.id)
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found",
            )
        return ChatSessionDetail(
            id=session.id,
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
            messages=[_message_to_response(m) for m in session.messages],
        )

    def delete_session(self, user: User, session_id: uuid.UUID) -> None:
        session = self.repo.get_session_for_user(session_id, user.id)
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found",
            )
        self.repo.delete_session(session)

    def send_message(
        self,
        user: User,
        session_id: uuid.UUID,
        content: str,
        top_k: int = 5,
    ) -> SendMessageResponse:
        session = self.repo.get_session_for_user(session_id, user.id)
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found",
            )

        user_message = self.repo.add_message(session_id, role="user", content=content)

        if session.title == "New chat" and self.repo.count_messages(session_id) == 1:
            self.repo.update_session_title(session_id, _truncate_title(content))

        try:
            search_hits = self._get_indexing().search_documents(
                user_id=user.id,
                query=content,
                top_k=top_k,
            )
            citations = [
                CitationResponse(
                    document_id=hit.document_id,
                    original_filename=hit.original_filename,
                    chunk_index=hit.chunk_index,
                    text=hit.text,
                    score=hit.score,
                    page_number=hit.page_number,
                )
                for hit in search_hits
            ]
            context = _build_context(citations)
            answer = LLMService().generate_answer(content, context)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        citations_payload = [c.model_dump(mode="json") for c in citations]
        assistant_message = self.repo.add_message(
            session_id,
            role="assistant",
            content=answer,
            citations=citations_payload,
        )

        return SendMessageResponse(
            session_id=session_id,
            user_message=_message_to_response(user_message),
            assistant_message=_message_to_response(assistant_message),
        )
