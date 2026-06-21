"""
Orchestrate PDF indexing: extract → chunk → embed → ChromaDB (Phase 4).
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import List

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.document import Document
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import DocumentSearchHit
from app.services.embedding_service import EmbeddingService
from app.services.pdf_extractor import extract_text_from_pdf
from app.services.text_chunker import chunk_pages

logger = logging.getLogger(__name__)
settings = get_settings()

INDEX_PENDING = "pending"
INDEX_PROCESSING = "processing"
INDEX_INDEXED = "indexed"
INDEX_FAILED = "failed"


class IndexingService:
    """Build searchable vector indexes for uploaded PDFs."""

    def __init__(self, db: Session) -> None:
        self.repo = DocumentRepository(db)
        self.upload_root = Path(settings.upload_dir)
        self._vector_store = None

    def _get_vector_store(self):
        from app.services.vector_store import VectorStore

        if self._vector_store is None:
            self._vector_store = VectorStore()
        return self._vector_store

    def index_document(self, document_id: uuid.UUID) -> None:
        """Full indexing pipeline for one document."""
        document = self.repo.get_by_id(document_id)
        if document is None:
            logger.warning("index_document: document %s not found", document_id)
            return

        self.repo.update_index_status(document_id, INDEX_PROCESSING)

        try:
            file_path = (self.upload_root / document.file_path).resolve()
            if not file_path.exists():
                raise FileNotFoundError("PDF file missing on disk")

            pages = extract_text_from_pdf(file_path)
            if not pages:
                raise ValueError("No extractable text found in PDF (may be scanned images)")

            page_tuples = [(page.page_number, page.text) for page in pages]
            chunks = chunk_pages(page_tuples)
            if not chunks:
                raise ValueError("No text chunks produced from PDF")

            embedder = EmbeddingService()
            embeddings = embedder.embed_texts([chunk.text for chunk in chunks])

            self._get_vector_store().upsert_document_chunks(
                document_id=document.id,
                user_id=document.user_id,
                original_filename=document.original_filename,
                chunks=chunks,
                embeddings=embeddings,
            )

            self.repo.update_index_status(
                document_id,
                INDEX_INDEXED,
                chunk_count=len(chunks),
                index_error=None,
            )
            logger.info(
                "Indexed document %s with %s chunks",
                document_id,
                len(chunks),
            )
        except Exception as exc:
            logger.exception("Failed to index document %s", document_id)
            self.repo.update_index_status(
                document_id,
                INDEX_FAILED,
                index_error=str(exc),
            )

    def reindex_document(self, document: Document) -> None:
        """Delete old vectors and rebuild the index."""
        self._get_vector_store().delete_document(document.id)
        self.repo.update_index_status(
            document.id,
            INDEX_PENDING,
            chunk_count=0,
            index_error=None,
        )
        self.index_document(document.id)

    def search_documents(
        self,
        user_id: uuid.UUID,
        query: str,
        top_k: int = 5,
    ) -> List[DocumentSearchHit]:
        """Semantic search over indexed chunks for one user."""
        embedder = EmbeddingService()
        query_vector = embedder.embed_query(query)
        raw_hits = self._get_vector_store().search(
            user_id=user_id,
            query_embedding=query_vector,
            top_k=top_k,
        )

        hits: List[DocumentSearchHit] = []
        for hit in raw_hits:
            hits.append(
                DocumentSearchHit(
                    document_id=uuid.UUID(hit["document_id"]),
                    original_filename=hit["original_filename"],
                    chunk_index=hit["chunk_index"],
                    text=hit["text"],
                    score=hit["score"],
                    page_number=hit.get("page_number"),
                )
            )
        return hits

    def delete_document_vectors(self, document_id: uuid.UUID) -> None:
        """Remove vectors when a document is deleted."""
        self._get_vector_store().delete_document(document_id)
