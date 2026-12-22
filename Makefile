.PHONY: setup lint format typecheck test licenses scan check

setup:
	uv sync
	uv run pre-commit install

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff format .

typecheck:
	uv run mypy

test:
	uv run pytest

licenses:
	uv run python scripts/check_licenses.py

scan:
	git ls-files -z --cached --others --exclude-standard | xargs -0 uv run detect-secrets-hook --baseline .secrets.baseline

check: lint typecheck test licenses scan
