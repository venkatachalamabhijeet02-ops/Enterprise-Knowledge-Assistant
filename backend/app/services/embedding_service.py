"""
OpenAI embedding helpers (Phase 4).
"""

from __future__ import annotations

from typing import List

from openai import OpenAI

from app.core.config import get_settings

settings = get_settings()

# OpenAI allows large batches; keep batches modest for reliability.
EMBED_BATCH_SIZE = 64


class EmbeddingService:
    """Create vector embeddings via the OpenAI API."""

    def __init__(self) -> None:
        if not settings.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is not configured. Add it to backend/.env for Phase 4."
            )
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_embedding_model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed many text chunks; returns vectors in the same order."""
        if not texts:
            return []

        vectors: List[List[float]] = []
        for start in range(0, len(texts), EMBED_BATCH_SIZE):
            batch = texts[start : start + EMBED_BATCH_SIZE]
            response = self.client.embeddings.create(
                model=self.model,
                input=batch,
            )
            vectors.extend(item.embedding for item in response.data)

        return vectors

    def embed_query(self, query: str) -> List[float]:
        """Embed a single search query."""
        return self.embed_texts([query])[0]
