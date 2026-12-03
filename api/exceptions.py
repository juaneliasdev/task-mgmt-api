"""Domain exceptions, independent of HTTP; `main.py` maps them to status codes."""


class TaskError(Exception):
    """Base class for every domain error raised by `TaskManager`."""


class TaskNotFoundError(TaskError):
    """
    Raised when no task has the requested ID.

    Attributes:
        `task_id` (`int`): The ID that was not found.
    """

    task_id: int

    def __init__(self, task_id: int) -> None:
        """
        Class constructor.

        Args:
            `task_id` (`int`): The ID that was not found.
        """
        super().__init__(f"Task {task_id} not found.")
        self.task_id = task_id
