"""
User endpoints — read-only stubs in Phase 1.

Registration and login arrive in Phase 2 (JWT).
"""

import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.user import UserResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=List[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> List[UserResponse]:
    """List all users (requires authentication)."""
    service = UserService(db)
    return service.list_users()


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Fetch one user by ID."""
    service = UserService(db)
    return service.get_user(user_id)
