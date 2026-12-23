.PHONY: setup lint format typecheck test licenses scan check run seed todocorp-check

TC = cd todocorp &&

setup:
	uv sync
	$(TC) uv sync
	uv run pre-commit install

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff format .
	$(TC) uv run ruff format .

typecheck:
	uv run mypy

test:
	uv run pytest

# TodoCorp is a standalone project (agents get a copy of only this folder), so it is
# checked with its own environment and its own config.
todocorp-check:
	$(TC) uv run ruff check .
	$(TC) uv run ruff format --check .
	$(TC) uv run mypy
	$(TC) uv run pytest

licenses:
	uv run python scripts/check_licenses.py
	uv run python scripts/check_licenses.py todocorp/.venv/bin/python

scan:
	git ls-files -z --cached --others --exclude-standard | xargs -0 uv run detect-secrets-hook --baseline .secrets.baseline

check: lint typecheck test todocorp-check licenses scan

run:
	$(TC) uv run uvicorn app.main:app --reload

seed:
	$(TC) uv run python -m app.seed
