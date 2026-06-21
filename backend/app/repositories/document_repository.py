from __future__ import annotations

"""
Data access layer for documents.
"""

import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document


class DocumentRepository:
    """CRUD operations for the Document model."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        user_id: uuid.UUID,
        original_filename: str,
        stored_filename: str,
        file_path: str,
        file_size: int,
        content_type: str,
    ) -> Document:
        document = Document(
            user_id=user_id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_path=file_path,
            file_size=file_size,
            content_type=content_type,
        )
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def list_by_user(self, user_id: uuid.UUID) -> List[Document]:
        stmt = (
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, document_id: uuid.UUID) -> Optional[Document]:
        return self.db.get(Document, document_id)

    def get_by_id_for_user(
        self, document_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[Document]:
        stmt = select(Document).where(
            Document.id == document_id,
            Document.user_id == user_id,
        )
        return self.db.scalars(stmt).first()

    def update_index_status(
        self,
        document_id: uuid.UUID,
        status: str,
        chunk_count: Optional[int] = None,
        index_error: Optional[str] = None,
    ) -> Optional[Document]:
        document = self.db.get(Document, document_id)
        if document is None:
            return None

        document.index_status = status
        if chunk_count is not None:
            document.chunk_count = chunk_count
        document.index_error = index_error
        self.db.commit()
        self.db.refresh(document)
        return document

    def delete(self, document: Document) -> None:
        self.db.delete(document)
        self.db.commit()
