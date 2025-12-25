"""
Database session management and initialization.

This module provides:
- SQLAlchemy engine: Database connection engine
- Base: Declarative base for models (imported from models/research.py)
- SessionLocal: Session factory for creating database sessions
- get_db: FastAPI dependency for database sessions
- init_db: Database initialization function

All database configuration comes from environment variables (no hard-coded values).
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os

# Get database URL from environment variable, default to SQLite
# For production, use PostgreSQL/MySQL by setting DATABASE_URL in .env
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./research.db")

# Create SQLAlchemy engine
# This is the core database connection manager
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    echo=os.getenv("DB_ECHO", "False").lower() == "true"  # Set to "true" for SQL query logging
)

# Create session factory (SessionLocal)
# This is used to create individual database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base is imported from models/research.py to avoid circular imports
# All models inherit from this Base


def get_db():
    """
    Dependency function for FastAPI to get database session.
    Yields a database session and ensures it's closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Initialize database by creating all tables.
    
    This function creates all database tables defined in models/research.py.
    Should be called on application startup (via FastAPI startup event).
    
    Note: In production, consider using Alembic for migrations instead.
    """
    from app.models.research import Base
    Base.metadata.create_all(bind=engine)

