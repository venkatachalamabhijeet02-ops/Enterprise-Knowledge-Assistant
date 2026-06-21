from __future__ import annotations

"""
Authentication request/response schemas.
"""

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """JSON body for POST /auth/login."""

    email: EmailStr
    password: str = Field(min_length=1)


class Token(BaseModel):
    """JWT returned after successful login."""

    access_token: str
    token_type: str = "bearer"
