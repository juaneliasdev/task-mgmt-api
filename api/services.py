"""Business logic: `TaskManager`, which applies the task rules on top of a `TaskRepository`."""

from datetime import date

from api.exceptions import TaskNotFoundError
from api.models import TaskDB
from api.repositories import TaskRepository
from api.schemas import TaskCreate, TaskUpdate


class TaskManager:
    """Applies the business rules for tasks on top of any `TaskRepository`."""

    _repository: TaskRepository

    def __init__(self, repository: TaskRepository) -> None:
        """
        Class constructor.

        Args:
            `repository` (`TaskRepository`): Where tasks are stored.
        """
        self._repository = repository

    def complete(self, task_id: int) -> TaskDB:
        """
        Mark a task as completed. Completing an already completed task changes nothing.

        Args:
            `task_id` (`int`): The ID of the task.

        Returns:
            `TaskDB`: The completed task.

        Raises:
            `TaskNotFoundError`: If no task has the given ID.
        """
        task = self.get(task_id)

        if not task.completada:
            task.completada = True
            task = self._repository.save(task)

        return task

    def create(self, data: TaskCreate) -> TaskDB:
        """
        Store a new task built from the validated request body.

        Args:
            `data` (`TaskCreate`): The validated request body.

        Returns:
            `TaskDB`: The stored task, with its generated fields filled in.
        """
        task = TaskDB(titulo=data.titulo, contenido=data.contenido, deadline=data.deadline)

        return self._repository.add(task)

    def delete(self, task_id: int) -> None:
        """
        Remove a task.

        Args:
            `task_id` (`int`): The ID of the task.

        Raises:
            `TaskNotFoundError`: If no task has the given ID.
        """
        self._repository.delete(self.get(task_id))

    def get(self, task_id: int) -> TaskDB:
        """
        Return the task with the given ID.

        Args:
            `task_id` (`int`): The ID of the task.

        Returns:
            `TaskDB`: The matching task.

        Raises:
            `TaskNotFoundError`: If no task has the given ID.
        """
        task = self._repository.get(task_id)

        if task is None:
            raise TaskNotFoundError(task_id)

        return task

    def list_all(self) -> list[TaskDB]:
        """
        Return every task.

        Returns:
            `list[TaskDB]`: All the tasks; an empty list if there are none.
        """
        return self._repository.list_all()

    def list_expired(self) -> list[TaskDB]:
        """
        Return the tasks whose deadline is before today.

        Returns:
            `list[TaskDB]`: The expired tasks; an empty list if there are none.
        """
        return self._repository.list_expired(date.today())

    def update_completada(self, task_id: int, data: TaskUpdate) -> TaskDB:
        """
        Set a task's `completada` status to the value in the request body.

        Args:
            `task_id` (`int`): The ID of the task.
            `data` (`TaskUpdate`): The validated request body.

        Returns:
            `TaskDB`: The updated task.

        Raises:
            `TaskNotFoundError`: If no task has the given ID.
        """
        task = self.get(task_id)
        task.completada = data.completada

        return self._repository.save(task)
