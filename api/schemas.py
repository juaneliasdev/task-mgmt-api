"""Pydantic schemas: the shape of data the API receives and returns."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    """Body of a request that creates a task."""

    # `model_config` holds options that apply to the whole model, not to a single field.
    # `ConfigDict` is Pydantic v2's typed dictionary for those options; it replaces v1's inner
    # `class Config:`. `str_strip_whitespace=True` trims leading and trailing spaces from every
    # `str` field before `min_length`/`max_length` are checked. E.g.: `"  Demo  "` is stored as
    # `"Demo"`, and a blank `"   "` becomes `""` and is rejected by `min_length=1`.
    model_config = ConfigDict(str_strip_whitespace=True)

    titulo: str = Field(min_length=1, max_length=200, description="Título de la tarea")
    contenido: str = Field(min_length=1, description="Contenido de la tarea")
    deadline: date = Field(description="Fecha de vencimiento")


class TaskUpdate(BaseModel):
    """Body of a request that changes a task's completion state."""

    completada: bool = Field(description="Estado de completado")


class TaskResponse(BaseModel):
    """Task as returned by the API."""

    # `from_attributes=True` lets Pydantic build this model from an object's attributes (a `TaskDB`
    # row), not only from a `dict` (Pydantic docs, Models → Arbitrary class instances).
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    contenido: str
    deadline: date
    completada: bool
    fecha_creacion: datetime
