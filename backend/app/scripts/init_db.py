"""Initialize database schema (fallback when not using Alembic CLI)."""

from app.core.database import Base, engine
import app.models  # noqa: F401


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    print("Database tables verified/created successfully.")


if __name__ == "__main__":
    init_db()
