"""SQLAlchemy 2.0 database engine, pooling, and session factory.

Production: PostgreSQL 16+ via Psycopg 3 with configurable pool, pre-ping,
recycle, and optional SSL mode for Amazon RDS.
Testing/Fallback: SQLite with foreign-key enforcement & WAL mode.
"""

from collections.abc import Generator
from pathlib import Path
import logging

from sqlalchemy import MetaData, create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

logger = logging.getLogger(__name__)

# Consistent constraint naming convention for Alembic migrations
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def _ensure_sqlite_directory(database_url: str) -> None:
    if database_url.startswith("sqlite:///") and ":memory:" not in database_url:
        db_file = Path(database_url.replace("sqlite:///", "", 1))
        db_file.parent.mkdir(parents=True, exist_ok=True)


def _build_engine(database_url: str) -> Engine:
    _ensure_sqlite_directory(database_url)
    connect_args: dict = {}
    engine_kwargs: dict = {"pool_pre_ping": True, "future": True}

    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    else:
        engine_kwargs["pool_size"] = settings.db_pool_size
        engine_kwargs["max_overflow"] = settings.db_max_overflow
        engine_kwargs["pool_timeout"] = settings.db_pool_timeout
        engine_kwargs["pool_recycle"] = settings.db_pool_recycle
        if settings.db_ssl_mode:
            connect_args["sslmode"] = settings.db_ssl_mode

    eng = create_engine(database_url, connect_args=connect_args, **engine_kwargs)

    if database_url.startswith("sqlite"):

        @event.listens_for(eng, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record):  # noqa: ANN001
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=5000")
            cursor.close()

    return eng


engine = _build_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session with safe rollback."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_database_health() -> dict:
    """Verify database connectivity and pgvector availability."""
    status_info = {
        "connected": False,
        "dialect": "sqlite" if settings.is_sqlite else "postgresql",
        "pgvector": False,
        "pool_status": None,
    }
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            status_info["connected"] = True
            if conn.dialect.name == "postgresql":
                row = conn.execute(
                    text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
                ).first()
                status_info["pgvector"] = bool(row)
                if row:
                    status_info["pgvector_version"] = row[0]
        if hasattr(engine.pool, "status"):
            status_info["pool_status"] = engine.pool.status()
    except Exception as exc:
        logger.error("Database health check failed: %s", exc)
    return status_info
