"""
ChromaDB vector store for document chunks (Phase 4).
"""

from __future__ import annotations

import uuid
from functools import lru_cache
from typing import Any, Dict, List, TYPE_CHECKING

from app.core.config import get_settings
from app.services.text_chunker import TextChunk

if TYPE_CHECKING:
    import chromadb

settings = get_settings()

COLLECTION_NAME = "document_chunks"


def _ensure_sqlite() -> None:
    """ChromaDB needs sqlite3 >= 3.35; pysqlite3 helps on older Python builds."""
    try:
        __import__("pysqlite3")
        import sys

        sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
    except ImportError:
        pass


@lru_cache
def get_chroma_client() -> "chromadb.PersistentClient":
    """One persistent Chroma client per process (lazy import)."""
    _ensure_sqlite()
    import chromadb

    return chromadb.PersistentClient(path=settings.chroma_persist_dir)


class VectorStore:
    """Store and query chunk embeddings scoped by user_id."""

    def __init__(self) -> None:
        self.client = get_chroma_client()
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_document_chunks(
        self,
        document_id: uuid.UUID,
        user_id: uuid.UUID,
        original_filename: str,
        chunks: List[TextChunk],
        embeddings: List[List[float]],
    ) -> None:
        """Replace all vectors for a document with freshly embedded chunks."""
        self.delete_document(document_id)

        if not chunks:
            return

        ids = [f"{document_id}_{chunk.chunk_index}" for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas: List[Dict[str, Any]] = []
        for chunk in chunks:
            metadata: Dict[str, Any] = {
                "document_id": str(document_id),
                "user_id": str(user_id),
                "original_filename": original_filename,
                "chunk_index": chunk.chunk_index,
            }
            if chunk.page_number is not None:
                metadata["page_number"] = chunk.page_number
            metadatas.append(metadata)

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    def delete_document(self, document_id: uuid.UUID) -> None:
        """Remove all chunks belonging to one document."""
        self.collection.delete(where={"document_id": str(document_id)})

    def search(
        self,
        user_id: uuid.UUID,
        query_embedding: List[float],
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Semantic search over the current user's chunks.
        Returns dicts with document_id, original_filename, chunk_index, text, score.
        """
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"user_id": str(user_id)},
            include=["documents", "metadatas", "distances"],
        )

        hits: List[Dict[str, Any]] = []
        if not results["ids"] or not results["ids"][0]:
            return hits

        for doc_id, document, metadata, distance in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            # Chroma cosine distance: lower is more similar. Convert to a 0–1 score.
            score = max(0.0, 1.0 - float(distance))
            hit: Dict[str, Any] = {
                "id": doc_id,
                "document_id": metadata["document_id"],
                "original_filename": metadata["original_filename"],
                "chunk_index": int(metadata["chunk_index"]),
                "text": document,
                "score": score,
            }
            if "page_number" in metadata and metadata["page_number"] is not None:
                hit["page_number"] = int(metadata["page_number"])
            hits.append(hit)

        return hits
