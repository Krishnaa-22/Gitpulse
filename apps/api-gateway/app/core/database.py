from __future__ import annotations

from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import get_settings, ROOT

settings = get_settings()
database_url = settings.database_url
if database_url.startswith("sqlite:///./"):
    rel = database_url.removeprefix("sqlite:///./")
    database_url = f"sqlite:///{(ROOT / rel).as_posix()}"
connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
engine = create_engine(database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
