"""
Business logic for users.

Phase 1: read-only listing and lookup (for testing the stack).
Phase 2: register/login will use create + password hashing here.
"""

import uuid
from typing import List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.user_repository import UserRepository
from app.schemas.user import UserResponse


class UserService:
    """Coordinates user operations between API and repository."""

    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

    def get_user(self, user_id: uuid.UUID) -> UserResponse:
        user = self.repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return UserResponse.model_validate(user)

    def list_users(self) -> List[UserResponse]:
        users = self.repo.list_all()
        return [UserResponse.model_validate(u) for u in users]
