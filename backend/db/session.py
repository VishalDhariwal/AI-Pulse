"""
Database session management using SQLAlchemy 2.0.
"""

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from backend.app.config import settings

# Configure engine with robust pooling parameters for serverless environments like Neon
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,      # Automatically verify connection health before using
    pool_size=10,            # Maintain a pool of up to 10 persistent connections
    max_overflow=20,         # Allow up to 20 temporary connections beyond pool_size
    pool_recycle=1800        # Recycle connections after 30 minutes to prevent timeouts
)

# Local session factory
SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency fixture that provides a local database session.
    Ensures the session is closed after the request is finished.

    Yields:
        Session: SQLAlchemy database session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
