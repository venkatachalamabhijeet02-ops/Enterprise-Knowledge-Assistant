from __future__ import annotations

"""
Data access layer for chat sessions and messages.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.chat import ChatMessage, ChatSession


class ChatRepository:
    """CRUD for chat sessions and messages."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_session(self, user_id: uuid.UUID, title: str = "New chat") -> ChatSession:
        session = ChatSession(user_id=user_id, title=title)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def list_sessions(self, user_id: uuid.UUID) -> List[ChatSession]:
        stmt = (
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(ChatSession.updated_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_session_for_user(
        self, session_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[ChatSession]:
        stmt = (
            select(ChatSession)
            .options(selectinload(ChatSession.messages))
            .where(
                ChatSession.id == session_id,
                ChatSession.user_id == user_id,
            )
        )
        return self.db.scalars(stmt).first()

    def delete_session(self, session: ChatSession) -> None:
        self.db.delete(session)
        self.db.commit()

    def add_message(
        self,
        session_id: uuid.UUID,
        role: str,
        content: str,
        citations: Optional[List[Dict[str, Any]]] = None,
    ) -> ChatMessage:
        message = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            citations=citations,
        )
        self.db.add(message)

        session = self.db.get(ChatSession, session_id)
        if session is not None:
            session.updated_at = datetime.now(timezone.utc)

        self.db.commit()
        self.db.refresh(message)
        return message

    def update_session_title(self, session_id: uuid.UUID, title: str) -> None:
        session = self.db.get(ChatSession, session_id)
        if session is not None:
            session.title = title[:255]
            self.db.commit()

    def count_messages(self, session_id: uuid.UUID) -> int:
        stmt = select(func.count()).select_from(ChatMessage).where(
            ChatMessage.session_id == session_id
        )
        return int(self.db.scalar(stmt) or 0)
