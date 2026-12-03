"""Database infrastructure: SQLite engine, session factory and declarative base."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = "sqlite:///./tasks.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


# Preferred approach since SQLAlchemy 2.x (replaces `declarative_base()`).
class Base(DeclarativeBase):
    """Parent class of every ORM model; `Base.metadata` holds their table definitions."""


# FastAPI's recommended pattern: the session is closed even if the endpoint raises
def get_db() -> Generator[Session]:
    """Yield one database session per request and close it afterwards."""
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
