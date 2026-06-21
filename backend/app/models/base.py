"""
SQLAlchemy declarative base.

All ORM models inherit from `Base` so Alembic can discover table metadata.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared metadata registry for all models."""

    pass
