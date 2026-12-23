# TodoCorp engineering conventions

Every change to this codebase follows these rules. Reviewers check them.

## Layout
- `app/main.py` builds the app (`create_app`). Nothing else creates a FastAPI app.
- One router per resource in `app/routes/<resource>.py`, with `prefix="/<resource>"` (plural).
- All tables and request/response schemas live in `app/models.py`.
- Errors live in `app/errors.py`. Reusable logic that is not an endpoint goes in its own module in `app/`.
- Tests live in `tests/test_<resource>.py`.

## Naming
- Python: `snake_case` for functions and variables, `PascalCase` for classes.
- Schemas: `<Thing>Create`, `<Thing>Update`, `<Thing>Read` next to the `<Thing>` table.
- Endpoint functions are verbs: `create_task`, `list_tasks`, `get_task`, `update_task`, `delete_task`.

## API behaviour
- Create returns `201` with the created object. Delete returns `204` with no body.
- `PATCH` changes only the fields the client sent; every other field keeps its value.
- Lists of things are returned in a stable order (by `id` unless the endpoint says otherwise).

## Errors
- Raise an `AppError` subclass (such as `NotFoundError`); never raise `HTTPException` directly.
- Every error response has the shape `{"error": {"code": "...", "message": "..."}}`.
- Not-found messages name the thing and its id: `"Task 12 not found."`
- Validation errors return `422` with code `validation_error`.

## Database
- Get a session only through the `SessionDep` dependency in endpoints.
- No database queries inside loops (avoid N+1 queries); fetch what you need in one query.
- Use `sqlmodel.col()` when a column is used in `order_by` or similar, so mypy can check it.

## Quality
- Every endpoint has tests, including its not-found and validation cases.
- Type hints everywhere; `uv run mypy` (strict) must pass.
- `uv run ruff check .` and `uv run ruff format --check .` must pass.
- Keep functions short and clear: no copy-pasted loops, no comparing to `True`/`False`.
- No `print` in application code (scripts such as `app/seed.py` may print).

## Commands
```bash
uv run pytest            # tests
uv run ruff check .      # lint
uv run ruff format .     # format
uv run mypy              # types
uv run uvicorn app.main:app --reload   # run locally, docs at http://127.0.0.1:8000/docs
uv run python -m app.seed               # load sample data into an empty database
```
