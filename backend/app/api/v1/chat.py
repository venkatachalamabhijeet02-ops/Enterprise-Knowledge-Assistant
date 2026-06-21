"""
RAG chat endpoints — ask questions grounded in uploaded PDFs (Phase 5–6).
"""

import uuid
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.chat import (
    ChatSessionDetail,
    ChatSessionSummary,
    CreateSessionRequest,
    SendMessageRequest,
    SendMessageResponse,
)
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/sessions", response_model=List[ChatSessionSummary])
def list_chat_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[ChatSessionSummary]:
    """List the current user's chat history (Phase 6)."""
    service = ChatService(db)
    return service.list_sessions(current_user)


@router.post(
    "/sessions",
    response_model=ChatSessionSummary,
    status_code=status.HTTP_201_CREATED,
)
def create_chat_session(
    payload: CreateSessionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatSessionSummary:
    """Start a new chat thread."""
    service = ChatService(db)
    return service.create_session(current_user, title=payload.title)


@router.get("/sessions/{session_id}", response_model=ChatSessionDetail)
def get_chat_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatSessionDetail:
    """Get one chat with full message history and citations."""
    service = ChatService(db)
    return service.get_session(current_user, session_id)


@router.post(
    "/sessions/{session_id}/messages",
    response_model=SendMessageResponse,
)
def send_chat_message(
    session_id: uuid.UUID,
    payload: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SendMessageResponse:
    """
    Ask a question (Phase 5 RAG):
    retrieve relevant chunks → LLM answer → save history + citations (Phase 6).
    """
    service = ChatService(db)
    return service.send_message(
        current_user,
        session_id,
        content=payload.content,
        top_k=payload.top_k,
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a chat session and all its messages."""
    service = ChatService(db)
    service.delete_session(current_user, session_id)
