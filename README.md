# Task Management API

[Español](#español) · [English](#english)

---

## Español

API REST para gestionar una lista de tareas, desarrollada con FastAPI. Las tareas se guardan mediante SQLAlchemy en una base de datos SQLite (`tasks.db`), que se crea automáticamente al arrancar la API por primera vez. La documentación interactiva se encuentra en `http://localhost:8000/docs`. 

### Puesta en marcha[^1]

Requiere [uv](https://docs.astral.sh/uv/) y [Python](https://www.python.org/downloads/) 3.14 o superior. Una vez instalados, desde esta carpeta:

```powershell
uv sync                                   # Instala las dependencias.
uv run uvicorn api.main:app --reload      # Arranca la API en http://localhost:8000.
```

### *Endpoints*

| Método | Ruta | Descripción | Éxito | Errores |
|---|---|---|---|---|
| `GET` | `/` | Mensaje de bienvenida. | `200` | — |
| `POST` | `/tasks/` | Crea una tarea. | `201` | `400` |
| `GET` | `/tasks/` | Lista todas las tareas. | `200` | — |
| `GET` | `/tasks/caducadas` | Lista las tareas cuyo *deadline* es anterior a hoy. | `200` | — |
| `GET` | `/tasks/{task_id}` | Obtiene una tarea por su ID. | `200` | `400`, `404` |
| `PUT` | `/tasks/{task_id}/completar` | Marca una tarea como completada. Repetir la petición no cambia el resultado. | `200` | `400`, `404` |
| `PATCH` | `/tasks/{task_id}` | Cambia el estado `completada` (`true` o `false`). | `200` | `400`, `404` |
| `DELETE` | `/tasks/{task_id}` | Elimina una tarea. La respuesta no tiene cuerpo. | `204` | `400`, `404` |

#### Cuerpo de `POST /tasks/`

```json
{
  "titulo": "Comprar pan",
  "contenido": "Integral",
  "deadline": "2026-12-31"
}
```

- `titulo` (hasta 200 caracteres) y `contenido` no pueden quedar vacíos.
- Los espacios al principio y al final se eliminan.
- `deadline` sigue el formato `AAAA-MM-DD`.

#### Cuerpo de `PATCH /tasks/{task_id}`

```json
{"completada": true}
```

### Errores

Todas las respuestas de error tienen un campo `detail` que explica el problema.

- **`400`:** datos de entrada no válidos (falta un campo, un título en blanco, una fecha mal escrita, un ID que no es un número…). FastAPI responde por defecto con `422`. Esta API responde con `400`, y `/docs` también muestra `400` en lugar de `422`, gracias a la función `custom_openapi` de [api/main.py](api/main.py).
- **`404`:** no existe ninguna tarea con el ID indicado.

### Funcionalidades adicionales

- **Tareas en segundo plano:** cada creación, modificación o eliminación de una tarea se registra en el *log* después de enviar la respuesta (`BackgroundTasks`).
- **Control de errores:** excepciones de dominio propias, transformadas en respuestas HTTP por manejadores registrados en la aplicación.

### Estructura

| Archivo | Contenido |
|---|---|
| [api/main.py](api/main.py) | Aplicación FastAPI: *endpoints*, dependencias y manejadores de errores. |
| [api/services.py](api/services.py) | `TaskManager`: la lógica de negocio. |
| [api/repositories.py](api/repositories.py) | `TaskRepository` (abstracta) y su implementación con SQLAlchemy. |
| [api/models.py](api/models.py) | Modelo de la tabla `task`. |
| [api/schemas.py](api/schemas.py) | Modelos Pydantic de entrada y salida. |
| [api/exceptions.py](api/exceptions.py) | Excepciones de dominio. |
| [api/database.py](api/database.py) | Conexión a SQLite y sesiones. |
| [test_python.py](test_python.py) | *Script* de pruebas con `requests`. |

### Pruebas

Con la API en marcha, desde una segunda terminal:

```powershell
uv run python test_python.py
```

El *script* envía peticiones reales a `http://localhost:8000` y comprueba el código de estado y el cuerpo de cada respuesta, casos de error incluidos.

---

## English

A REST API for managing a task list, built with FastAPI. Tasks are stored through SQLAlchemy in a SQLite database (`tasks.db`), which is created automatically the first time the API starts. The interactive documentation is at `http://localhost:8000/docs`.

### Getting started[^1]

Requires [uv](https://docs.astral.sh/uv/) and [Python](https://www.python.org/downloads/) 3.14 or later. Once both are installed, from this folder:

```powershell
uv sync                                   # Installs the dependencies.
uv run uvicorn api.main:app --reload      # Starts the API on http://localhost:8000.
```

### Endpoints

| Method | Path | Description | Success | Errors |
|---|---|---|---|---|
| `GET` | `/` | Welcome message. | `200` | — |
| `POST` | `/tasks/` | Creates a task. | `201` | `400` |
| `GET` | `/tasks/` | Lists every task. | `200` | — |
| `GET` | `/tasks/caducadas` | Lists the tasks whose deadline is before today. | `200` | — |
| `GET` | `/tasks/{task_id}` | Gets a task by its ID. | `200` | `400`, `404` |
| `PUT` | `/tasks/{task_id}/completar` | Marks a task as completed. Repeating the request doesn't change the result. | `200` | `400`, `404` |
| `PATCH` | `/tasks/{task_id}` | Sets the `completada` status (`true` or `false`). | `200` | `400`, `404` |
| `DELETE` | `/tasks/{task_id}` | Deletes a task. The response has no body. | `204` | `400`, `404` |

#### `POST /tasks/` body

```json
{
  "titulo": "Buy bread",
  "contenido": "Wholemeal",
  "deadline": "2026-12-31"
}
```

- `titulo` (up to 200 characters) and `contenido` can't be blank.
- Leading and trailing spaces are removed.
- `deadline` follows the `YYYY-MM-DD` format.

#### `PATCH /tasks/{task_id}` body

```json
{"completada": true}
```

### Errors

Every error response has a `detail` field that explains the problem.

- **`400`:** invalid input (a missing field, a blank title, a badly written date, an ID that isn't a number…). FastAPI answers `422` by default; this API answers `400`, and `/docs` also shows `400` instead of `422`, thanks to the `custom_openapi` function in [api/main.py](api/main.py).
- **`404`:** no task has the given ID.

### Additional features

- **Background tasks:** every creation, change or deletion of a task is written to the log after the response is sent (`BackgroundTasks`).
- **Error control:** custom domain exceptions, turned into HTTP responses by handlers registered on the application.

### Structure

| File | Contents |
|---|---|
| [api/main.py](api/main.py) | FastAPI application: endpoints, dependencies and error handlers. |
| [api/services.py](api/services.py) | `TaskManager`: the business logic. |
| [api/repositories.py](api/repositories.py) | `TaskRepository` (abstract) and its SQLAlchemy implementation. |
| [api/models.py](api/models.py) | Model of the `task` table. |
| [api/schemas.py](api/schemas.py) | Pydantic input and output models. |
| [api/exceptions.py](api/exceptions.py) | Domain exceptions. |
| [api/database.py](api/database.py) | SQLite connection and sessions. |
| [test_python.py](test_python.py) | Test script using `requests`. |

### Tests

With the API running, from a second terminal:

```powershell
uv run python test_python.py
```

The script sends real requests to `http://localhost:8000` and checks the status code and body of every response, error cases included.


[^1]: [ES] Esta actividad ha sido desarrollada sobre un sistema Windows y los comandos de terminal que aparecen en este documento son propios de PowerShell. [EN] This project was developed on Windows, and the terminal commands in this document are PowerShell commands.