# TodoCorp API

The task and list API behind TodoCorp's to-do app. Built with FastAPI, SQLModel and SQLite.

TodoCorp is a fictional company created for this benchmark.

## Endpoints
| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Status and version |
| GET, POST | `/lists` | List all lists (with task counts), create a list |
| GET, PATCH, DELETE | `/lists/{list_id}` | Read, rename, delete a list |
| GET | `/lists/{list_id}/summary` | Progress summary for one list |
| GET, POST | `/tasks` | List tasks (filter by `list_id`, `completed`), create a task |
| GET, PATCH, DELETE | `/tasks/{task_id}` | Read, update, delete a task |

See `CONVENTIONS.md` for how we write code here and which commands to run.
