"""Data-access layer: an abstract `TaskDB` repository and its SQLAlchemy implementation."""

from abc import ABC, abstractmethod
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.models import TaskDB


class TaskRepository(ABC):
    """Contract for storing and retrieving `TaskDB` instances, independent of the storage technology."""

    @abstractmethod
    def add(self, task: TaskDB) -> TaskDB:
        """
        Store a new task and return it with its generated fields (`id`, defaults) filled in.

        Args:
            `task` (`TaskDB`): The object to insert into the database.

        Returns:
            `TaskDB`: The inserted record.
        """

    @abstractmethod
    def delete(self, task: TaskDB) -> None:
        """
        Remove a task.

        Args:
            `task` (`TaskDB`): A record previously obtained from this repository.
        """

    @abstractmethod
    def get(self, task_id: int) -> TaskDB | None:
        """
        Return the task with the given ID.

        Args:
            `task_id` (`int`): The ID of the task to retrieve.

        Returns:
            `TaskDB | None`: The matching record, or `None` if it doesn't exist.
        """

    @abstractmethod
    def list_all(self) -> list[TaskDB]:
        """
        Return every task, ordered by `id`.

        Returns:
            `list[TaskDB]`: All the stored records; an empty list if there are none.
        """

    @abstractmethod
    def list_expired(self, today: date) -> list[TaskDB]:
        """
        Return the tasks whose deadline is before `today`, ordered by deadline.

        Args:
            `today` (`date`): The reference date; tasks due on this date are not expired yet.

        Returns:
            `list[TaskDB]`: The expired records; an empty list if there are none.
        """

    @abstractmethod
    def save(self, task: TaskDB) -> TaskDB:
        """
        Persist the changes made to an existing task and return it.

        Args:
            `task` (`TaskDB`): A record previously obtained from this repository, already modified.

        Returns:
            `TaskDB`: The updated record, reloaded from the database.
        """


class SQLAlchemyTaskRepository(TaskRepository):
    """`TaskRepository` backed by a SQLAlchemy session (SQLite in this app)."""

    _session: Session

    def __init__(self, session: Session) -> None:
        """
        Class constructor.

        Args:
            `session` (`Session`): The SQLAlchemy session used for every operation.
        """
        self._session = session  # Leading underscore: internal, not part of the public interface.

    def add(self, task: TaskDB) -> TaskDB:
        self._session.add(task)
        self._session.commit()
        self._session.refresh(task)

        return task

    def delete(self, task: TaskDB) -> None:
        self._session.delete(task)
        self._session.commit()

    def get(self, task_id: int) -> TaskDB | None:
        return self._session.get(TaskDB, task_id)

    # 2.x-style queries: `select()` + `Session.scalars()` (replaces the legacy `Session.query()`).
    def list_all(self) -> list[TaskDB]:
        return list(self._session.scalars(select(TaskDB).order_by(TaskDB.id)))

    def list_expired(self, today: date) -> list[TaskDB]:
        stmt = select(TaskDB).where(TaskDB.deadline < today).order_by(TaskDB.deadline)

        return list(self._session.scalars(stmt))

    def save(self, task: TaskDB) -> TaskDB:
        self._session.commit()  # No `add()` needed: the session already tracks the changed attributes.
        self._session.refresh(task)

        return task
