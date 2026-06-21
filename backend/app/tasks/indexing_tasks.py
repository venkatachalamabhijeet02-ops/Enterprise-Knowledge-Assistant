"""
Background tasks for document indexing (Phase 4).

Uses its own DB session because the request-scoped session is closed
after the HTTP response is sent.
"""

from __future__ import annotations

import uuid

from app.core.database import SessionLocal
from app.services.indexing_service import IndexingService


def run_document_indexing(document_id: uuid.UUID) -> None:
    """Index one document in a background worker."""
    db = SessionLocal()
    try:
        IndexingService(db).index_document(document_id)
    finally:
        db.close()
