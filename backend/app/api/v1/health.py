"""
Health check endpoints for monitoring and the React home page.
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.core.database import check_database_connection

router = APIRouter(prefix="/health", tags=["health"])


class HealthResponse(BaseModel):
    status: str
    service: str


class DbHealthResponse(BaseModel):
    status: str
    database: str


@router.get("", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Basic liveness — API is running."""
    return HealthResponse(
        status="ok",
        service="enterprise-knowledge-assistant",
    )


@router.get("/db", response_model=DbHealthResponse)
def database_health_check() -> DbHealthResponse:
    """Verify PostgreSQL connectivity."""
    if not check_database_connection():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        )
    return DbHealthResponse(status="ok", database="connected")
