"""Подключение к локальной SQLite базе для деплоя без PostgreSQL add-on."""
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Храним SQLite рядом с приложением. DATABASE_URL не используем:
# SnapDeploy может автоматически трактовать эту переменную как требование PostgreSQL.
DB_PATH = Path(__file__).resolve().parent.parent / "aroma.db"
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: открывает сессию и гарантированно закрывает её."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
