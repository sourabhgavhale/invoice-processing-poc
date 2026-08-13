"""
Async database connection utilities for the POC using SQLAlchemy 2.0 and aiosqlite.

Provides:
- Async engine creation
- AsyncSession factory
- Declarative Base for models
- init_db() to create tables (for POC with SQLite)
- get_db dependency for FastAPI routes

Notes:
- Uses async/await exclusively
- For production with HANA switch engine configuration accordingly
- All repository DB access should use the get_db dependency
"""

from __future__ import annotations

import asyncio
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from loguru import logger

from backend.config import get_settings

settings = get_settings()

# Declarative Base for ORM models (repositories may use plain SQLAlchemy Core or ORM)
Base = declarative_base()

# Async engine and sessionmaker (SQLAlchemy 2.0 style)
_engine: AsyncEngine | None = None
_async_session_factory: sessionmaker | None = None


def get_engine() -> AsyncEngine:
    """
    Lazily create and return the AsyncEngine.
    """
    global _engine, _async_session_factory
    if _engine is None:
        logger.info("Creating async engine for DATABASE_URL=%s", settings.DATABASE_URL)
        _engine = create_async_engine(settings.DATABASE_URL, echo=False, future=True)
        _async_session_factory = sessionmaker(
            bind=_engine, class_=AsyncSession, expire_on_commit=False
        )
    return _engine


def get_session_factory() -> sessionmaker:
    """
    Return the configured async session factory.
    """
    global _async_session_factory
    if _async_session_factory is None:
        get_engine()
    assert _async_session_factory is not None
    return _async_session_factory


async def init_db() -> None:
    """
    Initialize database (create tables) for POC.

    For SQLite POC this will create tables locally. In production, migrations or
    HANA deployment should be used instead.
    """
    engine = get_engine()
    async with engine.begin() as conn:
        logger.info("Creating database tables (if not exist)")
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialization complete")


async def dispose_engine() -> None:
    """
    Dispose the async engine on shutdown.
    """
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None


# FastAPI dependency
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Provide a transactional scope around a series of operations.

    Usage:
        async def endpoint(db: AsyncSession = Depends(get_db)):
            ...
    """
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            # Do not commit automatically here; repositories should control transactions.
        except Exception:
            await session.rollback()
            raise