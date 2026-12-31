"""SQLAlchemy engine + session factory.

Works with SQLite locally and with Neon/Postgres in the cloud: the only thing
that changes is DOCUSCAN_DATABASE_URL.
"""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.config import DATABASE_URL

# SQLite needs this flag because FastAPI hands connections between threads.
# Postgres must NOT receive it, so the option is built conditionally.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,  # drops dead connections - matters on hosted Postgres
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency: one session per request, always closed afterwards."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()