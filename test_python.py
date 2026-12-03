"""Test script for the task API: sends real HTTP requests with `requests` and checks each response."""

import sys
from datetime import date, timedelta
from http import HTTPStatus
from typing import Any

import requests

#
# Constants
#
BASE_URL = "http://localhost:8000"
TASKS_URL = f"{BASE_URL}/tasks"
TIMEOUT = 5  # The `requests` docs recommend a timeout on every request: without one, a hung server blocks the script forever.
GREEN_COLOUR = "\033[32m"
RED_COLOUR = "\033[31m"
RESET_COLOUR = "\033[0m"


#
# Helpers
#
def check_status(response: requests.Response, expected: HTTPStatus) -> None:
    """
    Fail if a response's status code is not the expected one.

    Args:
        `response` (`requests.Response`): The response to check.
        `expected` (`HTTPStatus`): The status code the API should have sent.

    Raises:
        `AssertionError`: If the codes differ; its message includes the response body.
    """
    assert response.status_code == expected, (
        f"{response.request.method} {response.url}: expected {expected}, "
        f"got {response.status_code} ({response.text})."
    )


def create_sample_task(deadline: date) -> dict[str, Any]:
    """
    Create a task through the API for a test to work on.

    Args:
        `deadline` (`date`): The task's deadline.

    Returns:
        `dict[str, Any]`: The created task, as the API returned it.
    """
    body = {
        "titulo": "Sample task",
        "contenido": "Created by `test_python.py`",
        "deadline": deadline.isoformat()
    }
    response = requests.post(f"{TASKS_URL}/", json=body, timeout=TIMEOUT)
    check_status(response, HTTPStatus.CREATED)

    return response.json()


# Created and deleted rather than a made-up number such as 999:
# `tasks.db` keeps data between runs, so any fixed ID might exist.
def get_missing_task_id() -> int:
    """
    Return the ID of a task that does not exist.

    Returns:
        `int`: The ID of a task created and deleted just now.
    """
    sample_task = create_sample_task(date.today())
    url = f"{TASKS_URL}/{sample_task['id']}"
    response = requests.delete(url, timeout=TIMEOUT)
    check_status(response, HTTPStatus.NO_CONTENT)

    return sample_task["id"]


#
# Tests
#
def test_complete_twice() -> None:
    """Check that repeating `PUT /tasks/{task_id}/completar` gives the same result, as `PUT` is idempotent."""
    sample_task = create_sample_task(date.today())
    url = f"{TASKS_URL}/{sample_task['id']}/completar"
    response1 = requests.put(url, timeout=TIMEOUT)
    response2 = requests.put(url, timeout=TIMEOUT)
    check_status(response2, HTTPStatus.OK)
    assert response2.json() == response1.json(), "Repeating the `PUT` changed the result."


def test_crear_tarea() -> None:
    """Check that `POST /tasks/` answers 201 and stores the task with clean data."""
    deadline = date.today() + timedelta(days=7)
    body = {
        "titulo": "  Buy bread  ",
        "contenido": "Wholemeal",
        "deadline": deadline.isoformat()
    }
    response = requests.post(f"{TASKS_URL}/", json=body, timeout=TIMEOUT)
    check_status(response, HTTPStatus.CREATED)
    task = response.json()
    assert isinstance(task["id"], int), "The created task has no integer `id`."
    assert task["titulo"] == "Buy bread", "The title's surrounding whitespace was not stripped."
    assert task["deadline"] == deadline.isoformat(), "The deadline differs from the one sent."
    assert task["completada"] is False, "A new task should not be completed."


def test_datos_incorrectos() -> None:
    """Check that invalid request data is answered with 400 and an explanation in `detail`."""
    today = date.today().isoformat()
    invalid_bodies = [
        {
            "contenido": "Missing title",
            "deadline": today
        },
        {
            "titulo": "   ",
            "contenido": "Blank title",
            "deadline": today
        },
        {
            "titulo": "Badly written date",
            "contenido": "Not ISO 8601",
            "deadline": "31/12/2026"
        }
    ]
    responses = [requests.post(f"{TASKS_URL}/", json=body, timeout=TIMEOUT) for body in invalid_bodies]
    sample_task = create_sample_task(date.today())
    responses.append(requests.patch(f"{TASKS_URL}/{sample_task['id']}", json={}, timeout=TIMEOUT))
    responses.append(requests.get(f"{TASKS_URL}/abc", timeout=TIMEOUT))

    for response in responses:
        check_status(response, HTTPStatus.BAD_REQUEST)
        assert response.json()["detail"], "The 400 response does not explain the error."


def test_delete_task() -> None:
    """Check that `DELETE /tasks/{task_id}` answers 204 with no body, and that the task is gone."""
    sample_task = create_sample_task(date.today())
    url = f"{TASKS_URL}/{sample_task['id']}"
    response = requests.delete(url, timeout=TIMEOUT)
    check_status(response, HTTPStatus.NO_CONTENT)
    assert response.text == "", "A 204 response must have no body."
    response = requests.get(url, timeout=TIMEOUT)
    check_status(response, HTTPStatus.NOT_FOUND)


def test_get_all_tasks() -> None:
    """Check that `GET /tasks/` answers 200 and includes a newly created task."""
    sample_task = create_sample_task(date.today() + timedelta(days=1))
    response = requests.get(f"{TASKS_URL}/", timeout=TIMEOUT)
    check_status(response, HTTPStatus.OK)
    assert sample_task in response.json(), "The created task is missing from the list."


def test_marcar_completada() -> None:
    """Check that `PUT /tasks/{task_id}/completar` marks the task as completed."""
    sample_task = create_sample_task(date.today())
    url = f"{TASKS_URL}/{sample_task['id']}/completar"
    response = requests.put(url, timeout=TIMEOUT)
    check_status(response, HTTPStatus.OK)
    assert response.json()["completada"] is True, "The task was not completed."


def test_missing_task() -> None:
    """Check that every endpoint working on a single task answers 404 for a missing ID."""
    url = f"{TASKS_URL}/{get_missing_task_id()}"
    responses = [
        requests.get(url, timeout=TIMEOUT),
        requests.put(f"{url}/completar", timeout=TIMEOUT),
        requests.patch(url, json={"completada": True}, timeout=TIMEOUT),
        requests.delete(url, timeout=TIMEOUT)
    ]

    for response in responses:
        check_status(response, HTTPStatus.NOT_FOUND)


def test_obtener_tarea() -> None:
    """Check that `GET /tasks/{task_id}` returns the stored task."""
    sample_task = create_sample_task(date.today() + timedelta(days=1))
    url = f"{TASKS_URL}/{sample_task['id']}"
    response = requests.get(url, timeout=TIMEOUT)
    check_status(response, HTTPStatus.OK)
    assert response.json() == sample_task, "The retrieved task differs from the created one."


def test_obtener_tareas_caducadas() -> None:
    """Check that `GET /tasks/caducadas` includes past deadlines and excludes today's."""
    expired = create_sample_task(date.today() - timedelta(days=1))
    due_today = create_sample_task(date.today())
    response = requests.get(f"{TASKS_URL}/caducadas", timeout=TIMEOUT)
    check_status(response, HTTPStatus.OK)
    ids = [task["id"] for task in response.json()]
    assert expired["id"] in ids, "A task due yesterday should be expired."
    assert due_today["id"] not in ids, "A task due today is not expired yet."


def test_root() -> None:
    """Check that `GET /` answers 200 with the welcome message."""
    response = requests.get(f"{BASE_URL}/", timeout=TIMEOUT)
    check_status(response, HTTPStatus.OK)
    assert response.json() == {"message": "Task Management API"}, "Unexpected welcome message."


def test_update_completada() -> None:
    """Check that `PATCH /tasks/{task_id}` sets `completada` both ways."""
    sample_task = create_sample_task(date.today())
    url = f"{TASKS_URL}/{sample_task['id']}"

    for value in (True, False):
        response = requests.patch(url, json={"completada": value}, timeout=TIMEOUT)
        check_status(response, HTTPStatus.OK)
        assert response.json()["completada"] is value, f"`completada` should be {value}."


if __name__ == "__main__":
    print("Ejecutando tests...\n")

    tests = [
        test_complete_twice,
        test_crear_tarea,
        test_datos_incorrectos,
        test_delete_task,
        test_get_all_tasks,
        test_marcar_completada,
        test_missing_task,
        test_obtener_tarea,
        test_obtener_tareas_caducadas,
        test_root,
        test_update_completada
    ]

    passed = 0

    for test in tests:
        try:
            test()
            passed += 1
            print(f"{GREEN_COLOUR}OK{RESET_COLOUR}\t{test.__name__}")
        except AssertionError as error:
            print(f"{RED_COLOUR}FAIL{RESET_COLOUR}\t{test.__name__}: {error}")
        except requests.ConnectionError:
            print(f"{RED_COLOUR}FAIL{RESET_COLOUR}\t{test.__name__}: could not connect to {BASE_URL}. Is the API running?")

    print("\nTests completados.")
    print(f"{passed}/{len(tests)} tests superados.")
    sys.exit(0 if passed == len(tests) else 1)
