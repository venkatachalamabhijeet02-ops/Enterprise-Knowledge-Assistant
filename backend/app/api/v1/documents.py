"""
Document endpoints — PDF upload, indexing, and search (Phase 3–4).
"""

import uuid
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.document import (
    DocumentResponse,
    DocumentSearchHit,
    DocumentSearchRequest,
)
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=List[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[DocumentResponse]:
    """List all PDFs uploaded by the logged-in user."""
    service = DocumentService(db)
    return service.list_documents(current_user)


@router.post("/search", response_model=List[DocumentSearchHit])
def search_documents(
    payload: DocumentSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[DocumentSearchHit]:
    """Semantic search over indexed PDF chunks (Phase 4 test endpoint)."""
    service = DocumentService(db)
    return service.search_documents(current_user, payload)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentResponse:
    """Get one document's metadata (must belong to current user)."""
    service = DocumentService(db)
    return service.get_document(current_user, document_id)


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    file: UploadFile = File(..., description="PDF file to upload"),
) -> DocumentResponse:
    """Upload a PDF; file is stored on disk, metadata in PostgreSQL, indexing queued."""
    service = DocumentService(db)
    return await service.upload_document(current_user, file, background_tasks)


@router.post("/{document_id}/reindex", response_model=DocumentResponse)
def reindex_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentResponse:
    """Rebuild embeddings for one document (retry after failure)."""
    service = DocumentService(db)
    return service.reindex_document(current_user, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a document (vectors + file + metadata). Only the owner can delete."""
    service = DocumentService(db)
    service.delete_document(current_user, document_id)
