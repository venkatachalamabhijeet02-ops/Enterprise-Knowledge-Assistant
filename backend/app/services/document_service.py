"""
Business logic for PDF document upload and management (Phase 3–4).
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import List

from fastapi import BackgroundTasks, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import DocumentResponse, DocumentSearchHit, DocumentSearchRequest
from app.tasks.indexing_tasks import run_document_indexing

settings = get_settings()

# PDF files start with this magic byte sequence
PDF_MAGIC = b"%PDF"


class DocumentService:
    """Handles PDF validation, disk storage, metadata, and indexing."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = DocumentRepository(db)
        self.upload_root = Path(settings.upload_dir)
        self._indexing = None

    def _get_indexing(self):
        """Lazy-load indexing (ChromaDB) only when Phase 4 features are used."""
        if self._indexing is None:
            from app.services.indexing_service import IndexingService

            self._indexing = IndexingService(self.db)
        return self._indexing

    def list_documents(self, user: User) -> List[DocumentResponse]:
        documents = self.repo.list_by_user(user.id)
        return [DocumentResponse.model_validate(doc) for doc in documents]

    def get_document(self, user: User, document_id: uuid.UUID) -> DocumentResponse:
        document = self.repo.get_by_id_for_user(document_id, user.id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )
        return DocumentResponse.model_validate(document)

    async def upload_document(
        self,
        user: User,
        file: UploadFile,
        background_tasks: BackgroundTasks,
    ) -> DocumentResponse:
        """Validate PDF, save to disk, store metadata, queue indexing."""
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename is required",
            )

        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are allowed",
            )

        contents = await file.read()
        if not contents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty file",
            )

        if len(contents) > settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds {settings.max_upload_size_mb} MB limit",
            )

        if not contents.startswith(PDF_MAGIC):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File is not a valid PDF",
            )

        document_id = uuid.uuid4()
        stored_filename = f"{document_id}.pdf"
        user_dir = self.upload_root / str(user.id)
        user_dir.mkdir(parents=True, exist_ok=True)
        absolute_path = user_dir / stored_filename

        absolute_path.write_bytes(contents)

        relative_path = absolute_path.relative_to(self.upload_root.resolve())

        document = self.repo.create(
            user_id=user.id,
            original_filename=file.filename,
            stored_filename=stored_filename,
            file_path=str(relative_path).replace("\\", "/"),
            file_size=len(contents),
            content_type=file.content_type or "application/pdf",
        )

        background_tasks.add_task(run_document_indexing, document.id)
        return DocumentResponse.model_validate(document)

    def reindex_document(self, user: User, document_id: uuid.UUID) -> DocumentResponse:
        """Rebuild vectors for one document (manual retry)."""
        document = self.repo.get_by_id_for_user(document_id, user.id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        self._get_indexing().reindex_document(document)
        refreshed = self.repo.get_by_id(document_id)
        return DocumentResponse.model_validate(refreshed)

    def search_documents(
        self,
        user: User,
        payload: DocumentSearchRequest,
    ) -> List[DocumentSearchHit]:
        """Semantic search over the user's indexed PDF chunks."""
        try:
            return self._get_indexing().search_documents(
                user_id=user.id,
                query=payload.query,
                top_k=payload.top_k,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

    def delete_document(self, user: User, document_id: uuid.UUID) -> None:
        document = self.repo.get_by_id_for_user(document_id, user.id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        try:
            self._get_indexing().delete_document_vectors(document.id)
        except RuntimeError:
            pass  # Chroma unavailable — still delete file + DB row

        file_on_disk = (self.upload_root / document.file_path).resolve()
        if file_on_disk.exists():
            file_on_disk.unlink()

        self.repo.delete(document)
