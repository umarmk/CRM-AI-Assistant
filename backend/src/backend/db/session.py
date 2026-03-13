from __future__ import annotations

from pathlib import Path

from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, SQLModel, create_engine


# Create the parent folder for on-disk SQLite databases before opening connections.
def _ensure_sqlite_directory(database_url: str) -> None:
    parsed = make_url(database_url)
    if parsed.get_backend_name() != "sqlite" or not parsed.database:
        return
    if parsed.database == ":memory:":
        return
    Path(parsed.database).parent.mkdir(parents=True, exist_ok=True)


# Build the shared SQLModel engine and apply SQLite-specific connection settings.
def build_engine(database_url: str, *, echo: bool = False):
    _ensure_sqlite_directory(database_url)
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, echo=echo, connect_args=connect_args)


# Return a session factory that the API and workflow runner can reuse safely.
def build_session_factory(engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


# Materialize every declared SQLModel table on startup.
def init_db(engine) -> None:
    SQLModel.metadata.create_all(engine)
