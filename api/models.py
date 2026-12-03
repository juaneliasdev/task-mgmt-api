"""SQLAlchemy ORM models: how tasks are stored in the database."""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from api.database import Base


class TaskDB(Base):
    """Row of the `task` table."""

    __tablename__ = "task"

    # Typed `Mapped[...]` columns: preferred approach since SQLAlchemy 2.x (replaces `Column(...)`).
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    titulo: Mapped[str] = mapped_column(String(200))
    contenido: Mapped[str] = mapped_column(Text)
    deadline: Mapped[date] = mapped_column(Date, index=True)
    completada: Mapped[bool] = mapped_column(Boolean, default=False)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
