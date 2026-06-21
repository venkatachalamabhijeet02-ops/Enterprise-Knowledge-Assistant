from __future__ import annotations

"""
Pydantic schemas for API request/response validation.

ORM models (SQLAlchemy) map to DB tables; schemas map to JSON over HTTP.
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Payload for creating a user (Phase 2 register endpoint)."""

    email: EmailStr
    password: str = Field(min_length=8, description="Plain password; hashed before storage.")
    full_name: Optional[str] = None


class UserResponse(BaseModel):
    """Safe user data returned to clients (no password)."""

    id: uuid.UUID
    email: EmailStr
    full_name: Optional[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
