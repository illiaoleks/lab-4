"""SQLAlchemy engine, session, base. PRAGMA для SQLite."""

from __future__ import annotations

from typing import Iterator

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


_settings = get_settings()
_engine = create_engine(
    _settings.database_url,
    echo=_settings.sql_echo,
    future=True,
    pool_pre_ping=True,
    connect_args=(
        {"check_same_thread": False}
        if _settings.database_url.startswith("sqlite")
        else {}
    ),
)


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, _record):  # type: ignore[no-untyped-def]
    """Вмикає FK CASCADE у SQLite (за замовчуванням вимкнено)."""
    try:
        if dbapi_connection.__class__.__module__.startswith("sqlite3"):
            cur = dbapi_connection.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()
    except Exception:
        pass


SessionLocal = sessionmaker(
    bind=_engine, autoflush=False, autocommit=False, future=True
)


def get_engine() -> Engine:
    return _engine


def get_session() -> Iterator[Session]:
    """FastAPI dependency — створює сесію на запит."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    """Створює всі таблиці, якщо їх ще нема."""
    from .. import models_db  # noqa: F401

    Base.metadata.create_all(bind=_engine)


def ping_db(timeout_seconds: float = 1.0) -> bool:
    """Швидка перевірка з'єднання — для health-check."""
    try:
        with _engine.connect() as conn:
            conn.execution_options(timeout=timeout_seconds)
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
