"""Инициализация БД: таблицы + стартовые ноты."""
import json
from pathlib import Path

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Note

DATA_FILE = Path(__file__).resolve().parent / "data" / "notes.json"

DEFAULT_NOTES = [
    {"name": "Бергамот", "family": "цитрусовые", "description": "Свежий прозрачный цитрус, топовая нота", "intensity": 4},
    {"name": "Лаванда", "family": "ароматические", "description": "Травяной флёр-ароматик", "intensity": 5},
    {"name": "Жасмин", "family": "цветочные", "description": "Интенсивный белоцветочный аккорд", "intensity": 8},
    {"name": "Сандал", "family": "древесные", "description": "Кремовая древесная база", "intensity": 6},
    {"name": "Ваниль", "family": "сладкие", "description": "Тёплая сладкая база", "intensity": 7},
    {"name": "Мускус", "family": "мускусные", "description": "Чистый мягкий мускус, фиксатор", "intensity": 3},
]


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        if db.scalar(select(Note.id)) is not None:
            return  # БД уже заполнена

        notes = None
        if DATA_FILE.exists():
            try:
                notes = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                notes = None
        if not notes:
            notes = DEFAULT_NOTES

        for n in notes:
            db.add(Note(
                name=n["name"],
                family=n.get("family", ""),
                description=n.get("description", ""),
                intensity=n.get("intensity", 5),
            ))
        db.commit()
