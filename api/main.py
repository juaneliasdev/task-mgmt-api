import logging
from typing import Annotated, Any

from fastapi import BackgroundTasks, Depends, FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from api.database import Base, engine, get_db
from api.exceptions import TaskError, TaskNotFoundError
from api.models import TaskDB
from api.repositories import SQLAlchemyTaskRepository
from api.schemas import TaskCreate, TaskResponse, TaskUpdate
from api.services import TaskManager

#
# DB
#
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Management API", version="1.0.0")


def get_task_mgr(db: Annotated[Session, Depends(get_db)]) -> TaskManager:
    """
    Build a `TaskManager` working on the request's database session.

    Args:
        `db` (`Session`): The session provided by `get_db`.

    Returns:
        `TaskManager`: A `TaskManager` backed by a `SQLAlchemyTaskRepository`.
    """
    return TaskManager(SQLAlchemyTaskRepository(db))


# `Annotated` alias for the dependency: FastAPI's recommended way to declare `Depends`.
TaskManagerDep = Annotated[TaskManager, Depends(get_task_mgr)]


#
# Logger
#
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def log_task_event(action: str, task_id: int) -> None:
    """
    Write an audit entry for a change to a task.

    Args:
        `action` (`str`): What happened to the task, e.g. `"created"`.
        `task_id` (`int`): The ID of the affected task.
    """
    # `%s` arguments instead of the course's f-strings: the Python logging docs format them only if the entry is written.
    logger.info("Task %s %s.", task_id, action)


#
# Exception handlers
#
# Handler registered per exception class, not per status code as in the course: the
# service raises domain exceptions, and only this layer knows their HTTP meaning.
@app.exception_handler(TaskError)
async def task_error_handler(request: Request, exc: TaskError) -> JSONResponse:
    """
    Turn a `TaskError` into a 400 response.

    Args:
        `request` (`Request`): The request that failed.
        `exc` (`TaskError`): The raised exception.

    Returns:
        `JSONResponse`: A 400 response.
    """
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)}
    )


@app.exception_handler(TaskNotFoundError)
async def task_not_found_handler(request: Request, exc: TaskNotFoundError) -> JSONResponse:
    """
    Turn a `TaskNotFoundError` into a 404 response.

    Args:
        `request` (`Request`): The request that failed.
        `exc` (`TaskNotFoundError`): The raised exception.

    Returns:
        `JSONResponse`: A 404 response whose `detail` names the missing ID.
    """
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)}
    )


# 400 instead of FastAPI's default 422, as the template's TODO requires.
@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Answer invalid request data with a 400 response.

    Args:
        `request` (`Request`): The request that failed.
        `exc` (`RequestValidationError`): The validation errors found by FastAPI.

    Returns:
        `JSONResponse`: A 400 response whose `detail` lists every validation error.
    """
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": jsonable_encoder(exc.errors())}
    )


#
# OpenAPI documentation
#
NOT_FOUND_RESPONSE: dict[int | str, dict[str, Any]] = {status.HTTP_404_NOT_FOUND: {"description": "Task not found."}}


# Documented override (FastAPI docs, Extending OpenAPI): `/docs` must show the 400 that
# `validation_error_handler` sends, not FastAPI's default 422.
def custom_openapi() -> dict[str, Any]:
    """
    Build the OpenAPI schema once, with each 422 response renamed to 400.

    Returns:
        `dict[str, Any]`: The cached OpenAPI schema.
    """
    # `str()`: the OpenAPI specification keys a Responses Object by status code as a string.
    unprocessable_content = str(status.HTTP_422_UNPROCESSABLE_CONTENT)
    bad_request = str(status.HTTP_400_BAD_REQUEST)

    if app.openapi_schema is None:
        schema = get_openapi(title=app.title, version=app.version, routes=app.routes)

        for path in schema["paths"].values():
            for operation in path.values():
                if unprocessable_content in operation["responses"]:
                    operation["responses"][bad_request] = operation["responses"].pop(unprocessable_content)

        app.openapi_schema = schema

    return app.openapi_schema


app.openapi = custom_openapi


# Note the `\f` in the endpoint docstrings, added because FastAPI shows an endpoint's docstring as its description
# in /docs. A `\f` cuts it there, so clients see only the summary line and the `Args`, `Returns`, and the rest of
# sections stay for code readers (FastAPI docs, Path Operation Advanced Configuration → Advanced description from
# docstring). Without it, /docs would show "`mgr` (`TaskManager`): Injected by [...]" to API clients.

#
# App `get` endpoints
#
@app.get("/tasks/", response_model=list[TaskResponse])
def get_all_tasks(mgr: TaskManagerDep) -> list[TaskDB]:
    """
    List every task.
    \f
    Args:
        `mgr` (`TaskManager`): Injected by `get_task_mgr`.

    Returns:
        `list[TaskDB]`: All the tasks, serialized as `TaskResponse` items.
    """
    return mgr.list_all()


# `/tasks/caducadas` tiene que declararse antes que `/tasks/{task_id}`. Si no, FastAPI intentaría interpretar `caducadas` como un ID.
# `list[...]` instead of the template's `List[...]`: `typing.List` is deprecated since Python 3.9 (PEP 585).
@app.get("/tasks/caducadas", response_model=list[TaskResponse])
def obtener_tareas_caducadas(mgr: TaskManagerDep) -> list[TaskDB]:
    """
    List the tasks whose deadline is before today.
    \f
    Args:
        `mgr` (`TaskManager`): Injected by `get_task_mgr`.

    Returns:
        `list[TaskDB]`: The expired tasks, serialized as `TaskResponse` items.
    """
    return mgr.list_expired()


@app.get("/tasks/{task_id}", response_model=TaskResponse, responses=NOT_FOUND_RESPONSE)
def obtener_tarea(task_id: int, mgr: TaskManagerDep) -> TaskDB:
    """
    Get a task by its `id`.
    \f
    Args:
        `task_id` (`int`): The task ID, taken from the URL.
        `mgr` (`TaskManager`): Injected by `get_task_mgr`.

    Returns:
        `TaskDB`: The matching task, serialized as `TaskResponse`.
    """
    return mgr.get(task_id)


@app.get("/")
def root() -> dict[str, str]:
    """Return the API's welcome message."""
    return {"message": "Task Management API"}


#
# App `post` endpoints
#
@app.post("/tasks/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def crear_tarea(task: TaskCreate, bg_tasks: BackgroundTasks, mgr: TaskManagerDep) -> TaskDB:
    """
    Create a task.
    \f
    Args:
        `task` (`TaskCreate`): The validated request body.
        `bg_tasks` (`BackgroundTasks`): Injected by FastAPI; runs work after the response is sent.
        `mgr` (`TaskManager`): Injected by `get_task_mgr`.

    Returns:
        `TaskDB`: The created task, serialized as `TaskResponse`.
    """
    created = mgr.create(task)
    bg_tasks.add_task(log_task_event, "created", created.id)

    return created


#
# App `put` endpoints
#
@app.put("/tasks/{task_id}/completar", response_model=TaskResponse, responses=NOT_FOUND_RESPONSE)
def marcar_completada(task_id: int, bg_tasks: BackgroundTasks, mgr: TaskManagerDep) -> TaskDB:
    """
    Mark a task as completed.
    \f
    Args:
        `task_id` (`int`): The ID taken from the URL.
        `bg_tasks` (`BackgroundTasks`): Injected by FastAPI; runs work after the response is sent.
        `mgr` (`TaskManager`): Injected by `get_task_mgr`.

    Returns:
        `TaskDB`: The completed task, serialized as `TaskResponse`.
    """
    task = mgr.complete(task_id)
    bg_tasks.add_task(log_task_event, "completed", task_id)

    return task


#
# App `patch` endpoints
#
@app.patch("/tasks/{task_id}", response_model=TaskResponse, responses=NOT_FOUND_RESPONSE)
def update_completada(task_id: int, data: TaskUpdate, bg_tasks: BackgroundTasks, mgr: TaskManagerDep) -> TaskDB:
    """
    Update a task status.
    \f
    Args:
        `task_id` (`int`): The ID taken from the URL.
        `data` (`TaskUpdate`): The validated request body.
        `bg_tasks` (`BackgroundTasks`): Injected by FastAPI; runs work after the response is sent.
        `mgr` (`TaskManager`): Injected by `get_task_mgr`.

    Returns:
        `TaskDB`: The updated task, serialized as `TaskResponse`.
    """
    task = mgr.update_completada(task_id, data)
    bg_tasks.add_task(log_task_event, "updated", task_id)

    return task


#
# App `delete` endpoints
#
@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND_RESPONSE)
def delete_task(task_id: int, bg_tasks: BackgroundTasks, mgr: TaskManagerDep) -> None:
    """
    Delete a task.
    \f
    Args:
        `task_id` (`int`): The ID taken from the URL.
        `bg_tasks` (`BackgroundTasks`): Injected by FastAPI; runs work after the response is sent.
        `mgr` (`TaskManager`): Injected by `get_task_mgr`.
    """
    mgr.delete(task_id)
    bg_tasks.add_task(log_task_event, "deleted", task_id)
