"""Database engine, session dependency and the declarative base."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Parent of every SQLAlchemy table class (each module owns its own tables)."""


# One engine per process, created on first use.
@lru_cache
def get_engine() -> Engine:
    """Return the shared engine."""
    return create_engine(get_settings().database_url, pool_pre_ping=True)


# FastAPI dependency: one transaction per request, committed on success.
def get_session() -> Iterator[Session]:
    """Yield a session; commit when the request succeeds, roll back otherwise."""
    with sessionmaker(bind=get_engine(), expire_on_commit=False)() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
