"""
OpenAI chat completion helpers (Phase 5 RAG).
"""

from __future__ import annotations

from typing import List

from openai import OpenAI

from app.core.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are an Enterprise Knowledge Assistant. Answer questions using ONLY the provided context from company PDF documents.

Rules:
- If the context does not contain enough information, say you don't know based on the available documents.
- Do not invent facts or policies not supported by the context.
- Be concise and professional.
- When relevant, mention which document the information likely comes from."""


class LLMService:
    """Generate answers with OpenAI chat completions."""

    def __init__(self) -> None:
        if not settings.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY is not configured. Add it to backend/.env for RAG chat."
            )
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_chat_model

    def generate_answer(self, question: str, context: str) -> str:
        """Answer a question grounded in retrieved document context."""
        user_prompt = f"""Context from company documents:
---
{context}
---

Question: {question}

Answer based only on the context above."""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=1024,
        )

        content = response.choices[0].message.content
        return content.strip() if content else "I could not generate an answer."
