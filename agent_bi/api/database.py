"""
Shared database engine and session factory.
Extracted to avoid circular imports between main.py and background jobs.
"""
import os
from sqlmodel import Session, create_engine, SQLModel

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./agent_bi.db")
engine = create_engine(DATABASE_URL, echo=False)


def get_session():
    """FastAPI dependency for DB sessions."""
    with Session(engine) as session:
        yield session


def init_db():
    """Create all tables on startup."""
    SQLModel.metadata.create_all(engine)
