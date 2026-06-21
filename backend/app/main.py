"""
FastAPI application entry point.

Run locally:
  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import check_database_connection

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown hooks — verify DB on boot."""
    if check_database_connection():
        logger.info("Database connection OK at startup.")
    else:
        logger.warning(
            "Database not reachable at startup. "
            "Start PostgreSQL (docker compose up -d) and run alembic upgrade head."
        )
    yield


app = FastAPI(
    title="Enterprise Knowledge Assistant",
    description="RAG-powered internal knowledge API.",
    version="0.1.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Consistent JSON shape for HTTP errors."""
    code = "http_error"
    if exc.status_code == 401:
        code = "unauthorized"
    elif exc.status_code == 403:
        code = "forbidden"
    elif exc.status_code == 404:
        code = "not_found"
    elif exc.status_code == 413:
        code = "file_too_large"
    elif exc.status_code == 503:
        code = "service_unavailable"
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "code": code},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unexpected errors so clients always get JSON."""
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "code": "internal_error"},
    )


app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root() -> dict:
    """Root redirect hint for developers."""
    return {
        "message": "Enterprise Knowledge Assistant API",
        "docs": "/docs",
        "health": "/api/v1/health",
    }

