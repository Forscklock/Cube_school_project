"""ORM-модели."""
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    family: Mapped[str] = mapped_column(String(64), default="")      # семья: цветочные, древесные...
    description: Mapped[str] = mapped_column(Text, default="")
    intensity: Mapped[int] = mapped_column(default=5)                 # 1..10
